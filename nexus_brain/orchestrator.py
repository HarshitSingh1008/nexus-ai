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
from nexus_tools.registry import (
    extract_tool_description,
    get_tool_registry,
    is_tool_output_success,
)
from nexus_audio.audio_processor import extract_ready_sentences
from nexus_audio.tts_engine import get_tts_engine
from nexus_brain.persona import (
    build_voice_persona_prompt,
    format_fast_reply,
    get_conversational_temperature,
    get_planning_temperature,
)

logger = logging.getLogger("nexus.orchestrator")

_TOOL_LEAK_TOKEN_RE = re.compile(
    r"(<think>|<tool_call>|<function=[\w.\-]+>|```\s*tool\b|\{\s*\"(?:tool|function|tool_input)\"\s*:|^\s*(?:THOUGHT|ACTION|ACTION INPUT|OBSERVATION|TOOL CALL|FUNCTION_CALL)\s*:)",
    re.I | re.M,
)


def contains_tool_leak(text: str) -> bool:
    """Return True if *text* contains internal tool JSON, XML tags, or ReAct scaffolding."""
    if not text:
        return False
    return bool(_TOOL_LEAK_TOKEN_RE.search(text))


def sanitize_assistant_output(text: str) -> str:
    """
    Canonical UI-boundary sanitizer (Rule #3 / P1.7): strip `<think>`, `<tool_call>`,
    `<function=...>`, fenced tool blocks, ReAct Thought/Action/Observation lines,
    and standalone raw JSON tool payloads before any text reaches the user surface.
    """
    if not text:
        return ""

    cleaned = text
    for pat in (
        re.compile(r"<think>[\s\S]*?(?:</think>|$)", re.I),
        re.compile(r"<tool_call>[\s\S]*?(?:</tool_call>|$)", re.I),
        re.compile(r"<function=[\w.\-]+>[\s\S]*?(?:</function>|$)", re.I),
        re.compile(r"```tool\b[\s\S]*?(?:```|$)", re.I),
        re.compile(r'```(?:json)?\s*\{[\s\S]*?"(?:tool|function|tool_input|final)"[\s\S]*?```', re.I),
    ):
        cleaned = pat.sub("", cleaned)

    cleaned = re.sub(
        r"^\s*(?:TOOL CALL\s*:?|FUNCTION_CALL\s*:?|THOUGHT\s*:|ACTION\s*:|ACTION INPUT\s*:|OBSERVATION\s*:|PLAN\s*:).*$",
        "",
        cleaned,
        flags=re.I | re.M,
    )

    kept_lines: List[str] = []
    for line in cleaned.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, dict) and any(
                    k in parsed for k in ("tool", "args", "function", "tool_input", "final")
                ):
                    if "final" in parsed and isinstance(parsed["final"], str):
                        kept_lines.append(parsed["final"].strip())
                    continue
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
            if '"tool"' in stripped or '"function"' in stripped:
                continue
        kept_lines.append(" ".join(line.split()))

    cleaned = "\n".join(kept_lines).strip()
    if cleaned.startswith("{") or cleaned.startswith("["):
        try:
            parsed_all = json.loads(cleaned)
            if isinstance(parsed_all, dict) and "final" in parsed_all:
                cleaned = str(parsed_all["final"]).strip()
            else:
                return ""
        except (json.JSONDecodeError, TypeError, ValueError):
            if any(tok in cleaned for tok in ('"tool"', '"args"', '"function"', '"tool_input"')):
                return ""

    return cleaned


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

# Chat-only patterns (greetings, farewells, thanks, banter, jokes, casual chat — never hijack tool/research/task prompts)
CHAT_ONLY_PATTERNS = [
    r"^(?:hello|hi|hey|yo|sup|hiya)(?:\s+(?:there|nexus|assistant|buddy|friend))?[\s!.,?]*$",
    r"^good\s+(?:morning|evening|afternoon|night)(?:\s+nexus)?[\s!.,?]*$",
    r"^(?:how\s+are\s+you(?:\s+doing)?|what'?s\s+up|how'?s\s+it\s+going|how'?s\s+your\s+day)(?:\s+today)?[\s!.,?]*$",
    r"^(?:thanks|thank\s+you)(?:\s+(?:for\s+your\s+help|very\s+much|so\s+much|a\s+lot))?[\s!.,?]*$",
    r"^(?:bye|goodbye|see\s+you(?:\s+later)?|see\s+ya|catch\s+you\s+later|nice\s+to\s+meet(?:\s+you)?|have\s+a\s+(?:good|great)\s+(?:day|night|one)|take\s+care)[\s!.,?]*$",
    r"^(?:who\s+are\s+you|what\s+can\s+you\s+do|help)[\s!.,?]*$",
    r"^(?:tell\s+me\s+(?:a\s+)?(?:joke|story|fun\s+fact|riddle)|make\s+me\s+laugh|roast\s+me|motivate\s+me|cheer\s+me\s+up|compliment\s+me|sing\s+(?:me\s+)?a\s+song)[\s!.,?]*$",
    r"^(?:give\s+me\s+(?:some\s+)?advice|let'?s\s+chat|talk\s+to\s+me|i'?m\s+bored|you'?re\s+(?:funny|awesome|cool|great|smart|hilarious))[\s!.,?]*$",
    r"^(?:are\s+you\s+(?:there|awake|ready|alive|happy|bored|real)|what'?s\s+your\s+favorite\s+\w+|do\s+you\s+like\s+\w+)[\s!.,?]*$",
    r"^i\s+(?:had\s+a|am\s+feeling|feel|am)\s+(?:good|great|bad|rough|tired|bored|happy|sad|excited|stressed)(?:\s+day|\s+today)?[\s!.,?]*$",
]

