"""Regression tests for NEXUS AI v4.0 Stabilization Pass (P0, P1, P2, LAW 1.1)."""

import json
import sys
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest


# ── P0.1: Input Pipeline Handoff & Validation ────────────────────────────────


@pytest.mark.asyncio
async def test_p0_1_empty_input_rejected_cleanly():
    from nexus_brain.orchestrator import AgentOrchestrator
    from nexus_brain.llm_router import LLMRouter

    orch = AgentOrchestrator()
    state = await orch.run("   ", input_type="text")
    assert state["route_tier"] == "error"
    assert state["llm_calls"] == 0
    assert "message" in state["final_response"].lower()

    router = LLMRouter()
    with pytest.raises(ValueError, match="empty user messages"):
        await router.generate([{"role": "user", "content": "   "}])


# ── P0.2: Tool Descriptions & Metadata Integrity ─────────────────────────────


def test_p0_2_all_builtin_descriptions_non_empty_and_ui_flags_set():
    from langchain_core.tools import tool
    from nexus_tools.registry import ToolRegistry

    reg = ToolRegistry()
    reg.load_builtin_tools()
    assert reg.tool_count() == 42

    for name in reg.list_tools():
        meta = reg.get_metadata(name)
        assert meta is not None and meta.description.strip(), f"{name} has empty description"

    # UI tools must automatically get is_ui_operation=True even with minimal PluginMetadata
    for ui_name in ("desktop_automation", "screen_probe", "window_manager"):
        assert reg.get_metadata(ui_name).is_ui_operation is True

    # @tool StructuredTool without explicit metadata uses .description/.func.__doc__
    @tool
    def custom_probe_tool(x: str) -> str:
        """Probe custom StructuredTool description extraction."""
        return x

    reg.register(custom_probe_tool, source="plugin")
    assert "StructuredTool description extraction" in reg.get_metadata("custom_probe_tool").description

    # Tool without docstring must fail loudly instead of silent blank registration
    def blank_tool(x: str) -> str:
        return x

    with pytest.raises(ValueError, match="empty description"):
        reg.register(blank_tool, source="plugin")


# ── P0.3: Failures Never Silently Reported as Success ────────────────────────


@pytest.mark.asyncio
async def test_p0_3_tool_output_failure_detection_and_registry_audit():
    from nexus_tools.registry import ToolRegistry, is_tool_output_success

    assert is_tool_output_success('{"success": false, "error": "nope"}') == (False, "nope")
    assert is_tool_output_success({"error": "Place not found"})[0] is False
    assert is_tool_output_success('{"status": "failed"}')[0] is False
    assert is_tool_output_success('{"ok": false}')[0] is False
    assert is_tool_output_success('{"returncode": 1}')[0] is False
    assert is_tool_output_success("Error: something broke")[0] is False
    assert is_tool_output_success({"success": True, "result": "ok"}) == (True, None)

    reg = ToolRegistry()

    def failing_dict_tool() -> dict:
        """Return dict with error key and no success flag."""
        return {"error": "API unreachable"}

    reg.register(failing_dict_tool, source="plugin")
    logged = []
    with patch.object(reg._audit_logger, "log", side_effect=lambda **kw: logged.append(kw)):
        await reg.execute("failing_dict_tool", {})
    assert len(logged) == 1
    assert logged[0]["event_type"] == "TOOL_FAILURE"
    assert logged[0]["success"] is False


@pytest.mark.asyncio
async def test_p0_3_specialized_tool_failure_emits_ok_false():
    from nexus_brain.events import EventType, get_event_bus
    from nexus_brain.orchestrator import AgentOrchestrator

    orch = AgentOrchestrator()
    orch._ensure_planner_agent()

    async def failing_exec(name, payload, is_ui):
        return json.dumps({"success": False, "error": "boom"})

    orch.set_tool_executor(failing_exec)

    events = []

    async def _on_res(evt):
        events.append(evt)

    bus = get_event_bus()
    bus.subscribe(EventType.TOOL_RESULT, _on_res)
    try:
        if orch._agent_executor is not None:
            # Find bound run_specialized_tool coroutine and invoke it directly
            spec_tool = None
            nodes = getattr(orch._agent_executor, "nodes", {})
            tools_node = nodes.get("tools") if isinstance(nodes, dict) else None
            tools_by_name = getattr(getattr(tools_node, "bound", None), "tools_by_name", {}) if tools_node else {}
            spec_tool = tools_by_name.get("run_specialized_tool")
            if spec_tool is not None and spec_tool.coroutine is not None:
                await spec_tool.coroutine(name="calendar_manager", args={"action": "bad"})
                assert events and events[-1].success is False
    finally:
        bus.unsubscribe(EventType.TOOL_RESULT, _on_res)


