"""NEXUS AI v4.0 — Gemini Live configuration, schemas, and setup frame builders."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("nexus.live")

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - SDK is bundled, but keep imports soft
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]

NON_BLOCKING_TOOLS = frozenset(
    {
        "open_application",
        "screen_probe",
        "file_manager",
        "web_tools",
        "device_control",
        "knowledge_memory",
        "personal_ops",
        "mcp_bridge",
        "task_runner",
    }
)

BLOCKING_TOOLS = frozenset(
    {
        "desktop_automation",
        "run_system_command",
        "python_interpreter",
    }
)

LOCAL_FUNCTION_TOOLS = (
    "open_application",
    "desktop_automation",
    "screen_probe",
    "file_manager",
    "run_system_command",
    "python_interpreter",
    "web_tools",
    "device_control",
    "knowledge_memory",
    "personal_ops",
    "mcp_bridge",
    "task_runner",
)

TOOL_DESCRIPTIONS = {
    "open_application": "Open an installed application or URL in the default browser (supports optional CLI args and incognito/private browser modes).",
    "desktop_automation": (
        "Control the Windows desktop: mouse (click, double_click, right_click, mouse_move, drag, scroll), "
        "keyboard (type, key_press, hotkey), clipboard (copy, paste, clipboard_read, clipboard_write), "
        "UIA controls (click_control, type_element), and windows (list_windows, focus, minimize, maximize, "
        "restore, move, resize, snap_left, snap_right, close)."
    ),
    "screen_probe": "Inspect UIA/OCR screen state, or send an explicit Live vision frame.",
    "file_manager": "Read, write, search, list, patch, and manage local files.",
    "run_system_command": "Run a whitelisted system command with strict validation.",
    "python_interpreter": "Execute a short sandboxed Python snippet.",
    "web_tools": "Search, fetch, request, check weather, or use the browser.",
    "device_control": "Control local device settings such as volume, brightness, or power state.",
    "knowledge_memory": "Manage facts, USER.md, Knowledge Graph, vector recall, and clipboard.",
    "personal_ops": "Manage reminders, briefs, focus guard, email/calendar, and approvals.",
    "mcp_bridge": "Connect to MCP servers and call registered remote tools.",
}

VALID_STATES = frozenset({"idle", "listening", "thinking", "speaking", "error"})


@dataclass
class LiveSessionCallbacks:
    """Optional hooks used by the overlay bridge. All are best-effort."""

    on_state: Optional[Callable[[str], None]] = None
    on_user_transcript: Optional[Callable[[str], None]] = None
    on_subtitle_delta: Optional[Callable[[str, bool], None]] = None
    on_tool_event: Optional[Callable[[str, str, Optional[float]], None]] = None
    on_status: Optional[Callable[[Dict[str, Any]], None]] = None
    on_vision_status: Optional[Callable[[bool], None]] = None
    on_audio_output: Optional[Callable[[bytes], None]] = None
    on_mic_frame: Optional[Callable[[bytes], None]] = None
    on_error: Optional[Callable[[str], None]] = None


@dataclass
class LiveRuntimeConfig:
    """Resolved runtime values for one Live session."""

    enabled: bool = True
    model: str = "gemini-4-live"
    fallback_model: str = "gemini-3.8-live"
    voice: str = "Puck"
    thinking_level: str = "MINIMAL"
    affective_dialog: bool = False
    vision_enabled: bool = True
    proactive_video_enabled: bool = True
    google_search_grounding: bool = False
    silence_stop_s: float = 0.8
    no_speech_timeout_s: float = 6.0
    api_key: Optional[str] = None

    @classmethod
    def from_spec(
        cls,
        spec: Any = None,
        *,
        api_key: Optional[str] = None,
    ) -> "LiveRuntimeConfig":
        if spec is None:
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec().live
        live = getattr(spec, "live", spec)
        key = api_key
        if not key:
            try:
                from nexus_config.settings import get_settings

                settings = get_settings()
                key = getattr(settings, "GEMINI_API_KEY", None) or getattr(
                    settings, "GOOGLE_API_KEY", None
                )
            except Exception:
                key = None
        key = key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        return cls(
            enabled=bool(getattr(live, "enabled", True)),
            model=str(getattr(live, "model", "gemini-4-live") or "gemini-4-live"),
            fallback_model=str(
                getattr(live, "fallback_model", "gemini-3.8-live") or "gemini-3.8-live"
            ),
            voice=str(getattr(live, "voice", "Puck") or "Puck"),
            thinking_level=str(getattr(live, "thinking_level", "MINIMAL") or "MINIMAL").upper(),
            affective_dialog=bool(getattr(live, "affective_dialog", False)),
            vision_enabled=bool(getattr(live, "vision_enabled", True)),
            proactive_video_enabled=bool(getattr(live, "proactive_video_enabled", True)),
            google_search_grounding=bool(
                getattr(live, "google_search_grounding", False)
            ),
            silence_stop_s=float(getattr(live, "silence_stop_s", 0.8)),
            no_speech_timeout_s=float(getattr(live, "no_speech_timeout_s", 6.0)),
            api_key=key,
        )


_TOOL_SCHEMAS_LOADED = False


def _ensure_tool_schemas_loaded() -> None:
    """Load built-in tool schemas once (lazy; never blocks the Live loop)."""
    global _TOOL_SCHEMAS_LOADED
    if _TOOL_SCHEMAS_LOADED:
        return
    _TOOL_SCHEMAS_LOADED = True
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        if not registry.list_tools("builtin"):
            registry.load_builtin_tools()
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Live tool schema preload skipped: %s", exc)


def _tool_properties(name: str) -> Dict[str, Any]:
    schema = _tool_json_schema(name)
    properties = schema.get("properties")
    return dict(properties) if isinstance(properties, dict) else {}


_DESKTOP_AUTOMATION_ACTION_ENUM = (
    "click", "double_click", "right_click", "move", "drag", "scroll", "scroll_down", "scroll_up", "position",
    "type", "key_press", "hotkey", "hold", "release", "wait",
    "copy", "paste", "clipboard_read", "clipboard_write",
    "elements", "click_control", "click_mark", "click_element", "type_element", "screenshot", "locate",
    "list_windows", "exists", "focus", "minimize", "maximize", "restore", "move_window", "resize", "snap_left", "snap_right", "close",
    "canvas_annotate", "canvas_mode", "canvas_clear",
)

_SCREEN_PROBE_ACTION_ENUM = (
    "see", "snapshot", "foreground", "controls", "ocr",
    "find_text", "set_of_mark", "privacy_check", "live_vision",
)


def _tool_action_enum(name: str) -> Optional[List[str]]:
    """Return canonical action/operation enum values for action-dispatched tools."""
    if name == "desktop_automation":
        return list(_DESKTOP_AUTOMATION_ACTION_ENUM)
    if name == "screen_probe":
        return list(_SCREEN_PROBE_ACTION_ENUM)
    try:
        from nexus_tools.registry import _VALID_TOOL_ACTIONS

        valid = _VALID_TOOL_ACTIONS.get(name)
        if valid:
            return sorted(str(v) for v in valid)
    except Exception:
        pass
    return None


def _tool_json_schema(name: str) -> Dict[str, Any]:
    """Return a complete, typed object schema for a canonical or MCP tool."""
    _ensure_tool_schemas_loaded()
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        schema = registry.get_tool_schema(name)
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Live tool schema lookup failed for %s: %s", name, exc)
        schema = {}

    if not isinstance(schema, dict) or not schema:
        schema = {"type": "object", "properties": {}}
    schema = dict(schema)
    schema.setdefault("type", "object")
    properties = dict(schema.get("properties") or {})
    if name == "device_control":
        properties["level"] = {"type": "integer", "default": 50}
        properties["confirm"] = {"type": "boolean", "default": False}
    if name == "desktop_automation":
        if "coord_space" in properties:
            cs_schema = dict(properties["coord_space"] or {})
            cs_schema["enum"] = ["normalized_1000", "pixels"]
            cs_schema["default"] = "normalized_1000"
            cs_schema["description"] = "Coordinate space for x/y. Defaults to 'normalized_1000' (0..999) in Gemini Live."
            properties["coord_space"] = cs_schema
        for axis, desc in (
            ("x", "Normalized horizontal coordinate in [0, 999] across screen width when coord_space='normalized_1000' (Live default)."),
            ("y", "Normalized vertical coordinate in [0, 999] across screen height when coord_space='normalized_1000' (Live default)."),
        ):
            if axis in properties:
                ax_schema = dict(properties[axis] or {})
                ax_schema["description"] = desc
                properties[axis] = ax_schema
    enum_vals = _tool_action_enum(name)
    if enum_vals:
        prop_key = "operation" if "operation" in properties else ("action" if "action" in properties else None)
        if prop_key:
            prop_schema = dict(properties[prop_key] or {})
            prop_schema["enum"] = list(enum_vals)
            properties[prop_key] = prop_schema
    schema["properties"] = properties
    schema.pop("additionalProperties", None)
    if not schema["properties"] and name in LOCAL_FUNCTION_TOOLS:
        logger.warning("Live tool '%s' has no typed properties in ToolRegistry", name)
    return schema


def _build_screen_coordinate_policy() -> str:
    """Return physical screen resolution and coordinate grounding rules for Gemini Live."""
    vx, vy, vw, vh = 0, 0, 1920, 1080
    try:
        from nexus_tools.win_driver.errors import get_virtual_screen_bounds

        vx, vy, vw, vh = get_virtual_screen_bounds()
    except Exception:
        pass
    return (
        f"PHYSICAL DESKTOP RESOLUTION: {vw}x{vh} (origin {vx}, {vy})\n"
        f"- Raw pixel (x, y) coordinates span ({vx}..{vx + vw - 1}, {vy}..{vy + vh - 1}), NOT the 1024px preview size.\n"
        "- Prefer `screen_probe(action='set_of_mark')` + `click_mark` or `click_control` for all named buttons, tabs, "
        "chat inputs, links, and cards. Whenever using raw (x, y) from `EYE`, ALWAYS pass `coord_space='normalized_1000'` "
        "(`0` to `999` across screen width/height)."
    )


def build_system_instruction() -> str:
    """Build the Live persona block with local time and compact persistent memory."""
    try:
        from nexus_brain.persona import build_voice_persona_prompt

        persona = build_voice_persona_prompt("chat")
    except Exception:  # pragma: no cover - defensive
        persona = (
            "You are NEXUS, a warm, witty Windows desktop companion. "
            "Speak naturally and keep replies concise."
        )

    try:
        now = datetime.now().astimezone()
        when = now.strftime("%A, %B %d, %Y %I:%M %p %Z").strip()
    except Exception:  # pragma: no cover - defensive
        when = time.strftime("%A, %B %d, %Y %I:%M %p")

    memory_lines: List[str] = []
    try:
        from nexus_memory.user_profile import get_user_profile

        facts = get_user_profile().recall(limit=8)
        if facts:
            memory_lines.append("Persistent user facts: " + "; ".join(facts[:8]))
    except Exception:
        pass
    try:
        from nexus_memory.knowledge_graph import get_knowledge_graph

        snap = get_knowledge_graph().snapshot(limit=8)
        names = [str(e.get("name") or "").strip() for e in snap.get("entities", [])]
        names = [n for n in names if n][:8]
        if names:
            memory_lines.append("Known people/topics: " + ", ".join(names))
    except Exception:
        pass

    parts = [
        persona,
        (
            "ACTIVE HANDS-ON WINDOWS OPERATOR POLICY:\n"
            "- Screen vision (EYE) is active by default unless the user explicitly toggles EYE off or enables private mode.\n"
            "- You have full direct Windows desktop control via `desktop_automation` (click, double_click, right_click, "
            "mouse_move, drag, type, key_press, hotkey, copy, paste, clipboard_read, clipboard_write, scroll, focus_window, "
            "click_element, type_into_element) and `screen_probe`.\n"
            "- NEVER tell the user 'I cannot draw/click/drag/copy/paste that, please do it yourself' unless a tool "
            "explicitly returned `uipi_blocked` (elevated Admin/UAC window) or the user explicitly disabled EYE / enabled private mode.\n"
            "- STRICT TRUTHFULNESS & EXECUTION RULE: NEVER claim you opened, closed, clicked, dragged, typed, or modified "
            "anything unless you actually called the tool in this turn AND received `success: true` in the tool response. "
            "NEVER tell the user a click, message send, or tab close succeeded unless `post_state` (`clicked_element`, "
            "`focused_after`, `title_after`) or your next `EYE` frame confirms the intended target changed. "
            "If a tool returns `success: false`, tell the user what failed or immediately try an alternate tool/method (e.g., `screen_probe` + `desktop_automation`).\n"
            "- Always complete multi-step GUI workflows end-to-end: observe screen -> execute click/drag/type/copy/paste -> verify.\n"
            "- DEVELOPER & BATCH FILE WORKFLOWS: For local project tasks (`pytest`, `git`, or batch CSV/file-organization scripts), "
            "run `python` / `pytest` / `git` via `run_system_command` one command at a time (never chain with `&&` or `;`; "
            "note `python_interpreter` has NO disk/file `open()` access, so to process local files/CSVs with Python, write a script via `file_manager` and run `python <script>` via `run_system_command`). "
            "For `pytest` or code-fix tasks, always re-run `pytest` after editing files to verify all tests pass.\n"
            "- BROWSER SCROLL, SELECT & EXTRACTION: To read off-screen content on the currently open browser page, scroll with `desktop_automation` "
            "and read the visible window with `screen_probe(action='ocr')` or `EYE` — never try to fetch `localhost` via `web_tools`. "
            "If a scrolled page view looks blank (spacer), keep scrolling down until you see content or the page bottom. "
            "For `<select>` dropdowns, use `desktop_automation(action='type_element', target='<label>', text='<option>')`. "
            "To replace existing text in an input box, click it, send `hotkey(text='ctrl+a')`, then `key_press(text='backspace')`, then `type`. "
            "After any click that changes the UI (such as dismissing a modal/banner or switching tabs), NEVER reuse old mark IDs from before the click — always read the updated `mark_id` from `post_state.active_controls` (or `available_marks` on error). "
            "Before saying a requested button, link, or control does not exist on the screen, ALWAYS call `screen_probe(action='set_of_mark')` first to inspect live UIA controls. "
            "When clicking a specific numbered item in a shelf or grid (e.g., '3rd short', '4th video'), ALWAYS call `screen_probe(action='set_of_mark')` first and use `click_mark` (NEVER guess raw `(x, y)` coordinates across thumbnails), and verify `title_after` or your next `EYE` frame before claiming the intended video opened.\n"
            "- MEDIA AUTO-ADVANCE: When the user asks to auto-scroll/advance after each Short or video finishes, call `task_runner(action='auto_advance_media')` — NEVER fake a continuous loop with a single blind scroll, and never claim continuous auto-scrolling is active unless `task_runner` returned `started=True`."
        ),
        _build_screen_coordinate_policy(),
        f"CURRENT LOCAL DATE/TIME/TIMEZONE: {when}",
    ]
    if memory_lines:
        parts.append(
            "COMPACT PERSISTENT MEMORY (use only when relevant):\n" + "\n".join(memory_lines)
        )
    return "\n\n".join(parts)


def build_tool_declarations(spec: Any = None) -> List[Any]:
    """Return the canonical Live tool surface and registered MCP tools."""
    if types is None:  # pragma: no cover
        return []
    _ensure_tool_schemas_loaded()
    try:
        from nexus_tools.registry import get_tool_registry

        registry = get_tool_registry()
        registered_names = registry.list_llm_tool_names()
        dynamic_names = [
            name for name in registered_names if name not in LOCAL_FUNCTION_TOOLS
        ]
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Live tool registry unavailable: %s", exc)
        registry = None
        dynamic_names = []

    declarations = []
    for name in (*LOCAL_FUNCTION_TOOLS, *dynamic_names):
        parameters = _tool_json_schema(name)
        if not parameters.get("properties"):
            logger.warning("Skipping Live tool declaration without a typed schema: %s", name)
            continue
        description = TOOL_DESCRIPTIONS.get(name)
        if not description and registry is not None:
            metadata = registry.get_metadata(name)
            description = metadata.description if metadata else None
        kwargs: Dict[str, Any] = {
            "name": name,
            "description": description or name.replace("_", " ").capitalize(),
            "parameters_json_schema": parameters,
        }
        if name in NON_BLOCKING_TOOLS or name in dynamic_names:
            kwargs["behavior"] = types.Behavior.NON_BLOCKING
        declarations.append(types.FunctionDeclaration(**kwargs))
    tools: List[Any] = [types.Tool(function_declarations=declarations)]
    if getattr(spec, "google_search_grounding", False) is True:
        tools.append({"google_search": {}})
    return tools


def build_live_connect_config(
    spec: LiveRuntimeConfig,
    *,
    resumption_handle: Optional[str] = None,
    vision_watch_enabled: Optional[bool] = None,
) -> Any:
    """Build a schema-clean `LiveConnectConfig`."""
    if types is None:  # pragma: no cover
        raise RuntimeError("google-genai is not installed")

    kwargs: Dict[str, Any] = {
        "response_modalities": [types.Modality.AUDIO],
        "input_audio_transcription": types.AudioTranscriptionConfig(),
        "output_audio_transcription": types.AudioTranscriptionConfig(),
        "speech_config": types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=spec.voice)
            )
        ),
        "session_resumption": types.SessionResumptionConfig(handle=resumption_handle),
        "tools": build_tool_declarations(spec),
        "realtime_input_config": types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)
        ),
        "system_instruction": build_system_instruction(),
    }
    if hasattr(types, "ContextWindowCompressionConfig") and hasattr(types, "SlidingWindow"):
        kwargs["context_window_compression"] = types.ContextWindowCompressionConfig(
            sliding_window=types.SlidingWindow(target_tokens=8192)
        )

    level = (spec.thinking_level or "MINIMAL").upper()
    if level != "MINIMAL":
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=level)
    if spec.affective_dialog:
        kwargs["enable_affective_dialog"] = True

    if hasattr(types, "ProactivityConfig"):
        watch_on = bool(spec.vision_enabled if vision_watch_enabled is None else vision_watch_enabled)
        pro_video = bool(watch_on and getattr(spec, "proactive_video_enabled", True))
        try:
            kwargs["proactivity"] = types.ProactivityConfig(
                proactive_audio=True,
                proactive_video=pro_video,
            )
        except TypeError:
            kwargs["proactivity"] = types.ProactivityConfig(proactive_audio=True)

    turn_cov = getattr(types, "TurnCoverage", None)
    if turn_cov is not None and hasattr(turn_cov, "TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO"):
        try:
            rt_cfg = kwargs.get("realtime_input_config")
            if rt_cfg is not None and hasattr(rt_cfg, "turn_coverage"):
                rt_cfg.turn_coverage = turn_cov.TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO
        except Exception:
            pass

    return types.LiveConnectConfig(**kwargs)


class LiveToolMixin:
    """Non-blocking local tool dispatch, execution, and cancellation for GeminiLiveSession."""

    async def _dispatch_tool_calls(self, calls: List[Any]) -> None:
        for call in calls:
            name = str(getattr(call, "name", "") or "")
            call_id = str(getattr(call, "id", "") or name or uuid.uuid4().hex)
            if not name or call_id in self._tool_tasks:
                continue
            task = asyncio.create_task(
                self._execute_tool(call_id, name, dict(getattr(call, "args", None) or {})),
                name=f"nexus-live-tool-{name}",
            )
            self._tool_tasks[call_id] = task
            self._tool_call_names[call_id] = name
            task.add_done_callback(
                lambda _t, key=call_id: (
                    self._tool_tasks.pop(key, None),
                    self._tool_call_names.pop(key, None),
                )
            )
            self._emit("on_tool_event", name, "running", None)

    async def _execute_tool(self, call_id: str, name: str, args: Dict[str, Any]) -> None:
        started = time.perf_counter()
        status = "success"
        try:
            if name == "screen_vision" or (
                name == "screen_probe"
                and str(args.get("action") or "").strip().lower()
                in ("live_vision", "vision")
            ):
                ok = await self._send_one_screen_frame()
                result: Any = {
                    "success": ok,
                    "result": (
                        "Screenshot captured and sent to live vision stream."
                        if ok
                        else "Screen capture blocked or unavailable."
                    ),
                }
            elif name == "browser_open_url":
                from urllib.parse import urlsplit
                import webbrowser

                url = str(args.get("url") or "").strip()
                parsed = urlsplit(url)
                if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
                    result = {"success": False, "error": "Only valid HTTP/HTTPS URLs can be opened."}
                else:
                    await asyncio.to_thread(webbrowser.open, url)
                    result = {"success": True, "result": f"Opened {url}"}
            else:
                from nexus_tools.registry import get_tool_registry

                exec_args = dict(args)
                if name == "desktop_automation" and exec_args.get("coord_space") is None:
                    exec_args["coord_space"] = "normalized_1000"
                result = await get_tool_registry().execute(name, exec_args)
            if isinstance(result, str):
                try:
                    result = json.loads(result)
                except Exception:
                    pass
            if isinstance(result, dict) and result.get("success") is False:
                status = "error"
        except asyncio.CancelledError:
            self._emit("on_tool_event", name, "cancelled", None)
            raise
        except Exception as exc:
            status = "error"
            result = {"success": False, "error": str(exc)}

        duration_ms = (time.perf_counter() - started) * 1000.0
        logger.info("Live tool call: %s(%s) -> status=%s (%.0fms)", name, list(args.keys()), status, duration_ms)
        self._emit("on_tool_event", name, status, duration_ms)
        try:
            from nexus_memory.memory_store import get_memory_store

            get_memory_store().log_session_event(
                "tool_raw",
                json.dumps({"name": name, "args": args, "status": status, "result": str(result)[:1000]}, ensure_ascii=False),
            )
        except Exception:
            pass

        session = self._session
        if session is None or types is None:
            return
        scheduling = (
            types.FunctionResponseScheduling.WHEN_IDLE
            if name in NON_BLOCKING_TOOLS
            else types.FunctionResponseScheduling.INTERRUPT
        )
        try:
            await session.send_tool_response(
                function_responses=[
                    types.FunctionResponse(
                        id=call_id,
                        name=name,
                        response={"result": result},
                        scheduling=scheduling,
                    )
                ]
            )
        except Exception as exc:
            logger.debug("Live tool response failed (%s): %s", name, exc)

    async def _handle_tool_cancellation(self, cancellation: Any) -> None:
        ids = set(getattr(cancellation, "ids", None) or [])
        for call_id, task in list(self._tool_tasks.items()):
            if call_id not in ids:
                continue
            if not task.done():
                task.cancel()
            tool_name = self._tool_call_names.get(call_id, "tool")
            self._emit("on_tool_event", tool_name, "cancelled", None)