_COMPILED_CHAT_ONLY = [re.compile(p, re.IGNORECASE) for p in CHAT_ONLY_PATTERNS]

_WAKE_PREFIX_RE = re.compile(
    r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)(?:[\s,!.:;?]+|$)",
    re.IGNORECASE,
)


def _strip_wake_prefixes(user_input: str) -> str:
    """Strip one or more leading wake-word / filler prefixes (e.g. 'Hey Nexus. Hey Nexus ...')."""
    text = (user_input or "").strip()
    while text:
        updated = _WAKE_PREFIX_RE.sub("", text, count=1).strip()
        if updated == text:
            break
        text = updated
    return text

# Response AI system prompt (Chat-Only path)
RESPONSE_AI_SYSTEM_PROMPT = (
    build_voice_persona_prompt("chat")
    + "\nNever claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab.\n"
    + "If asked what AI model you are using, directly state the active model name and backend from the runtime info below.\n"
    + "Never mention tools, function names, JSON, internal steps, or technical details."
)


def route_request(
    user_input: str,
) -> Tuple[RouteTier, Optional[str], Optional[Dict[str, Any]]]:
    """Three-tier router: returns (tier, tool_name, tool_args) or (tier, None, None)."""
    stripped = _strip_wake_prefixes(user_input)
    if not stripped:
        return RouteTier.CHAT_ONLY, None, None
    text = stripped.lower()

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
        from nexus_brain.reflex_router import ReflexRouter, split_clauses

        clauses = split_clauses(stripped)
        reflex_hits = ReflexRouter().route(stripped)
        # Allow deterministic path for a single clause, or for a multi-clause chain
        # ONLY when every clause matched a reflex (ReflexRouter returns [] on any miss).
        if reflex_hits and (len(reflex_hits) == 1 or len(reflex_hits) == len(clauses)):
            if len(reflex_hits) == 1:
                hit = reflex_hits[0]
                args = dict(hit.tool_args)
                if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
                    args["name"] = args.pop("app_name")
                return RouteTier.DETERMINISTIC, hit.tool_name, args
            # Multi-clause deterministic chain: package as a synthetic batch
            packed = []
            for hit in reflex_hits:
                args = dict(hit.tool_args)
                if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
                    args["name"] = args.pop("app_name")
                packed.append({"intent": hit.intent, "tool_name": hit.tool_name, "tool_args": args, "clause": hit.clause})
            return RouteTier.DETERMINISTIC, "__reflex_chain__", {"steps": packed}
    except Exception as exc:
        logger.warning("ReflexRouter failed for '%s': %s", stripped[:60], exc, exc_info=True)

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

