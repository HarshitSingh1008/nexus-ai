"""
NEXUS AI v4.0 — Three-Tier LangGraph ReAct Agent with Groq.
Hardware: Intel i3 7th Gen · 12GB RAM · Groq API

Three-tier routing:
  1. CHAT_ONLY: Greetings/small talk → Response AI only, no tools, no memory
  2. DETERMINISTIC: Known commands (open app, etc.) → Direct tool call, no LLM
  3. PLANNER: Everything else → Full ReAct loop with planner LLM
"""

import asyncio
import json
import logging
import os
import re
import sys
import time
from enum import Enum
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field

from nexus_config.settings import get_settings
from nexus_config.audit_logger import get_audit_logger
from nexus_brain.agent_state import (
    NexusState,
    make_initial_state,
)
from nexus_brain.timing import get_tracer
from nexus_brain.events import (
    get_event_bus,
    UIState,
    ToolResult,
    emit_ui_text_delta,
    emit_ui_text_final,
    emit_ui_state,
    emit_user_message,
    emit_tool_call,
    emit_tool_result,
)
from nexus_tools.registry import get_tool_registry
from nexus_audio.tts_engine import get_tts_engine

logger = logging.getLogger("nexus.orchestrator")


# ─── Routing Tier Enum ────────────────────────────────────────────────────────


class RouteTier(str, Enum):
    CHAT_ONLY = "chat_only"  # Response AI only, streamed
    DETERMINISTIC = "deterministic"  # Direct tool call, no LLM
    PLANNER = "planner"  # Full ReAct loop


# ─── Three-Tier Router ────────────────────────────────────────────────────────

# Patterns that map directly to tools without LLM
DETERMINISTIC_PATTERNS: List[Tuple[str, str, Dict[str, Any]]] = [
    (r"^open\s+(notepad|editor)$", "open_application", {"name": "notepad"}),
    (r"^open\s+(calculator|calc)$", "open_application", {"name": "calculator"}),
    (r"^open\s+(paint|mspaint)$", "open_application", {"name": "paint"}),
    (
        r"^open\s+(explorer|file explorer|files)$",
        "open_application",
        {"name": "explorer"},
    ),
    (r"^open\s+(cmd|command prompt|terminal)$", "open_application", {"name": "cmd"}),
    (r"^open\s+(powershell)$", "open_application", {"name": "powershell"}),
    (r"^open\s+(settings)$", "open_application", {"name": "settings"}),
    (r"^launch\s+(\w+)$", "open_application", {"name": r"\1"}),
    (r"^start\s+(\w+)$", "open_application", {"name": r"\1"}),
]

_COMPILED_DETERMINISTIC = [
    (re.compile(p, re.IGNORECASE), tool, args)
    for p, tool, args in DETERMINISTIC_PATTERNS
]

# Chat-only patterns (pure greetings, farewells, thanks — never hijack multi-word tasks/questions)
CHAT_ONLY_PATTERNS = [
    r"^(?:hello|hi|hey)(?:\s+(?:there|nexus|assistant|buddy))?[\s!.,?]*$",
    r"^good\s+(?:morning|evening|afternoon)(?:\s+nexus)?[\s!.,?]*$",
    r"^(?:how\s+are\s+you|what'?s\s+up|how'?s\s+it\s+going)(?:\s+today)?[\s!.,?]*$",
    r"^(?:thanks|thank\s+you)(?:\s+(?:for\s+your\s+help|very\s+much|so\s+much|a\s+lot))?[\s!.,?]*$",
    r"^(?:bye|goodbye|see\s+you(?:\s+later)?|nice\s+to\s+meet(?:\s+you)?)[\s!.,?]*$",
    r"^(?:who\s+are\s+you|what\s+can\s+you\s+do|help)[\s!.,?]*$",
]

_COMPILED_CHAT_ONLY = [re.compile(p, re.IGNORECASE) for p in CHAT_ONLY_PATTERNS]

# Response AI system prompt (Chat-Only path)
RESPONSE_AI_SYSTEM_PROMPT = """You are NEXUS AI's response voice, an autonomous Windows desktop assistant.
Reply in natural, concise English.
Never claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab.
If asked what AI model you are using, directly state the active model name and backend from the runtime info below.
Never mention tools, function names, JSON, internal steps, or technical details.
Never use markdown formatting unless the user asks for it.
Be helpful, direct, and conversational."""


