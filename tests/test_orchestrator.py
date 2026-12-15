"""
NEXUS AI v4.0 — AgentOrchestrator tests.

The orchestrator is a three-tier LangGraph ReAct agent:
  1. CHAT_ONLY     → streamed response voice, no tools
  2. DETERMINISTIC → direct tool call from a pattern, no LLM
  3. PLANNER       → full ReAct loop

Covers:
1. Initialization, singleton, and tool-executor wiring
2. Three-tier routing
3. Chat-only path (streamed response + state update)
4. Deterministic path (verified tool execution + templated response)
5. Planner path (streaming from the ReAct agent)
6. Tool-result verification
"""

import pytest
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import MagicMock, AsyncMock, patch
from typing import Dict, Any

from nexus_brain.agent_state import make_initial_state


# ─── Helpers ──────────────────────────────────────────────────────────────────


class FakeTracer:
    """Minimal tracer stand-in (records marks, no timing side effects)."""

    def __init__(self):
        self.request_id = "req-test-001"
        self.marks = []

    def start_request(self, input_type: str = "text", user_input: str = ""):
        self.marks.append("start_request")
        return SimpleNamespace(
            request_id=self.request_id,
            spans=[SimpleNamespace(start_ns=0)],
        )

    def mark(self, name: str, **metadata) -> None:
        self.marks.append(name)

    def set_routed_intent(self, intent: str) -> None:
        self.intent = intent

    def end_request(self):
        self.ended = True


def make_orchestrator(tool_executor=None):
    """Build an AgentOrchestrator with all heavy dependencies mocked out."""
    from nexus_brain.orchestrator import AgentOrchestrator

    orch = AgentOrchestrator()

    llm_router = MagicMock()

    async def _empty_stream(*args, **kwargs):
        return
        yield  # pragma: no cover - makes this an async generator

    llm_router.stream = _empty_stream
    llm_router.generate = AsyncMock()
    orch._llm_router = llm_router

    orch._tts_engine = MagicMock()
    orch._tts_engine.say = AsyncMock()

    agent_executor = MagicMock()

    async def _astream(*args, **kwargs):
        return
        yield  # pragma: no cover

    agent_executor.astream = _astream
    orch._agent_executor = agent_executor

    if tool_executor is not None:
        orch.set_tool_executor(tool_executor)
    return orch


def chat_tokens(*tokens):
    """Return an async generator that streams the given tokens."""

    async def stream(*args, **kwargs):
        for t in tokens:
            yield t

    return stream


def planner_chunks(*contents):
    """Return an async generator yielding LangGraph-style value chunks."""

    async def astream(*args, **kwargs):
        for content in contents:
            msg = SimpleNamespace(content=content)
            yield {"messages": [msg]}

    return astream


# ─── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture(scope="function")
def mock_tool_executor():
    """Mock tool executor that returns successful results."""

    async def executor(tool_name: str, tool_input: Dict[str, Any], is_ui: bool) -> str:
        return json.dumps(
            {"success": True, "result": f"Executed {tool_name}", "verified": True}
        )

    return executor


@pytest.fixture(scope="function")
def mock_tool_executor_failing():
    """Mock tool executor that returns errors."""

    async def executor(tool_name: str, tool_input: Dict[str, Any], is_ui: bool) -> str:
        return json.dumps(
            {
                "success": False,
                "error": f"ModuleNotFoundError: No module named '{tool_name}'",
            }
        )

    return executor


# ─── Test Classes ──────────────────────────────────────────────────────────────


class TestOrchestratorInit:
    """Tests for orchestrator initialization and singleton."""

    def test_get_orchestrator_singleton(self):
        """get_orchestrator returns a cached instance."""
        from nexus_brain.orchestrator import get_orchestrator

        o1 = get_orchestrator()
        o2 = get_orchestrator()
        assert o1 is o2

    def test_orchestrator_initializes_with_defaults(self):
        """The orchestrator wires up the unified router, registry executor, and queues."""
        orch = make_orchestrator()

        assert orch._settings is not None
        assert orch._audit_logger is not None
        assert orch._llm_router is not None
        assert orch._agent_executor is not None  # Explicitly injected test adapter.
        assert orch._tool_executor is not None
        assert orch._output_queue is None  # Set explicitly via set_queues
        assert orch._progress_queue is None

    def test_tool_executor_defaults_to_registry(self):
        """A fresh orchestrator wires a registry-backed tool executor during init."""
        from nexus_brain.orchestrator import AgentOrchestrator

        orch = AgentOrchestrator()
        assert orch._tool_executor is not None
        assert callable(orch._tool_executor)

    def test_set_tool_executor(self):
        """set_tool_executor stores the executor for direct tool calls."""
        orch = make_orchestrator()

        async def dummy_executor(name, inp, ui):
            return '{"success": true}'

        orch.set_tool_executor(dummy_executor)
        assert orch._tool_executor is dummy_executor

    def test_set_queues(self):
        """set_queues configures output and progress queues on the bus."""
        orch = make_orchestrator()
        oq = asyncio.Queue()
        pq = asyncio.Queue()

        with patch.object(orch._event_bus, "set_queues") as mock_set:
            orch.set_queues(oq, pq)
            mock_set.assert_called_once_with(oq, pq)

        assert orch._output_queue is oq
        assert orch._progress_queue is pq