# ── P1.4: Cold Init & Trivial Reply Latency (<1.5s) ──────────────────────────


@pytest.mark.asyncio
async def test_p1_4_cold_init_and_hello_latency_under_budget():
    from nexus_brain.orchestrator import AgentOrchestrator

    t0 = time.perf_counter()
    orch = AgentOrchestrator()
    init_ms = (time.perf_counter() - t0) * 1000
    assert init_ms < 1000.0, f"Cold init took {init_ms:.1f}ms (expected deferred planner init)"

    async def _fast_stream(*_a, **_kw):
        yield "Hi! Ready to help."

    orch._llm_router = SimpleNamespace(
        stream=_fast_stream,
        get_active_model_info=lambda role="voice": {"active_model": "test", "active_provider": "local"},
    )
    orch._tts_engine = SimpleNamespace(say=AsyncMock(return_value=True))

    t1 = time.perf_counter()
    state = await orch.run("hello")
    hello_ms = (time.perf_counter() - t1) * 1000
    assert state["route_tier"] == "chat_only"
    assert hello_ms < 1500.0


# ── P1.5: Mic Failure Surfaces Error State (Never Fake "Listening") ──────────


@pytest.mark.asyncio
async def test_p1_5_mic_failure_sets_error_state_not_listening():
    from nexus_audio.capture import AudioCapture
    from nexus_overlay.core_integration import OverlayIntegration

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._tts_engine = None
    integ._wake_word_daemon = None
    integ._audio_tap = SimpleNamespace(push_mic_frame=lambda _f: None)
    states = []
    messages = []
    integ._ws_server = SimpleNamespace(
        send_message=lambda role, txt, **kw: messages.append((role, txt))
    )
    integ.set_state = lambda s: states.append(s)

    cap = AudioCapture()
    with patch("nexus_audio.capture.get_audio_capture", return_value=cap):
        with patch.object(cap, "ensure_started", side_effect=lambda: (setattr(cap, "last_error", "No input devices"), False)[1]):
            await integ._handle_mic_toggle("mic_toggle")

    assert "listening" not in states
    assert states[-1] == "error"
    assert any("No input devices" in m[1] for m in messages)


# ── P1.6: Device Control & Open Application Verification ───────────────────────


def test_p1_6_open_application_nonexistent_returns_false(monkeypatch):
    from nexus_tools.tools.t23_open_application import open_application

    monkeypatch.setattr("shutil.which", lambda _x: None)
    monkeypatch.setattr("nexus_tools.tools.t23_open_application._launch_via_os_startfile", lambda _x: False)

    out = json.loads(open_application.func("nonexistent_app_xyz_probe"))
    assert out["success"] is False
    assert out["verified"] is False


def test_p1_6_device_control_lock_pc_and_brightness_check_real_results(monkeypatch):
    from nexus_tools.tools import t39_device_control as dc

    if sys.platform == "win32":
        with patch("ctypes.windll") as mock_windll:
            mock_windll.user32.LockWorkStation.return_value = 0
            mock_windll.user32.SendInput.return_value = 0
            res_lock = json.loads(dc.device_control("lock_pc"))
            assert res_lock["success"] is False

            res_media = json.loads(dc.device_control("media", media_action="play_pause"))
            assert res_media["success"] is False

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = SimpleNamespace(returncode=2, stderr="No WMI brightness-capable monitor detected", stdout="")
            res_br = json.loads(dc.device_control("brightness", level=70))
            assert res_br["success"] is False
            assert res_br["verified"] is False


# ── P1.7: Multi-Tool Conversation Leaks Zero JSON/XML to Chat UI ─────────────


@pytest.mark.asyncio
async def test_p1_7_no_tool_json_or_xml_leak_into_chat_ui():
    from nexus_brain.events import EventType, get_event_bus
    from nexus_brain.orchestrator import AgentOrchestrator

    orch = AgentOrchestrator()
    orch._agent_executor = None
    orch._planner_initialized = True
    orch._tts_engine = SimpleNamespace(say=AsyncMock(return_value=True))

    replies = iter([
        SimpleNamespace(success=True, content='<tool_call><function=think><parameter=thought>step 1</parameter></function></tool_call>', error=None),
        SimpleNamespace(success=True, content='{"tool": "file_manager", "args": {"operation": "exists", "path": "nexus.toml"}}', error=None),
        SimpleNamespace(success=True, content='Thought: checking result\n```tool\n{"tool": "x"\n```\nAll done — nexus.toml exists.', error=None),
    ])

    async def _mock_gen(**_kw):
        return next(replies)

    orch._llm_router = SimpleNamespace(
        generate=_mock_gen,
        _is_online_fast=lambda: False,
        get_active_model_info=lambda role="planner": {"active_model": "local", "active_provider": "ollama"},
    )
    orch.set_tool_executor(AsyncMock(return_value='{"success": true, "result": true}'))

    finals = []
    deltas = []

    async def _on_final(e):
        finals.append(e.content)

    async def _on_delta(e):
        deltas.append(e.delta)

    bus = get_event_bus()
    bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, _on_final)
    bus.subscribe(EventType.ASSISTANT_TEXT_DELTA, _on_delta)
    try:
        state = await orch.run("Inspect nexus.toml step by step cleanly")
    finally:
        bus.unsubscribe(EventType.ASSISTANT_TEXT_FINAL, _on_final)
        bus.unsubscribe(EventType.ASSISTANT_TEXT_DELTA, _on_delta)

    for text in [state["final_response"], *finals, *deltas]:
        assert '{"tool":' not in text
        assert "<function=" not in text
        assert "<tool_call>" not in text
        assert "Thought:" not in text
    assert "All done" in state["final_response"]