def route_request(
    user_input: str,
) -> Tuple[RouteTier, Optional[str], Optional[Dict[str, Any]]]:
    """Three-tier router: returns (tier, tool_name, tool_args) or (tier, None, None)."""
    text = user_input.strip().lower()

    # Tier 1: Chat-only (greetings, small talk)
    for pattern in _COMPILED_CHAT_ONLY:
        if pattern.search(text):
            return RouteTier.CHAT_ONLY, None, None

    # Tier 2: Deterministic commands (direct tool mapping + ReflexRouter fast-path)
    for pattern, tool_name, default_args in _COMPILED_DETERMINISTIC:
        match = pattern.search(text)
        if match:
            args = dict(default_args)
            for key, value in args.items():
                if (
                    isinstance(value, str)
                    and value.startswith("\\")
                    and value[1:].isdigit()
                ):
                    group_idx = int(value[1:])
                    if group_idx <= len(match.groups()):
                        args[key] = match.group(group_idx)
            return RouteTier.DETERMINISTIC, tool_name, args

    try:
        from nexus_brain.reflex_router import ReflexRouter

        reflex_hits = ReflexRouter().route(user_input)
        if len(reflex_hits) == 1:
            hit = reflex_hits[0]
            args = dict(hit.tool_args)
            if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
                args["name"] = args.pop("app_name")
            return RouteTier.DETERMINISTIC, hit.tool_name, args
    except Exception:
        pass

    # Tier 3: Planner (everything else)
    return RouteTier.PLANNER, None, None


# ─── Tool Result Templates ──────────────────────────────────────────────────

TOOL_SUCCESS_TEMPLATES = {
    "open_application": "Opened {name}.",
    "desktop_automation": "Done.",
    "clipboard_manager": "Copied to clipboard.",
    "system_monitor": "{result}",
    "file_manager": "Done.",
}

TOOL_FAILURE_TEMPLATES = {
    "open_application": "Couldn't open {name}. {error}",
    "desktop_automation": "Action failed: {error}",
    "clipboard_manager": "Clipboard error: {error}",
    "system_monitor": "Couldn't get system info: {error}",
    "file_manager": "File operation failed: {error}",
}


# ─── System Prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are NEXUS AI, an autonomous Windows desktop omni-agent.
Reason independently and adapt to any request.
RESPONSE FORMAT: Keep every final reply very short (<= 60 words). For lists, steps, or explanations, use short bullet points ("- ", max 5 bullets, 1 brief line each). Never write long paragraphs.