class TestRouting:
    """Tests for the three-tier router."""

    def test_greeting_routes_to_chat_only(self):
        from nexus_brain.orchestrator import route_request, RouteTier

        tier, tool, args = route_request("Hello there")
        assert tier is RouteTier.CHAT_ONLY
        assert tool is None
        assert args is None

    def test_thanks_routes_to_chat_only(self):
        from nexus_brain.orchestrator import route_request, RouteTier

        tier, _, _ = route_request("Thanks for your help")
        assert tier is RouteTier.CHAT_ONLY

    def test_open_notepad_routes_deterministic(self):
        from nexus_brain.orchestrator import route_request, RouteTier

        tier, tool, args = route_request("open notepad")
        assert tier is RouteTier.DETERMINISTIC
        assert tool == "open_application"
        assert args == {"name": "notepad"}

    def test_launch_routes_deterministic(self):
        from nexus_brain.orchestrator import route_request, RouteTier

        tier, tool, args = route_request("launch calc")
        assert tier is RouteTier.DETERMINISTIC
        assert tool == "open_application"
        assert args["name"] == "calc"

    def test_complex_request_routes_to_planner(self):
        from nexus_brain.orchestrator import route_request, RouteTier

        tier, tool, args = route_request("Summarize the latest news and draft an email")
        assert tier is RouteTier.PLANNER
        assert tool is None
        assert args is None

    def test_case_insensitive(self):
        from nexus_brain.orchestrator import route_request, RouteTier

        tier, _, _ = route_request("OPEN NOTEPAD")
        assert tier is RouteTier.DETERMINISTIC


class TestChatOnlyPath:
    """Tests for AI-first handling of greetings and direct chat-path helper."""

    @pytest.mark.asyncio
    async def test_greeting_routes_to_chat_only(self):
        """Greetings take the fast Tier 1 chat_only path via LLMRouter.stream."""
        orch = make_orchestrator()
        orch._llm_router.stream = chat_tokens("Hello", "! How can I help?")

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("Hello there", session_context={})

        assert state["user_input"] == "Hello there"
        assert state["route_tier"] == "chat_only"
        assert state["final_response"] == "Hello! How can I help?"
        assert state["session_id"]
        assert state["total_duration_ms"] >= 0

        orch._tts_engine.say.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_chat_only_helper_sends_voice_role_messages(self):
        """Direct _run_chat_only_path helper still streams through the 'voice' role."""
        orch = make_orchestrator()

        captured = {}

        async def capture_stream(messages, **kwargs):
            captured["messages"] = messages
            captured["kwargs"] = kwargs
            return
            yield  # pragma: no cover

        orch._llm_router.stream = capture_stream

        state = make_initial_state(user_input="Hello there", session_id="s1")
        await orch._run_chat_only_path(state, "req-1", FakeTracer())

        assert captured["kwargs"].get("role") == "voice"
        assert captured["messages"][0]["role"] == "system"
        assert captured["messages"][1]["content"] == "Hello there"

    @pytest.mark.asyncio
    async def test_run_with_session_context(self):
        """Session context is captured into the initial state."""
        orch = make_orchestrator()
        orch._llm_router.stream = chat_tokens("Hi")

        session = {
            "working_memory": [{"key": "test", "value": "value"}],
            "history": [{"role": "user", "content": "Previous message"}],
        }

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("Hello", session_context=session)

        assert state["working_memory"] == [{"key": "test", "value": "value"}]
        assert state["conversation_history"] == [
            {"role": "user", "content": "Previous message"}
        ]

    @pytest.mark.asyncio
    async def test_tts_failure_does_not_break_run(self):
        """A TTS error is swallowed; the response is still returned."""
        orch = make_orchestrator()
        orch._llm_router.stream = chat_tokens("Hello")
        orch._tts_engine.say = AsyncMock(side_effect=RuntimeError("no audio device"))

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("Hello there")

        assert state["final_response"] == "Hello"


class TestDeterministicPath:
    """Tests for AI-first command execution (no hardcoded command bypass) and verified helper."""

    @pytest.mark.asyncio
    async def test_open_notepad_routes_to_deterministic_reflex(self, mock_tool_executor):
        """Simple app-launch commands route to Tier 0 deterministic reflex with zero LLM calls."""
        orch = make_orchestrator(tool_executor=mock_tool_executor)

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("open notepad")

        assert state["route_tier"] == "deterministic"
        assert state["llm_calls"] == 0
        assert len(state["final_response"]) > 0
        orch._tts_engine.say.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_deterministic_helper_failure_uses_failure_template(
        self, mock_tool_executor_failing
    ):
        """Direct _run_deterministic_path helper still handles tool failure templates."""
        orch = make_orchestrator(mock_tool_executor_failing)
        state = make_initial_state(user_input="open notepad", session_id="s1")

        res = await orch._run_deterministic_path(
            state, "req-1", FakeTracer(), "open_application", {"name": "notepad"}
        )
        final = res["final_response"] if isinstance(res, dict) else state["final_response"]

        assert final.startswith("Couldn't open notepad.")
        assert "ModuleNotFoundError" in final

    @pytest.mark.asyncio
    async def test_deterministic_helper_reports_tool_call(self, mock_tool_executor):
        """Direct _run_deterministic_path helper forwards tool name and args."""
        calls = []

        async def recording_executor(tool_name, tool_input, is_ui):
            calls.append((tool_name, tool_input, is_ui))
            return json.dumps({"success": True, "result": "ok", "verified": True})

        orch = make_orchestrator(recording_executor)
        state = make_initial_state(user_input="open calculator", session_id="s1")

        await orch._run_deterministic_path(
            state, "req-1", FakeTracer(), "open_application", {"name": "calculator"}
        )

        assert calls == [("open_application", {"name": "calculator"}, False)]