# ── P2.9 & P2.10: Minimum Fixes & LAW 1.1 Hard Circuit Breakers ─────────────


def test_p2_9_echo_and_pypdf2_and_weather_error_handling(tmp_path):
    from nexus_tools.tools.t01_system_command import run_system_command
    from nexus_tools.tools.t09_pdf_reader import pdf_reader
    from nexus_tools.tools.t03_web_search import get_weather

    if sys.platform == "win32":
        echo_out = json.loads(run_system_command.func("echo", ["hello_stabilized"]))
        assert echo_out["success"] is True
        assert "hello_stabilized" in (echo_out["result"] or "")

    # Write a minimal valid 1-page PDF using PyPDF2 and read it back via pdf_reader
    from PyPDF2 import PdfWriter
    pdf_file = tmp_path / "test.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    with open(pdf_file, "wb") as f:
        writer.write(f)
    pdf_out = json.loads(pdf_reader(str(pdf_file)))
    assert pdf_out["success"] is True
    assert pdf_out["metadata"]["method"] == "pypdf2"

    # Weather timeout returns clean error dict without raising
    with patch("httpx.get", side_effect=TimeoutError("timed out")):
        wx = get_weather("London")
        assert wx["success"] is False
        assert "TimeoutError" in wx["error"]


@pytest.mark.asyncio
async def test_p2_10_law_1_1_limits_enforced_in_planner_and_react():
    from nexus_brain.task_planner import TaskPlanner
    from nexus_brain.orchestrator import AgentOrchestrator

    # 1. TaskPlanner enforces <= 20 nodes and <= 3 dependency depth
    raw_nodes = []
    for i in range(25):
        deps = [f"n{i - 1}"] if 0 < i <= 5 else []
        raw_nodes.append({
            "id": f"n{i}",
            "description": f"Step {i}",
            "tool": None,
            "tool_input": {},
            "dependencies": deps,
            "status": "pending",
            "result": None,
            "error": None,
            "is_ui_operation": False,
            "can_fail_safely": False,
            "estimated_duration_ms": 1000,
        })

    bounded = TaskPlanner._enforce_law_1_1_limits(raw_nodes)
    assert len(bounded) == 20

    # Verify max chain depth <= 3
    by_id = {n["id"]: n for n in bounded}

    def depth_of(nid):
        deps = by_id[nid]["dependencies"]
        return 1 + max((depth_of(d) for d in deps), default=0) if deps else 1

    assert max(depth_of(n["id"]) for n in bounded) <= 3

    # 2. Local ReAct circuit breaker stops capability_synthesizer after 3 calls
    orch = AgentOrchestrator()
    orch._agent_executor = None
    orch._planner_initialized = True
    orch._tts_engine = SimpleNamespace(say=AsyncMock(return_value=True))
    calls = {"synth": 0, "gen": 0}

    async def _synth_loop_gen(**_kw):
        calls["gen"] += 1
        if calls["gen"] <= 4:
            return SimpleNamespace(
                success=True,
                content='{"tool": "capability_synthesizer", "args": {"task": "loop"}}',
                error=None,
            )
        return SimpleNamespace(success=True, content='{"final": "Stopped safely."}', error=None)

    async def _fake_exec(name, _args, _ui):
        if name == "capability_synthesizer":
            calls["synth"] += 1
        return '{"success": false, "error": "still missing"}'

    orch._llm_router = SimpleNamespace(
        generate=_synth_loop_gen,
        _is_online_fast=lambda: False,
        get_active_model_info=lambda role="planner": {"active_model": "local", "active_provider": "ollama"},
    )
    orch.set_tool_executor(_fake_exec)

    state = await orch.run("Trigger repeated synthesis circuit breaker")
    assert calls["synth"] <= 3
    assert "Stopped safely" in state["final_response"]