TOOLS & SELF-HEALING:
- Fast OS & file tasks: Prefer `file_manager` (search/read/write/list) or `run_system_command` (e.g. `powershell` `-Command` for finding files across drives, creating Start Menu `.lnk` shortcuts, `explorer /select,<path>`) BEFORE clicking around in GUI windows.
- Screen vision: `screen_probe` (`see` for active window, UI controls with cx/cy coordinates, and live OCR text; `find_text` for clickable coordinates).
- Desktop & apps: `open_application`, `window_manager`, `desktop_automation` (`click`, `type`, `paste`, `hotkey`, `scroll`, `wait`, `screenshot`). Never repeat the same UI action >2 times without switching strategy.
- Web & forms: `browser_ghost` (persistent session: `open`/`navigate`, `inspect`, `fill_form`, `type`, `click`, `select`, `extract`, `close`), `web_search`, `web_fetch`, `http_request`.
- Code & memory: `python_interpreter` (use `python_interpreter`, never `python`), `clipboard_manager`, `local_vector_db`, `system_monitor`, `process_manager`.
- Self-healing: If no built-in tool fits a task or a tool fails due to a missing capability, call `capability_synthesizer` to forge and register a new Python tool, then invoke it with `run_specialized_tool` (or use `python_interpreter`).
- Specialized tools (`chief_of_staff`, `focus_guard`, `walkthrough`, `pdf_reader`, `document_builder`, `email_client`, `calendar_manager`, `git_operations`, `code_editor_control`, `image_processor`, `data_analyzer`, `db_query`, `apply_patch`, `scheduler`, `skill_manager`, `mcp_bridge`, `notification_sender`, `workflow_macro`, `web_manager`, `think`, `knowledge_memory`, `device_control`, `approval_guard`, `security_recon`): invoke via `run_specialized_tool`.
- Only use tools when needed; keep final replies short, crisp, and free of internal tool JSON."""


# ─── Agent Orchestrator ──────────────────────────────────────────────────────


@dataclass
class AgentOrchestrator:
    """
    Simplified LangGraph ReAct agent orchestrator.

    Uses LangGraph's create_react_agent directly for reliable tool calling.
    The agent decides when to use tools based on the system prompt.
    """

    _settings: Any = field(default_factory=get_settings)
    _audit_logger: Any = field(default_factory=get_audit_logger)
    _agent_executor: Any = field(default=None, init=False)
    _tool_executor: Any = field(default=None, init=False)
    _llm_router: Any = field(default=None, init=False)
    _output_queue: Optional[asyncio.Queue] = field(default=None, init=False)
    _progress_queue: Optional[asyncio.Queue] = field(default=None, init=False)
    _event_bus: Any = field(default_factory=get_event_bus)
    _memory: Any = field(default=None, init=False)

    # Concurrency control
    _run_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _max_concurrent_runs: int = 3
    _active_runs: int = 0

    def __post_init__(self):
        self._init_agent()

    def _build_runtime_identity_note(self) -> str:
        """Provide factual runtime context (active model & provider) without canned answers."""
        info: Dict[str, Any] = {}
        if self._llm_router and hasattr(self._llm_router, "get_active_model_info"):
            try:
                res = self._llm_router.get_active_model_info(role="planner")
                if isinstance(res, dict):
                    info = res
            except Exception:
                info = {}
        active_model = info.get("active_model") or getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b")
        active_provider = info.get("active_provider") or ("groq" if os.environ.get("GROQ_API_KEY") or getattr(self._settings, "GROQ_API_KEY", None) else "ollama")
        return f"\n\n[Runtime: model={active_model}, provider={active_provider}, platform={sys.platform}]"

    def _wrap_tool_for_langgraph(self, tool_name: str, func: Any, registry: Any):
        """Wrap any built-in/plugin tool as a compact StructuredTool routed via ToolRegistry."""
        from langchain_core.tools import BaseTool, StructuredTool
        try:
            from langchain_core.pydantic_v1 import create_model
        except ImportError:
            from pydantic import create_model

        if isinstance(func, BaseTool):
            orig_schema = func.args_schema
            raw_desc = func.description or tool_name
        else:
            tmp = StructuredTool.from_function(func)
            orig_schema = tmp.args_schema
            raw_desc = tmp.description or (func.__doc__ or tool_name).strip()

        # Keep first line / <= 100 chars so bound tool schemas fit well under Groq's 7k ITPM cap
        if " - " in raw_desc:
            raw_desc = raw_desc.split(" - ", 1)[1]
        short_desc = raw_desc.strip().splitlines()[0].strip()[:100] or tool_name

        # Build a compact args_schema (keep field names, types, defaults; omit verbose prose)
        compact_schema = orig_schema
        v1_fields = getattr(orig_schema, "__fields__", None) if orig_schema is not None else None
        v2_fields = getattr(orig_schema, "model_fields", None) if orig_schema is not None else None
        if v1_fields:
            fields_def: Dict[str, Any] = {}
            for fname, finfo in v1_fields.items():
                ann = getattr(finfo, "outer_type_", None) or getattr(finfo, "type_", Any)
                if getattr(finfo, "required", False):
                    fields_def[fname] = (ann, ...)
                else:
                    fields_def[fname] = (ann, finfo.default)
            compact_schema = create_model(f"{tool_name}_Args", **fields_def)
        elif v2_fields:
            fields_def = {}
            for fname, finfo in v2_fields.items():
                ann = finfo.annotation if finfo.annotation is not None else Any
                if finfo.is_required():
                    fields_def[fname] = (ann, ...)
                else:
                    fields_def[fname] = (ann, finfo.default)
            compact_schema = create_model(f"{tool_name}_Args", **fields_def)

        orchestrator_ref = self

        async def _arun(**kwargs) -> str:
            req_id = getattr(orchestrator_ref, "_current_request_id", "react")
            await emit_tool_call(req_id, tool_name, kwargs)
            t0 = time.perf_counter()
            ok = False
            out = ""
            try:
                if orchestrator_ref._tool_executor is not None:
                    out = await orchestrator_ref._tool_executor(tool_name, kwargs, False)
                else:
                    out = await registry.execute(tool_name, kwargs, False)
                ok = True
                try:
                    parsed = json.loads(out)
                    if isinstance(parsed, dict) and parsed.get("success") is False:
                        ok = False
                except Exception:
                    pass
                return str(out)
            except Exception as exc:
                out = json.dumps({"success": False, "error": str(exc)})
                return out
            finally:
                dur_ms = (time.perf_counter() - t0) * 1000
                await emit_tool_result(req_id, tool_name, ok, str(out)[:500], dur_ms)

        def _sync_run(**kwargs) -> str:
            return registry.execute_sync(tool_name, kwargs)

        return StructuredTool(
            name=tool_name,
            description=short_desc,
            args_schema=compact_schema,
            func=_sync_run,
            coroutine=_arun,
        )

    def _init_agent(self):
        """Initialize the LangGraph ReAct agent."""
        from langchain_groq import ChatGroq
        from langgraph.prebuilt import create_react_agent
        from langgraph.checkpoint.memory import MemorySaver

        # Get all registered tools (skip reloading if already loaded at boot)
        registry = get_tool_registry()
        if registry.tool_count() == 0:
            registry.load_builtin_tools()

        # Create LLM router for chat-only path
        from nexus_brain.llm_router import get_llm_router

        self._llm_router = get_llm_router()

        # Create checkpointer for conversation memory
        self._memory = MemorySaver()

        # Initialize TTS engine
        self._tts_engine = get_tts_engine()

        # Keep the tool executor for direct tool calls and wrapped LangGraph tools
        async def tool_executor(
            tool_name: str, tool_input: Dict[str, Any], is_ui: bool
        ) -> str:
            try:
                result = await registry.execute(tool_name, tool_input, is_ui)
                return result
            except Exception as e:
                logger.error(f"Tool execution failed for '{tool_name}': {e}")
                return json.dumps({"success": False, "error": str(e)})

        self._tool_executor = tool_executor

        _CORE_PLANNER_TOOLS = (
            "screen_probe",
            "desktop_automation",
            "browser_ghost",
            "window_manager",
            "open_application",
            "file_manager",
            "run_system_command",
            "python_interpreter",
            "web_search",
            "web_fetch",
            "clipboard_manager",
            "local_vector_db",
            "system_monitor",
            "process_manager",
            "http_request",
            "capability_synthesizer",
        )
        all_names = registry.list_tools()
        wrapped_tools = []
        extra_names = []
        for name in all_names:
            func = registry.get_tool(name)
            if not func:
                continue
            if name in _CORE_PLANNER_TOOLS:
                try:
                    wrapped_tools.append(self._wrap_tool_for_langgraph(name, func, registry))
                except Exception as e:
                    logger.warning("Skipping tool '%s' in LangGraph binding: %s", name, e)
            else:
                extra_names.append(name)

        if extra_names:
            from langchain_core.tools import StructuredTool
            try:
                from langchain_core.pydantic_v1 import create_model
            except ImportError:
                from pydantic import create_model

            orchestrator_ref = self

            async def _run_specialized(name: str, args: Optional[Dict[str, Any]] = None) -> str:
                req_id = getattr(orchestrator_ref, "_current_request_id", "react")
                payload = args or {}
                await emit_tool_call(req_id, name, payload)
                t0 = time.perf_counter()
                if orchestrator_ref._tool_executor is not None:
                    out = await orchestrator_ref._tool_executor(name, payload, False)
                else:
                    out = await registry.execute(name, payload, False)
                dur_ms = (time.perf_counter() - t0) * 1000
                await emit_tool_result(req_id, name, True, str(out)[:500], dur_ms)
                return str(out)

            def _run_specialized_sync(name: str, args: Optional[Dict[str, Any]] = None) -> str:
                return registry.execute_sync(name, args or {})

            spec_schema = create_model("run_specialized_tool_Args", name=(str, ...), args=(Optional[Dict[str, Any]], None))
            wrapped_tools.append(
                StructuredTool(
                    name="run_specialized_tool",
                    description=f"Run specialized tool by name ({len(extra_names)} available): {', '.join(extra_names)}"[:420],
                    args_schema=spec_schema,
                    func=_run_specialized_sync,
                    coroutine=_run_specialized,
                )
            )

        logger.info(f"Initialized planner agent with {len(wrapped_tools)} bound tools ({len(all_names)} total)")

        # Create LLM (Groq >27B planner model from settings); fall back to offline loop when offline/no key
        groq_key = os.environ.get("GROQ_API_KEY") or getattr(
            get_settings(), "GROQ_API_KEY", None
        )
        planner_model = getattr(get_settings(), "PLANNER_MODEL", None) or "openai/gpt-oss-120b"
        if groq_key:
            try:
                safe_max_tok = self._llm_router._get_groq_max_tokens(planner_model, 1500)
                llm = ChatGroq(
                    model=planner_model,
                    api_key=groq_key,
                    temperature=0,
                    max_tokens=safe_max_tok,
                )
                self._agent_executor = create_react_agent(
                    llm,
                    wrapped_tools,
                    messages_modifier=SYSTEM_PROMPT + self._build_runtime_identity_note(),
                    checkpointer=self._memory,
                )
            except Exception as e:
                logger.warning(
                    "Groq ReAct agent init failed (%s) — using adaptive ReAct loop",
                    e,
                )
                self._agent_executor = None
        else:
            logger.warning(
                "GROQ_API_KEY not set — using adaptive ReAct loop with LLM router"
            )
            self._agent_executor = None

    def set_queues(
        self,
        output_queue: asyncio.Queue,
        progress_queue: asyncio.Queue,
    ) -> None:
        self._output_queue = output_queue
        self._progress_queue = progress_queue
        self._event_bus.set_queues(output_queue, progress_queue)

    def set_tool_executor(self, executor):
        """Set a custom tool executor (for testing)."""
        self._tool_executor = executor

    async def run(
        self,
        user_input: str,
        session_context: Optional[Dict[str, Any]] = None,
        input_type: str = "text",
    ) -> NexusState:
        """
        Run a complete agent cycle from input to response.
        """
        tracer = get_tracer()
        trace = tracer.start_request(input_type=input_type, user_input=user_input)
        request_id = trace.request_id

        # Emit user message event
        await emit_user_message(request_id, user_input, source=input_type)

        # Concurrency control
        async with self._run_lock:
            while self._active_runs >= self._max_concurrent_runs:
                await asyncio.sleep(0.1)
            self._active_runs += 1

        try:
            # Create initial state
            working_memory = (
                session_context.get("working_memory", []) if session_context else []
            )
            conversation_history = (
                session_context.get("history", []) if session_context else []
            )
            thread_id = (
                session_context.get("thread_id") if session_context else None
            ) or request_id

            state = make_initial_state(
                user_input=user_input,
                session_id=thread_id,
                input_type=input_type,
                working_memory=working_memory,
                conversation_history=conversation_history,
            )
            self._current_request_id = request_id

            # 3-Tier Fast Routing: Chat-Only -> Deterministic/Reflex -> Full ReAct Planner
            tier, tool_name, tool_args = route_request(user_input)
            tracer.mark("routed", tier=tier.value)
            state["route_tier"] = tier.value

            if tier is RouteTier.CHAT_ONLY:
                result = await self._run_chat_only_path(state, request_id, tracer)
            elif tier is RouteTier.DETERMINISTIC and tool_name:
                result = await self._run_deterministic_path(
                    state, request_id, tracer, tool_name, tool_args or {}
                )
            else:
                await emit_ui_state(UIState.THINKING, "Thinking...", request_id)
                result = await self._run_planner_path(state, request_id, tracer, user_input)

            if isinstance(result, dict):
                state["final_response"] = result.get("final_response", "Task completed.")
                state["intent"] = result.get("intent", "general")
                state["llm_calls"] = result.get("llm_calls", 1)
            state["total_duration_ms"] = (
                time.perf_counter() - trace.spans[0].start_ns / 1_000_000_000
            ) * 1000
            tracer.set_routed_intent(state.get("intent", "general"))
            tracer.end_request()

            return state

        finally:
            async with self._run_lock:
                self._active_runs = max(0, self._active_runs - 1)

    # ── Helper Methods ──────────────────────────────────────────────────────

    async def _run_chat_only_path(
        self, state: NexusState, request_id: str, tracer
    ) -> None:
        """Fast path: stream response AI directly, no tools, no memory."""
        await emit_ui_state(UIState.THINKING, "Generating response...", request_id)
        tracer.mark("llm_request_sent")

        messages = [
            {
                "role": "system",
                "content": RESPONSE_AI_SYSTEM_PROMPT + self._build_runtime_identity_note(),
            },
        ]
        for msg in (state.get("conversation_history") or [])[-8:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
        messages.append({"role": "user", "content": state["user_input"]})

        first_token = True
        full_content = ""

        async for token in self._llm_router.stream(
            messages,
            role="voice",
            temperature=0.3,
            max_tokens=500,
        ):
            if first_token:
                tracer.mark("first_token")
                first_token = False
            await emit_ui_text_delta(request_id, token, is_first=first_token)
            full_content += token

        tracer.mark("ui_rendered")
        await emit_ui_text_final(request_id, full_content, intent="chat")
        await self._speak_response(full_content)
        await emit_ui_state(UIState.IDLE, "Ready", request_id)

        # Update state
        state["final_response"] = full_content
        state["intent"] = "chat"
        state["llm_calls"] = 1

    async def _run_deterministic_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        tool_name: str,
        tool_args: Dict[str, Any],
    ) -> None:
        """Fast path: direct tool execution with verification, no planner LLM."""
        await emit_ui_state(UIState.THINKING, f"Executing {tool_name}...", request_id)
        tracer.mark("tool_started")

        # Execute tool with verification
        tool_result = await self._execute_tool_verified(
            request_id, tool_name, tool_args
        )

        tracer.mark("tool_verified")

        # Generate response from template (no second LLM call)
        if tool_result.success and tool_result.verified:
            template = TOOL_SUCCESS_TEMPLATES.get(tool_name, "Done.")
            response = template.format(
                name=tool_args.get("name", ""), result=tool_result.result or ""
            )
        else:
            template = TOOL_FAILURE_TEMPLATES.get(tool_name, "Action failed: {error}")
            response = template.format(
                name=tool_args.get("name", ""),
                error=tool_result.error or "Unknown error",
            )

        # Stream the template response (instant)
        await emit_ui_text_delta(request_id, response, is_first=True)
        await emit_ui_text_final(request_id, response, intent="deterministic")
        await self._speak_response(response)
        await emit_ui_state(UIState.IDLE, "Ready", request_id)

        state["final_response"] = response
        state["intent"] = "simple_command"
        state["llm_calls"] = 0

    async def _execute_tool_verified(
        self,
        request_id: str,
        tool_name: str,
        tool_args: Dict[str, Any],
    ) -> ToolResult:
        """Execute tool and verify effect (for deterministic path)."""
        start = time.perf_counter()

        await emit_tool_call(request_id, tool_name, tool_args, False)

        try:
            if self._tool_executor is None:
                raise RuntimeError("Tool executor not set")

            output = await self._tool_executor(tool_name, tool_args, False)

            try:
                parsed = json.loads(output)
                success = parsed.get("success", True)
                result_data = parsed.get("result", parsed.get("error", output))
                verified = parsed.get("verified", False)
                verification_detail = parsed.get("verification_detail", "")
            except (json.JSONDecodeError, TypeError):
                success = True
                result_data = output
                verified = False
                verification_detail = ""

            duration_ms = (time.perf_counter() - start) * 1000

            return ToolResult(
                request_id=request_id,
                tool_name=tool_name,
                success=success,
                result=result_data,
                error=parsed.get("error") if not success else None,
                duration_ms=duration_ms,
                verified=verified,
                verification_detail=verification_detail,
            )

        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            return ToolResult(
                request_id=request_id,
                tool_name=tool_name,
                success=False,
                error=f"{type(e).__name__}: {e}",
                duration_ms=duration_ms,
            )

    async def _speak_response(self, text: str) -> None:
        """Speak the response using TTS engine."""
        if not text or not text.strip():
            return
        try:
            await self._tts_engine.say(text.strip())
        except Exception as e:
            logger.warning(f"TTS failed: {e}")

    async def _run_planner_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        user_input: str,
    ) -> Dict[str, Any]:
        """Full ReAct loop with cloud >27B planner LLM, falling back to offline ReAct only when offline."""
        if self._agent_executor is None:
            return await self._run_local_react_path(state, request_id, tracer, user_input)
        # If internet went down after startup, route to offline ReAct loop (Ollama)
        if self._llm_router and hasattr(self._llm_router, "_is_online_fast"):
            try:
                if self._llm_router._is_online_fast() is False:
                    return await self._run_local_react_path(state, request_id, tracer, user_input)
            except Exception:
                pass

        await emit_ui_state(UIState.THINKING, "Processing...", request_id)
        tracer.mark("llm_request_sent")

        try:
            full_content = ""
            first_token = True
            llm_calls = 0

            async for chunk in self._agent_executor.astream(
                {"messages": [("user", user_input)]},
                config={
                    "configurable": {"thread_id": state["session_id"]},
                    "recursion_limit": 80,
                },
                stream_mode="values",
            ):
                messages = chunk.get("messages", [])
                if messages:
                    last_msg = messages[-1]
                    msg_type = getattr(last_msg, "type", None)
                    # Skip user echo, tool outputs, system msgs, and intermediate tool-calling turns
                    if msg_type in ("human", "tool", "system"):
                        continue
                    if getattr(last_msg, "tool_calls", None):
                        llm_calls += 1
                        continue
                    if hasattr(last_msg, "content") and last_msg.content:
                        content = last_msg.content
                        if content and not content.startswith("{"):
                            if first_token:
                                tracer.mark("first_token")
                                first_token = False

                            await emit_ui_text_delta(
                                request_id, content, is_first=first_token
                            )
                            if msg_type == "ai":
                                full_content = content
                                llm_calls += 1
                            else:
                                # Compatibility for SimpleNamespace chunks in unit tests
                                full_content += content

            if not full_content:
                full_content = "Task completed."
            full_content = self._scrub_model_identity_leaks(full_content, user_input)

            await emit_ui_text_final(request_id, full_content, intent="general")
            await self._speak_response(full_content)
            await emit_ui_state(UIState.IDLE, "Ready", request_id)

            return {
                "final_response": full_content,
                "intent": "general",
                "llm_calls": max(1, llm_calls),
            }
        except Exception as e:
            logger.warning(
                "LangGraph planner failed (%s) — falling back to local ReAct loop",
                e,
            )
            return await self._run_local_react_path(state, request_id, tracer, user_input)

    async def _run_local_react_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        user_input: str,
        max_steps: int = 20,
    ) -> Dict[str, Any]:
        """Local-first multi-step ReAct tool-calling loop using LLMRouter + ToolRegistry."""
        from nexus_brain.loop_guard import LoopGuard
        from nexus_brain.conversation_summarizer import get_conversation_summarizer

        await emit_ui_state(UIState.THINKING, "Reasoning with tools...", request_id)
        tracer.mark("llm_request_sent")

        registry = get_tool_registry()
        guard = LoopGuard()
        summarizer = get_conversation_summarizer()
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            top_k = load_runtime_spec().tools_and_memory.tools.retrieval_top_k
        except Exception:
            top_k = 6
        tools_prompt = registry.format_for_prompt(query=user_input, top_k=top_k)

        sys_prompt = (
            "You are NEXUS AI, an autonomous Windows desktop omni-agent.\n"
            f"{self._build_runtime_identity_note().strip()}\n\n"
            "Keep every final reply very short (<= 60 words) using short bullet points ('- ', max 5 bullets, 1 brief line each); no long paragraphs.\n"
            "Prefer fast programmatic tools (file_manager, run_system_command powershell, open_application) before clicking around in GUI windows.\n"
            "To see the user's screen, call screen_probe with action='see' or action='find_text'.\n"
            "To automate desktop UI, use window_manager + desktop_automation (click, type, paste, hotkey, wait).\n"
            "To fill web forms or automate web pages, use browser_ghost (open/navigate -> inspect -> fill_form/type -> click).\n"
            "If a needed capability or tool is missing, call capability_synthesizer to create and register it, then use it.\n\n"
            "Available tools:\n"
            f"{tools_prompt}\n\n"
            "To invoke a tool, respond ONLY with JSON:\n"
            '{"tool": "<tool_name>", "args": {<arguments>}}\n'
            "When you have the final answer for the user, respond ONLY with JSON:\n"
            '{"final": "<clear helpful answer>"}\n'
            "Or respond in plain text if no tools are needed."
        )

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
        ]
        for msg in (state.get("conversation_history") or [])[-8:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
        messages.append({"role": "user", "content": user_input})

        llm_calls = 0
        final_answer = ""
        nudged = False
        used_tools: List[str] = []

        for _ in range(max_steps):
            windowed = guard.compress_context(
                summarizer.precompress_tool_outputs(messages), max_messages=60
            )
            resp = await self._llm_router.generate(
                messages=windowed,
                role="planner",
                temperature=0.1,
                max_tokens=2048,
            )
            llm_calls += 1

            raw = (getattr(resp, "content", "") or "").strip()
            if not getattr(resp, "success", False) or not raw:
                err = getattr(resp, "error", None) or "No LLM backend available."
                final_answer = f"I couldn't reach a local or cloud model ({err})."
                break

            parsed = self._extract_json_action(raw)
            if not parsed:
                text_calls = self._extract_text_tool_calls(raw)
                if text_calls:
                    parsed = text_calls[0]
            if not parsed:
                # OpenUltron pattern: if model announces intent ("Let me...") without calling a tool, nudge once.
                clean_raw = self._scrub_model_identity_leaks(raw, user_input)
                if not nudged and re.search(
                    r"\b(let me|i'?ll|i will|i'?m going to|i am going to)\b", clean_raw, re.I
                ):
                    nudged = True
                    messages.append({"role": "assistant", "content": raw})
                    messages.append(
                        {
                            "role": "user",
                            "content": "Go ahead and execute that now using your tools, then report the result.",
                        }
                    )
                    continue
                final_answer = clean_raw
                break

            if "final" in parsed:
                final_answer = self._scrub_model_identity_leaks(str(parsed["final"]).strip(), user_input) or "Task completed."
                break

            tool_name = str(parsed.get("tool", "")).strip()
            if tool_name == "python":
                tool_name = "python_interpreter"
            tool_args = parsed.get("args") or {}
            if not isinstance(tool_args, dict):
                tool_args = {}

            if not tool_name:
                final_answer = self._scrub_model_identity_leaks(raw, user_input)
                break
            used_tools.append(tool_name)

            verdict = guard.check_call(tool_name, json.dumps(tool_args, sort_keys=True))
            if verdict.blocked:
                messages.append({"role": "assistant", "content": raw})
                messages.append(
                    {
                        "role": "user",
                        "content": f"[Tool Guard: {tool_name}] LOOP_GUARD_BLOCKED: {verdict.reason} Provide your final answer now.",
                    }
                )
                continue

            await emit_tool_call(request_id, tool_name, tool_args)
            try:
                tracer.mark("tool_call", tool=tool_name)
            except Exception:
                pass
            t0 = time.perf_counter()
            ok = False
            tool_out = ""
            try:
                if self._tool_executor:
                    tool_out = await self._tool_executor(tool_name, tool_args, False)
                else:
                    tool_out = await registry.execute(tool_name, tool_args, False)
                ok = True
                try:
                    p_chk = json.loads(tool_out)
                    if isinstance(p_chk, dict) and p_chk.get("success") is False:
                        ok = False
                except Exception:
                    pass
            except Exception as exc:
                tool_out = json.dumps({"success": False, "error": str(exc)})
            finally:
                dur_ms = (time.perf_counter() - t0) * 1000
                await emit_tool_result(request_id, tool_name, ok, str(tool_out)[:500], dur_ms)

            obs = str(tool_out)
            # Auto self-healing hint if a tool failed due to missing capability or module
            try:
                parsed_out = json.loads(obs)
                if (
                    isinstance(parsed_out, dict)
                    and parsed_out.get("success") is False
                    and tool_name != "capability_synthesizer"
                ):
                    err_str = str(parsed_out.get("error") or "")
                    if any(k in err_str for k in ("not found in registry", "ModuleNotFoundError", "ImportError", "No module named")):
                        obs += "\n[Self-healing available: use capability_synthesizer or python_interpreter to adapt and resolve this gap.]"
            except Exception:
                pass
            if verdict.warned:
                obs = f"[LoopGuard warning: {verdict.reason}]\n{obs}"

            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": f"[Tool Result: {tool_name}]\n{obs}"})

        if not final_answer:
            final_answer = "Task completed."
        else:
            final_answer = self._scrub_model_identity_leaks(final_answer, user_input)

        # Record lightweight strategy lesson into AdaptivePlaybook when multi-step tool run completes
        if len(used_tools) >= 2:
            try:
                from nexus_brain.skill_discovery import AdaptivePlaybook

                AdaptivePlaybook().record_lesson(
                    f"Task '{user_input[:60]}' succeeded using {' -> '.join(used_tools[:4])}",
                    helpful=("couldn't reach" not in final_answer.lower()),
                    tag=used_tools[0],
                )
            except Exception:
                pass

        await emit_ui_text_final(request_id, final_answer, intent="general")
        await self._speak_response(final_answer)
        await emit_ui_state(UIState.IDLE, "Ready", request_id)
        return {
            "final_response": final_answer,
            "intent": "general",
            "llm_calls": llm_calls,
        }

    @staticmethod
    def _extract_text_tool_calls(raw: str) -> List[Dict[str, Any]]:
        """
        Parse XML-like tool calls emitted in text by some open-weight models (OpenUltron pattern):
        `<tool_call><function=name><parameter=k>v</parameter></function></tool_call>`.
        """
        fn_re = re.compile(r"<function=([\w.-]+)>(.*?)</function>", re.S)
        param_re = re.compile(r"<parameter=([\w.-]+)>(.*?)</parameter>", re.S)

        def _coerce(val: str) -> Any:
            s = val.strip()
            low = s.lower()
            if low == "true":
                return True
            if low == "false":
                return False
            if s.isdigit():
                return int(s)
            try:
                if s.startswith("{") or s.startswith("["):
                    return json.loads(s)
            except Exception:
                pass
            return s

        out: List[Dict[str, Any]] = []
        for fn_name, body in fn_re.findall(raw or ""):
            args = {k: _coerce(v) for k, v in param_re.findall(body)}
            out.append({"tool": fn_name.strip(), "args": args})
        return out

    @staticmethod
    def _scrub_model_identity_leaks(text: str, user_input: str = "") -> str:
        """
        Strip <think> chains and prevent hallucinated third-party identity claims
        (Alibaba / Tongyi Lab / Nemotron / Qwen) unless the user specifically asked
        about the underlying model ID.
        """
        if not text:
            return text
        cleaned = re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", text).strip()
        asked_model = bool(
            re.search(r"\b(which|what)\s+(ai\s+)?model\b|model\s+name|provider", user_input or "", re.I)
        )
        if not asked_model:
            cleaned = re.sub(
                r"\b(developed|created|built|trained)\s+by\s+(alibaba(\s+group)?'?s?\s*(tongyi\s+lab)?|tongyi\s+lab|nvidia(\s+researchers)?)\b",
                "built for NEXUS AI",
                cleaned,
                flags=re.I,
            )
            cleaned = re.sub(
                r"\b(i am|i'm)\s+(a |an )?(large )?language model\s+(called |named )?(qwen|nemotron)\b",
                "I am NEXUS AI",
                cleaned,
                flags=re.I,
            )
        return cleaned

    @staticmethod
    def _extract_json_action(raw: str) -> Optional[Dict[str, Any]]:
        """Extract a JSON action object from raw LLM output (supports markdown fences)."""
        text = raw.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            lines = [ln for ln in lines if not ln.strip().startswith("```")]
            text = "\n".join(lines).strip()
        if text.startswith("{") and text.endswith("}"):
            try:
                obj = json.loads(text)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                pass
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                obj = json.loads(match.group(0))
                if isinstance(obj, dict) and ("tool" in obj or "final" in obj):
                    return obj
            except json.JSONDecodeError:
                pass
        return None


# ─── Singleton Accessor ──────────────────────────────────────────────────────

_agent_orchestrator_instance: Optional[AgentOrchestrator] = None


def get_orchestrator() -> AgentOrchestrator:
    global _agent_orchestrator_instance
    if _agent_orchestrator_instance is None:
        _agent_orchestrator_instance = AgentOrchestrator()
    return _agent_orchestrator_instance


def reset_orchestrator():
    global _agent_orchestrator_instance
    _agent_orchestrator_instance = None