class TestExecuteToolVerified:
    """Tests for _execute_tool_verified result parsing."""

    @pytest.mark.asyncio
    async def test_verified_success(self, mock_tool_executor):
        orch = make_orchestrator(mock_tool_executor)
        result = await orch._execute_tool_verified(
            "req-1", "t01_system_command", {"command": "dir"}
        )

        assert result.success is True
        assert result.verified is True
        assert result.result == "Executed t01_system_command"
        assert result.error is None

    @pytest.mark.asyncio
    async def test_unverified_success(self):
        """Non-JSON output is treated as a successful but unverified result."""

        async def executor(tool_name, tool_input, is_ui):
            return "plain text output"

        orch = make_orchestrator(executor)
        result = await orch._execute_tool_verified("req-1", "t01_system_command", {})

        assert result.success is True
        assert result.verified is False
        assert result.result == "plain text output"

    @pytest.mark.asyncio
    async def test_tool_error(self, mock_tool_executor_failing):
        orch = make_orchestrator(mock_tool_executor_failing)
        result = await orch._execute_tool_verified("req-1", "t99_missing", {})

        assert result.success is False
        assert "ModuleNotFoundError" in (result.error or "")

    @pytest.mark.asyncio
    async def test_executor_raises(self):
        """An executor that raises produces a failed ToolResult, not an exception."""

        async def executor(tool_name, tool_input, is_ui):
            raise RuntimeError("boom")

        orch = make_orchestrator(executor)
        result = await orch._execute_tool_verified("req-1", "t01_system_command", {})

        assert result.success is False
        assert "boom" in (result.error or "")

    @pytest.mark.asyncio
    async def test_no_executor_set(self):
        """A missing tool executor produces a failed ToolResult with a clear error."""
        orch = make_orchestrator()
        orch._tool_executor = (
            None  # Init wires a registry-backed executor; clear it to hit the guard.
        )
        result = await orch._execute_tool_verified("req-1", "t01_system_command", {})

        assert result.success is False
        assert "Tool executor not set" in (result.error or "")


class TestPlannerPath:
    """Tests for the full ReAct planner path."""

    @pytest.mark.asyncio
    async def test_planner_streams_response(self):
        """The planner path accumulates streamed content into the final response."""
        orch = make_orchestrator()
        orch._agent_executor.astream = planner_chunks("Task ", "completed.")

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("Research the best noise-cancelling headphones")

        assert state["route_tier"] == "planner"
        assert state["intent"] == "general"
        assert state["final_response"] == "Task completed."
        orch._tts_engine.say.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_planner_empty_stream_defaults_response(self):
        """An empty planner stream falls back to a generic completion message."""
        orch = make_orchestrator()

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("Research the best noise-cancelling headphones")

        assert state["final_response"] == "Task completed."

    @pytest.mark.asyncio
    async def test_planner_tool_call_json_is_not_spoken(self):
        """Chunks that look like tool-call JSON are filtered from the spoken response."""
        orch = make_orchestrator()
        orch._agent_executor.astream = planner_chunks(
            '{"tool": "web_search", "input": {"query": "x"}}',
            "Here is the answer.",
        )

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            state = await orch.run("Research the best noise-cancelling headphones")

        assert state["final_response"] == "Here is the answer."


class TestConcurrency:
    """Tests for run-lock/concurrency bookkeeping."""

    @pytest.mark.asyncio
    async def test_active_runs_released_after_run(self):
        """_active_runs is decremented even when a run completes."""
        orch = make_orchestrator()
        orch._llm_router.stream = chat_tokens("Hi")

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            await orch.run("Hello there")

        assert orch._active_runs == 0

    @pytest.mark.asyncio
    async def test_active_runs_released_on_error(self):
        """_active_runs is decremented when the underlying path raises."""
        orch = make_orchestrator()

        async def failing_planner(*args, **kwargs):
            raise RuntimeError("llm down")

        orch._run_planner_path = failing_planner

        with patch("nexus_brain.orchestrator.get_tracer", return_value=FakeTracer()):
            with pytest.raises(RuntimeError):
                await orch.run("Research the best noise-cancelling headphones")

        assert orch._active_runs == 0