SYSTEM_PROMPT = (
    build_voice_persona_prompt("planner")
    + "\nReason independently and adapt to any request.\n\n"
    + """TOOLS & SELF-HEALING:
- Fast OS & file tasks: Prefer `file_manager` (search/read/write/list) or `run_system_command` (e.g. `powershell` `-Command` for finding files across drives, creating Start Menu `.lnk` shortcuts, `explorer /select,<path>`) BEFORE clicking around in GUI windows.
- Screen vision: `screen_probe` (`see` for active window, UI controls with cx/cy coordinates, and live OCR text; `find_text` for clickable coordinates).
- Desktop & apps: `open_application`, `window_manager`, `desktop_automation` (`click`, `type`, `paste`, `hotkey`, `scroll`, `wait`, `screenshot`). Never repeat the same UI action >2 times without switching strategy.
- Web & forms: `browser_ghost` (persistent session: `open`/`navigate`, `inspect`, `fill_form`, `type`, `click`, `select`, `extract`, `close`), `web_search`, `web_fetch`, `http_request`.
- Code & memory: `python_interpreter` (use `python_interpreter`, never `python`), `clipboard_manager`, `local_vector_db`, `system_monitor`, `process_manager`.
- Self-healing: If no built-in tool fits a task or a tool fails due to a missing capability, call `capability_synthesizer` to forge and register a new Python tool, then invoke it with `run_specialized_tool` (or use `python_interpreter`).
- Specialized tools (`chief_of_staff`, `focus_guard`, `walkthrough`, `pdf_reader`, `document_builder`, `email_client`, `calendar_manager`, `git_operations`, `code_editor_control`, `image_processor`, `data_analyzer`, `db_query`, `apply_patch`, `scheduler`, `skill_manager`, `mcp_bridge`, `notification_sender`, `workflow_macro`, `web_manager`, `think`, `knowledge_memory`, `device_control`, `approval_guard`, `security_recon`): invoke via `run_specialized_tool`.
- Only use tools when needed; keep final spoken replies warm, natural, crisp, and completely free of internal tool JSON."""
)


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
    _agent_executor_val: Any = field(default=None, init=False, repr=False)
    _planner_initialized: bool = field(default=False, init=False, repr=False)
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
            except Exception as exc:
                logger.debug("Runtime identity note lookup failed: %s", exc)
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
            raw_desc = func.description or ""
        else:
            tmp = StructuredTool.from_function(func)
            orig_schema = tmp.args_schema
            raw_desc = tmp.description or ""

        if " - " in raw_desc:
            raw_desc = raw_desc.split(" - ", 1)[1]
        meta = registry.get_metadata(tool_name)
        meta_desc = meta.description.strip() if (meta and meta.description) else ""
        short_desc = (
            raw_desc.strip().splitlines()[0].strip()[:100]
            or meta_desc[:100]
            or extract_tool_description(func)[:100]
        )
        if not short_desc:
            raise ValueError(f"Tool '{tool_name}' produced a blank LangGraph description.")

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
                ok, _ = is_tool_output_success(out)
                return json.dumps(out) if isinstance(out, dict) else str(out)
            except Exception as exc:
                logger.error("Wrapped tool '%s' raised: %s", tool_name, exc, exc_info=True)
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
        """Wire fast runtime dependencies; defer heavy LangGraph/ChatGroq build until first planner turn."""
        from langgraph.checkpoint.memory import MemorySaver

        registry = get_tool_registry()
        if registry.tool_count() == 0:
            registry.load_builtin_tools()

        from nexus_brain.llm_router import get_llm_router

        self._llm_router = get_llm_router()
        self._memory = MemorySaver()
        self._tts_engine = get_tts_engine()
        self._planner_initialized = False

        async def tool_executor(
            tool_name: str, tool_input: Dict[str, Any], is_ui: bool
        ) -> str:
            try:
                result = await registry.execute(tool_name, tool_input, is_ui)
                return result
            except Exception as e:
                logger.error(f"Tool execution failed for '{tool_name}': {e}", exc_info=True)
                return json.dumps({"success": False, "error": str(e)})

        self._tool_executor = tool_executor

    @property
    def _agent_executor(self) -> Any:
        if self._agent_executor_val is None and not self._planner_initialized:
            self._ensure_planner_agent()
        return self._agent_executor_val

    @_agent_executor.setter
    def _agent_executor(self, value: Any) -> None:
        self._agent_executor_val = value
        self._planner_initialized = True

    def _ensure_planner_agent(self) -> None:
        """Lazily build the LangGraph ChatGroq ReAct agent on first planner access."""
        if self._agent_executor_val is not None or self._planner_initialized:
            return
        self._planner_initialized = True

        registry = get_tool_registry()
        if registry.tool_count() == 0:
            registry.load_builtin_tools()

        groq_key = os.environ.get("GROQ_API_KEY") or getattr(
            get_settings(), "GROQ_API_KEY", None
        )
        planner_model = getattr(get_settings(), "PLANNER_MODEL", None) or "openai/gpt-oss-120b"
        if not groq_key:
            logger.warning("GROQ_API_KEY not set — using adaptive ReAct loop with LLM router")
            self._agent_executor_val = None
            return

        from langchain_groq import ChatGroq
        from langgraph.prebuilt import create_react_agent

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
                ok = False
                out = ""
                try:
                    if orchestrator_ref._tool_executor is not None:
                        out = await orchestrator_ref._tool_executor(name, payload, False)
                    else:
                        out = await registry.execute(name, payload, False)
                    ok, _ = is_tool_output_success(out)
                    return json.dumps(out) if isinstance(out, dict) else str(out)
                except Exception as exc:
                    logger.error("Specialized tool '%s' failed: %s", name, exc, exc_info=True)
                    out = json.dumps({"success": False, "error": str(exc)})
                    return out
                finally:
                    dur_ms = (time.perf_counter() - t0) * 1000
                    await emit_tool_result(req_id, name, ok, str(out)[:500], dur_ms)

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

        try:
            if hasattr(self._llm_router, "_get_groq_max_tokens"):
                safe_max_tok = self._llm_router._get_groq_max_tokens(planner_model, 1500)
            else:
                safe_max_tok = 1500
            llm = ChatGroq(
                model=planner_model,
                api_key=groq_key,
                temperature=0.2,
                streaming=False,
                max_tokens=safe_max_tok,
            )
            self._agent_executor_val = create_react_agent(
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
            self._agent_executor_val = None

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

    def set_tts_engine(self, engine) -> None:
        """Attach the shared TTS engine (the same instance the overlay uses)."""
        if engine is not None:
            self._tts_engine = engine

    async def run(
        self,
        user_input: str,
        session_context: Optional[Dict[str, Any]] = None,
        input_type: str = "text",
    ) -> NexusState:
        """
        Run a complete agent cycle from input to response.
        """
        cleaned_input = user_input.strip() if isinstance(user_input, str) else ""
        tracer = get_tracer()
        trace = tracer.start_request(input_type=input_type, user_input=cleaned_input)
        request_id = trace.request_id

        if not cleaned_input:
            logger.warning("Handoff[input->orchestrator] rejected empty user_input (req=%s, source=%s)", request_id, input_type)
            err_msg = "Please provide a message or command."
            state = make_initial_state(user_input="", session_id=request_id, input_type=input_type)
            state["route_tier"] = "error"
            state["final_response"] = err_msg
            state["intent"] = "error"
            state["llm_calls"] = 0
            await emit_ui_text_final(request_id, err_msg, intent="error")
            await emit_ui_state(UIState.IDLE, "Ready", request_id)
            tracer.end_request()
            return state

        logger.info("Handoff[input->orchestrator] req=%s source=%s chars=%d", request_id, input_type, len(cleaned_input))
        # Emit user message event
        await emit_user_message(request_id, cleaned_input, source=input_type)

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
                user_input=cleaned_input,
                session_id=thread_id,
                input_type=input_type,
                working_memory=working_memory,
                conversation_history=conversation_history,
            )
            self._current_request_id = request_id

            # 3-Tier Fast Routing: Chat-Only -> Deterministic/Reflex -> Full ReAct Planner
            tier, tool_name, tool_args = route_request(cleaned_input)
            tracer.mark("routed", tier=tier.value)
            state["route_tier"] = tier.value
            logger.info("Handoff[orchestrator->route] req=%s tier=%s tool=%s", request_id, tier.value, tool_name or "-")

            if tier is RouteTier.CHAT_ONLY:
                result = await self._run_chat_only_path(state, request_id, tracer)
            elif tier is RouteTier.DETERMINISTIC and tool_name:
                result = await self._run_deterministic_path(
                    state, request_id, tracer, tool_name, tool_args or {}
                )
            else:
                await emit_ui_state(UIState.THINKING, "Thinking...", request_id)
                result = await self._run_planner_path(state, request_id, tracer, cleaned_input)

            if isinstance(result, dict):
                state["final_response"] = result.get("final_response", "Task completed.")
                state["intent"] = result.get("intent", "general")
                state["llm_calls"] = result.get("llm_calls", 1)
            state["final_response"] = sanitize_assistant_output(state.get("final_response", "")) or state.get("final_response", "")
            state["total_duration_ms"] = (
                time.perf_counter() - trace.spans[0].start_ns / 1_000_000_000
            ) * 1000
            tracer.set_routed_intent(state.get("intent", "general"))
            tracer.end_request()

            # Fire-and-forget durable fact extraction for meaningful non-deterministic turns
            if tier is not RouteTier.DETERMINISTIC and len(cleaned_input) >= 8:
                final_txt = str(state.get("final_response") or "").strip()
                if final_txt and "couldn't reach" not in final_txt.lower():
                    self._schedule_fact_extraction(cleaned_input, final_txt)

            return state

        finally:
            async with self._run_lock:
                self._active_runs = max(0, self._active_runs - 1)

    # ── Helper Methods ──────────────────────────────────────────────────────

    def _local_clock_response(self, tool_args: Optional[Dict[str, Any]] = None) -> str:
        """Fast local time/date response (no tools, no LLM)."""
        args = dict(tool_args or {})
        mode = str(args.get("mode") or "time").lower()
        try:
            return format_fast_reply("__local_clock__", {"mode": mode}, None)
        except Exception:
            from datetime import datetime
            now = datetime.now()
            if mode == "date":
                return now.strftime("It's %A, %B %d, %Y.")
            if mode == "datetime":
                return now.strftime("It's %A, %B %d, %Y at %I:%M %p.").replace(" 0", " ")
            return now.strftime("It's %I:%M %p.").lstrip("0").replace(" 0", " ")

    def _build_persistent_memory_block(self, query: str, max_tokens: int = 250) -> str:
        """
        Load a compact persistent memory snippet (capped at ~250 tokens) from
        UserProfileStore (`recall` + `USER.md`) and KnowledgeGraphMemory search hits.
        """
        sections: List[str] = []
        try:
            from nexus_memory.user_profile import get_user_profile

            profile = get_user_profile()
            facts = profile.recall(limit=8)
            if facts:
                sections.append("Remembered user facts: " + "; ".join(str(f) for f in facts[:8]))
            md_text = (profile.read_profile() or "").strip()
            if md_text:
                md_lines = [
                    ln.strip("- ").strip()
                    for ln in md_text.splitlines()
                    if ln.strip() and not ln.strip().startswith("#")
                ]
                if md_lines:
                    sections.append("User profile: " + "; ".join(md_lines[:6]))
        except Exception as exc:
            logger.debug("UserProfileStore recall skipped: %s", exc)

        try:
            q_terms = [w for w in re.findall(r"[A-Za-z0-9_]{3,}", query or "") if len(w) >= 3]
            if q_terms:
                from nexus_memory.knowledge_graph import get_knowledge_graph

                kg = get_knowledge_graph()
                hits: List[str] = []
                seen_ids = set()
                for term in q_terms[:3]:
                    for item in kg.search(term, top_k=3):
                        eid = item.get("key") or item.get("entity_id")
                        if eid in seen_ids:
                            continue
                        seen_ids.add(eid)
                        meta = item.get("metadata") or {}
                        name = meta.get("name") or item.get("name") or eid
                        etype = meta.get("entity_type") or item.get("entity_type") or "concept"
                        summary = item.get("content") or (item.get("properties") or {}).get("content") or ""
                        label = f"{name} ({etype})"
                        hits.append(f"{label}: {str(summary)[:80]}" if summary else label)
                        if len(hits) >= 4:
                            break
                    if len(hits) >= 4:
                        break
                if hits:
                    sections.append("Knowledge graph context: " + "; ".join(hits))
        except Exception as exc:
            logger.debug("KnowledgeGraphMemory search skipped: %s", exc)

        if not sections:
            return ""

        block = "\n".join(sections)
        max_chars = max(200, int(max_tokens) * 4)
        if len(block) > max_chars:
            block = block[: max_chars - 3].rstrip() + "..."
        return f"\n\n[Persistent Memory]\n{block}"

    def _schedule_fact_extraction(self, user_input: str, final_response: str) -> None:
        """Fire non-blocking durable fact extraction after response/TTS start."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._extract_and_store_facts(user_input, final_response))
        except RuntimeError:
            pass

    async def _extract_and_store_facts(self, user_input: str, final_response: str) -> None:
        """Extract durable non-secret user facts in background and store in UserProfileStore."""
        try:
            from nexus_memory.fact_extractor import FactExtractor
            from nexus_memory.user_profile import get_user_profile
            from nexus_tools.security_guard import looks_secret

            facts = await FactExtractor().extract_async(user_input, final_response)
            if not facts:
                return
            profile = get_user_profile()
            for fact in facts:
                if fact and not looks_secret(fact):
                    profile.remember(fact)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.debug("Background fact extraction error: %s", exc)

    async def _run_chat_only_path(
        self, state: NexusState, request_id: str, tracer
    ) -> None:
        """Fast path: stream response AI + sentence-streaming TTS with persistent memory."""
        await emit_ui_state(UIState.THINKING, "Generating response...", request_id)
        tracer.mark("llm_request_sent")

        user_msg = str(state.get("user_input", "")).strip()
        if not user_msg:
            raise ValueError("Handoff[orchestrator->llm_router] refused empty user message")

        memory_block = self._build_persistent_memory_block(user_msg, max_tokens=250)
        system_prompt = (
            build_voice_persona_prompt("chat")
            + "\nNever claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab."
            + "\nIf asked what AI model you are using, directly state the active model name and backend from the runtime info below."
            + "\nNever mention tools, function names, JSON, internal steps, or technical details."
            + self._build_runtime_identity_note()
            + memory_block
        )

        messages = [
            {"role": "system", "content": system_prompt},
        ]
        for msg in (state.get("conversation_history") or [])[-8:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
        messages.append({"role": "user", "content": user_msg})
        logger.debug("Handoff[chat_only->llm_router] req=%s msgs=%d", request_id, len(messages))

        first_token = True
        full_content = ""
        sentence_buf = ""
        engine = getattr(self, "_tts_engine", None) or get_tts_engine()
        self._tts_engine = engine
        tts_stream_gen = 0
        if getattr(self._settings, "ENABLE_TTS", True) and callable(getattr(engine, "begin_sentence_stream", None)):
            candidate_gen = engine.begin_sentence_stream()
            if isinstance(candidate_gen, int) and not isinstance(candidate_gen, bool) and candidate_gen > 0:
                tts_stream_gen = candidate_gen
        enqueued_any_tts = False
        stream_ended = False
        stream_failed = False

        try:
            try:
                async for token in self._llm_router.stream(
                    messages,
                    role="voice",
                    temperature=get_conversational_temperature(),
                    max_tokens=500,
                ):
                    is_first_emit = first_token
                    if first_token:
                        tracer.mark("first_token")
                        first_token = False
                    full_content += token
                    if token and not contains_tool_leak(token):
                        await emit_ui_text_delta(request_id, token, is_first=is_first_emit)
                        sentence_buf += token
                        if tts_stream_gen:
                            ready, sentence_buf = extract_ready_sentences(sentence_buf, min_chunk_chars=8, flush_all=False)
                            for sent in ready:
                                clean_sent = sanitize_assistant_output(
                                    self._scrub_model_identity_leaks(sent, user_msg)
                                )
                                if clean_sent and engine.enqueue_sentence(clean_sent, gen_id=tts_stream_gen):
                                    if not enqueued_any_tts:
                                        await emit_ui_state(UIState.SPEAKING, "Speaking...", request_id)
                                    enqueued_any_tts = True
            except Exception:
                stream_failed = True
                raise

            clean_final = sanitize_assistant_output(
                self._scrub_model_identity_leaks(full_content, user_msg)
            )
            tracer.mark("ui_rendered")
            await emit_ui_text_final(request_id, clean_final, intent="chat")

            if tts_stream_gen:
                if sentence_buf.strip():
                    tail_clean = sanitize_assistant_output(
                        self._scrub_model_identity_leaks(sentence_buf, user_msg)
                    )
                    if tail_clean and engine.enqueue_sentence(tail_clean, gen_id=tts_stream_gen):
                        enqueued_any_tts = True
                elif not enqueued_any_tts and clean_final:
                    if engine.enqueue_sentence(clean_final, gen_id=tts_stream_gen):
                        enqueued_any_tts = True
                engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                stream_ended = True
            elif clean_final:
                await self._speak_response(clean_final)
        finally:
            if tts_stream_gen and not stream_ended:
                if stream_failed and callable(getattr(engine, "_stop_current", None)):
                    engine._stop_current()
                elif callable(getattr(engine, "end_sentence_stream", None)):
                    engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                stream_ended = True

        if not (
            enqueued_any_tts
            or (engine and callable(getattr(engine, "is_speaking", None)) and engine.is_speaking())
        ):
            await emit_ui_state(UIState.IDLE, "Ready", request_id)

        # Update state
        state["final_response"] = clean_final
        state["intent"] = "chat"
        state["llm_calls"] = 1

    async def _run_deterministic_path(
        self,
        state: NexusState,
        request_id: str,
        tracer,
        tool_name: str,
        tool_args: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Execute a known command (or multi-clause deterministic chain) without LLM."""
        # Multi-clause chain: execute sequentially with 0 LLM calls.
        if tool_name == "__reflex_chain__":
            steps = list((tool_args or {}).get("steps") or [])
            await emit_ui_state(UIState.THINKING, f"Running {len(steps)} quick actions...", request_id)
            results = []
            opened_app = False
            for i, step in enumerate(steps):
                s_tool = str(step.get("tool_name") or "")
                s_args = dict(step.get("tool_args") or {})
                # Smart settle delay: after opening an app, give the window a moment
                # before sending hotkeys/typing to it.
                if opened_app and s_tool in {"desktop_automation", "window_manager"}:
                    await asyncio.sleep(0.35)
                tracer.mark("tool_call", tool=s_tool)
                if s_tool == "__local_clock__":
                    mode = str((s_args or {}).get("mode") or "time").lower()
                    txt = self._local_clock_response({"mode": mode})
                    class _R: success=True; result=txt; error=None; verified=True
                    res = _R()
                else:
                    res = await self._execute_tool_verified(request_id, s_tool, s_args)
                ok = bool(getattr(res, "success", False))
                results.append({"tool": s_tool, "ok": ok, "error": getattr(res, "error", None)})
                if s_tool == "open_application" and ok:
                    opened_app = True
                    # small extra settle for freshly launched app window focus
                    await asyncio.sleep(0.15)
                if not ok:
                    # stop chain on failure; report clearly
                    break

            all_ok = all(r["ok"] for r in results) and len(results) == len(steps)
            # Build one concise combined reply (spoken after execution)
            if all_ok:
                names = []
                for s in steps:
                    t = s.get("tool_name")
                    a = s.get("tool_args") or {}
                    if t == "open_application":
                        n = a.get("name") or a.get("app_name") or "app"
                        if isinstance(n, str) and n.startswith("__url__"):
                            try:
                                from urllib.parse import urlparse
                                n = urlparse(n.replace("__url__", "", 1)).netloc or "site"
                            except Exception:
                                n = "site"
                        names.append(f"opened {n}")
                    elif t == "desktop_automation" and a.get("action") == "hotkey":
                        k = str(a.get("text", "")).lower()
                        names.append({"ctrl+n": "new note", "ctrl+t": "new tab", "ctrl+w": "closed tab", "alt+f4": "closed window", "alt+tab": "switched window"}.get(k, f"pressed {k}"))
                    elif t == "desktop_automation" and a.get("action") in ("type", "paste"):
                        txt = str(a.get("text", ""))
                        names.append(f"typed '{txt[:40]}{'...' if len(txt) > 40 else ''}'")
                    elif t == "window_manager":
                        names.append(str(a.get('action', 'window action')).replace('_', ' '))
                    elif t == "__local_clock__":
                        pass
                    else:
                        names.append(s.get("intent") or t)
                if names:
                    seen = set(); compact = []
                    for n in names:
                        if n not in seen:
                            compact.append(n); seen.add(n)
                    response = "Done - " + ", then ".join(compact[:4]) + "."
                else:
                    response = "Done."
            else:
                failed = next((r for r in results if not r["ok"]), None)
                if failed:
                    response = f"I handled part of that, but {failed['tool']} failed{': ' + str(failed.get('error')) if failed.get('error') else ''}."
                else:
                    response = "I couldn't finish that chain."

            response = sanitize_assistant_output(response) or "Done."
            await emit_ui_text_final(request_id, response, intent="command")
            # Speak AFTER chain execution (non-blocking so audio never delays execution)
            asyncio.create_task(self._speak_response(response))
            await emit_ui_state(UIState.IDLE, "Ready", request_id)
            return {"final_response": response, "intent": "command", "llm_calls": 0}

        await emit_ui_state(UIState.THINKING, f"Running {tool_name}...", request_id)

        tracer.mark("tool_call", tool=tool_name)
        if tool_name == "__local_clock__":
            # Handle locally (no registry tool)
            mode = str((tool_args or {}).get("mode") or "time").lower()
            txt = self._local_clock_response({"mode": mode})
            class _R: success=True; result=txt; error=None; verified=True
            result = _R()
        else:
            result = await self._execute_tool_verified(request_id, tool_name, tool_args)

        if result.success:
            if tool_name == "__local_clock__":
                response = self._local_clock_response(tool_args)
            else:
                try:
                    response = format_fast_reply(tool_name, tool_args, result.result)
                except Exception:
                    tmpl = TOOL_SUCCESS_TEMPLATES.get(tool_name, "Done.")
                    try:
                        response = tmpl.format(
                            **tool_args, result=result.result or ""
                        )
                    except (KeyError, IndexError):
                        response = f"Done. {result.result or ''}".strip()
        else:
            tmpl = TOOL_FAILURE_TEMPLATES.get(tool_name, "Error: {error}")
            try:
                response = tmpl.format(
                    **tool_args, error=result.error or "Unknown error"
                )
            except (KeyError, IndexError):
                response = f"Error: {result.error}"

        response = sanitize_assistant_output(response) or "Done."
        await emit_ui_text_final(request_id, response, intent="command")
        await self._speak_response(response)
        await emit_ui_state(UIState.IDLE, "Ready", request_id)

        return {
            "final_response": response,
            "intent": "command",
            "llm_calls": 0,
        }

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

            ok_out, err_msg = is_tool_output_success(output)
            parsed: Any = None
            if isinstance(output, dict):
                parsed = output
            else:
                try:
                    parsed = json.loads(output)
                except (json.JSONDecodeError, TypeError):
                    parsed = None

            if isinstance(parsed, dict):
                success = bool(ok_out)
                result_data = parsed.get("result", parsed.get("error", output))
                verified = bool(parsed.get("verified", False))
                verification_detail = parsed.get("verification_detail", "")
                error_out = parsed.get("error") or err_msg if not success else None
            else:
                success = bool(ok_out)
                result_data = output
                verified = False
                verification_detail = ""
                error_out = err_msg if not success else None

            duration_ms = (time.perf_counter() - start) * 1000
            await emit_tool_result(request_id, tool_name, success, str(output)[:500], duration_ms)

            return ToolResult(
                request_id=request_id,
                tool_name=tool_name,
                success=success,
                result=result_data,
                error=error_out,
                duration_ms=duration_ms,
                verified=verified,
                verification_detail=verification_detail,
            )

        except Exception as e:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error("_execute_tool_verified failed for '%s': %s", tool_name, e, exc_info=True)
            await emit_tool_result(request_id, tool_name, False, str(e)[:500], duration_ms)
            return ToolResult(
                request_id=request_id,
                tool_name=tool_name,
                success=False,
                error=f"{type(e).__name__}: {e}",
                duration_ms=duration_ms,
            )

    async def _speak_response(self, text: str) -> None:
        """Speak every assistant reply out loud (non-blocking)."""
        if not text or not text.strip():
            return
        engine = getattr(self, "_tts_engine", None) or get_tts_engine()
        self._tts_engine = engine
        try:
            spoken = await engine.say(text.strip())
        except Exception as e:
            logger.warning("TTS failed: %s", e)
            return
        if spoken is False:
            logger.warning(
                "TTS did not speak the reply (TTS disabled or no audio backend)"
            )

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
                is_online = await asyncio.to_thread(self._llm_router._is_online_fast)
                if is_online is False:
                    return await self._run_local_react_path(state, request_id, tracer, user_input)
            except Exception as net_exc:
                logger.warning("Online connectivity check failed (%s); continuing with ReAct fallback protection", net_exc)

        await emit_ui_state(UIState.THINKING, "Processing...", request_id)
        tracer.mark("llm_request_sent")

        tts_stream_gen = 0
        stream_ended = False
        try:
            full_content = ""
            last_emitted = ""
            sentence_buf = ""
            first_token = True
            llm_calls = 0

            engine = getattr(self, "_tts_engine", None) or get_tts_engine()
            self._tts_engine = engine
            if getattr(self._settings, "ENABLE_TTS", True) and callable(getattr(engine, "begin_sentence_stream", None)):
                candidate_gen = engine.begin_sentence_stream()
                if isinstance(candidate_gen, int) and not isinstance(candidate_gen, bool) and candidate_gen > 0:
                    tts_stream_gen = candidate_gen
            enqueued_any_tts = False

            mem_block = self._build_persistent_memory_block(user_input, max_tokens=250).strip()
            turn_text = f"{mem_block}\n\nUser request: {user_input}" if mem_block else user_input
            planner_input = [("user", turn_text)]

            use_messages_mode = hasattr(self._agent_executor, "get_graph")
            chosen_mode = "messages" if use_messages_mode else "values"

            async for chunk in self._agent_executor.astream(
                {"messages": planner_input},
                config={
                    "configurable": {"thread_id": state["session_id"]},
                    "recursion_limit": 80,
                },
                stream_mode=chosen_mode,
            ):
                delta = ""
                if isinstance(chunk, tuple) and len(chunk) == 2:
                    msg_chunk, _meta = chunk
                    msg_type = getattr(msg_chunk, "type", "")
                    if msg_type in ("human", "tool", "system", "ToolMessage"):
                        continue
                    if getattr(msg_chunk, "tool_calls", None) or getattr(msg_chunk, "tool_call_chunks", None):
                        if getattr(msg_chunk, "tool_calls", None):
                            llm_calls += 1
                        continue
                    token_txt = str(getattr(msg_chunk, "content", "") or "")
                    if token_txt and not contains_tool_leak(token_txt) and not full_content and token_txt.lstrip().startswith("{"):
                        continue
                    if token_txt and not contains_tool_leak(token_txt):
                        delta = token_txt
                        full_content += token_txt
                        if first_token:
                            tracer.mark("first_token")
                elif isinstance(chunk, dict):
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
                            content = str(last_msg.content)
                            if content and not contains_tool_leak(content) and not content.lstrip().startswith("{"):
                                if msg_type == "ai":
                                    delta = content[len(last_emitted):] if content.startswith(last_emitted) else content
                                    last_emitted = content
                                    full_content = content
                                    llm_calls += 1
                                else:
                                    # Compatibility for SimpleNamespace chunks in unit tests
                                    delta = content
                                    full_content += content

                if delta:
                    is_first_emit = first_token
                    if first_token:
                        tracer.mark("first_token")
                        first_token = False
                    await emit_ui_text_delta(
                        request_id, delta, is_first=is_first_emit
                    )
                    sentence_buf += delta
                    if tts_stream_gen:
                        ready, sentence_buf = extract_ready_sentences(sentence_buf, min_chunk_chars=8, flush_all=False)
                        for sent in ready:
                            clean_sent = sanitize_assistant_output(
                                self._scrub_model_identity_leaks(sent, user_input)
                            )
                            if clean_sent and engine.enqueue_sentence(clean_sent, gen_id=tts_stream_gen):
                                if not enqueued_any_tts:
                                    await emit_ui_state(UIState.SPEAKING, "Speaking...", request_id)
                                enqueued_any_tts = True

            if not full_content:
                full_content = "Task completed."
            full_content = sanitize_assistant_output(
                self._scrub_model_identity_leaks(full_content, user_input)
            ) or "Task completed."

            await emit_ui_text_final(request_id, full_content, intent="general")
            if tts_stream_gen:
                try:
                    if sentence_buf.strip():
                        tail_clean = sanitize_assistant_output(
                            self._scrub_model_identity_leaks(sentence_buf, user_input)
                        )
                        if tail_clean and engine.enqueue_sentence(tail_clean, gen_id=tts_stream_gen):
                            enqueued_any_tts = True
                    elif not enqueued_any_tts and full_content:
                        if engine.enqueue_sentence(full_content, gen_id=tts_stream_gen):
                            enqueued_any_tts = True
                finally:
                    engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                    stream_ended = True
            else:
                await self._speak_response(full_content)

            if not (
                enqueued_any_tts
                or (engine and callable(getattr(engine, "is_speaking", None)) and engine.is_speaking())
            ):
                await emit_ui_state(UIState.IDLE, "Ready", request_id)

            return {
                "final_response": full_content,
                "intent": "general",
                "llm_calls": max(1, llm_calls),
            }
        except Exception as e:
            if tts_stream_gen and not stream_ended:
                if callable(getattr(engine, "_stop_current", None)):
                    engine._stop_current()
                elif callable(getattr(engine, "end_sentence_stream", None)):
                    engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
                stream_ended = True
            logger.warning(
                "LangGraph planner failed (%s) — falling back to local ReAct loop",
                e,
            )
            return await self._run_local_react_path(state, request_id, tracer, user_input)
        finally:
            if tts_stream_gen and not stream_ended:
                engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)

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
        except Exception as spec_exc:
            logger.debug("Using default top_k=6 (runtime_spec unavailable: %s)", spec_exc)
            top_k = 6
        tools_prompt = registry.format_for_prompt(query=user_input, top_k=top_k)

        memory_block = self._build_persistent_memory_block(user_input, max_tokens=250)
        sys_prompt = (
            f"{build_voice_persona_prompt('planner')}\n"
            f"{self._build_runtime_identity_note().strip()}"
            f"{memory_block}\n\n"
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
            '{"final": "<warm, concise spoken answer — plain text, no markdown, no bullets unless asked>"}\n'
            "Or respond in plain spoken text if no tools are needed."
        )

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_prompt},
        ]
        if not str(user_input or "").strip():
            raise ValueError("Handoff[local_react->llm_router] refused empty user_input")
        for msg in (state.get("conversation_history") or [])[-8:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
        messages.append({"role": "user", "content": user_input})

        llm_calls = 0
        final_answer = ""
        nudged = False
        used_tools: List[str] = []
        synthesis_count = 0
        MAX_SYNTHESIS_DEPTH = 3

        for _ in range(max_steps):
            windowed = guard.compress_context(
                summarizer.precompress_tool_outputs(messages), max_messages=60
            )
            logger.debug("Handoff[local_react->llm_router] req=%s step_calls=%d msgs=%d", request_id, llm_calls, len(windowed))
            resp = await self._llm_router.generate(
                messages=windowed,
                role="planner",
                temperature=get_planning_temperature(),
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
                final_answer = sanitize_assistant_output(self._scrub_model_identity_leaks(raw, user_input))
                break
            if tool_name == "capability_synthesizer":
                synthesis_count += 1
                if synthesis_count > MAX_SYNTHESIS_DEPTH:
                    messages.append({"role": "assistant", "content": raw})
                    messages.append({
                        "role": "user",
                        "content": (
                            f"[LAW 1.1 Circuit Breaker] capability_synthesizer reached max depth/retries ({MAX_SYNTHESIS_DEPTH}). "
                            "Stop synthesizing and provide your best final answer now."
                        ),
                    })
                    continue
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
            except Exception as trace_exc:
                logger.debug("tracer.mark(tool_call) skipped: %s", trace_exc)
            t0 = time.perf_counter()
            ok = False
            tool_out = ""
            try:
                if self._tool_executor:
                    tool_out = await self._tool_executor(tool_name, tool_args, False)
                else:
                    tool_out = await registry.execute(tool_name, tool_args, False)
                ok, _ = is_tool_output_success(tool_out)
            except Exception as exc:
                logger.error("Local ReAct tool '%s' raised: %s", tool_name, exc, exc_info=True)
                tool_out = json.dumps({"success": False, "error": str(exc)})
            finally:
                dur_ms = (time.perf_counter() - t0) * 1000
                await emit_tool_result(request_id, tool_name, ok, str(tool_out)[:500], dur_ms)

            obs = json.dumps(tool_out) if isinstance(tool_out, dict) else str(tool_out)
            if not ok and tool_name != "capability_synthesizer":
                try:
                    parsed_out = json.loads(obs)
                except (json.JSONDecodeError, TypeError):
                    parsed_out = None
                err_str = str(parsed_out.get("error") or obs) if isinstance(parsed_out, dict) else obs
                if any(k in err_str for k in ("not found in registry", "ModuleNotFoundError", "ImportError", "No module named")):
                    obs += "\n[Self-healing available: use capability_synthesizer or python_interpreter to adapt and resolve this gap.]"
            if verdict.warned:
                obs = f"[LoopGuard warning: {verdict.reason}]\n{obs}"

            messages.append({"role": "assistant", "content": raw})
            messages.append({"role": "user", "content": f"[Tool Result: {tool_name}]\n{obs}"})

        if not final_answer:
            final_answer = "Task completed."
        else:
            final_answer = sanitize_assistant_output(
                self._scrub_model_identity_leaks(final_answer, user_input)
            ) or "Task completed."

        # Record lightweight strategy lesson into AdaptivePlaybook when multi-step tool run completes
        if len(used_tools) >= 2:
            try:
                from nexus_brain.skill_discovery import AdaptivePlaybook

                AdaptivePlaybook().record_lesson(
                    f"Task '{user_input[:60]}' succeeded using {' -> '.join(used_tools[:4])}",
                    helpful=("couldn't reach" not in final_answer.lower()),
                    tag=used_tools[0],
                )
            except Exception as play_exc:
                logger.warning("AdaptivePlaybook lesson recording failed: %s", play_exc, exc_info=True)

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
            except (json.JSONDecodeError, TypeError, ValueError) as json_exc:
                logger.debug("XML param JSON coercion skipped (%s); keeping string", json_exc)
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
