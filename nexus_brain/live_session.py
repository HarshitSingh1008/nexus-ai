"""
NEXUS AI v4.0 — Native full-duplex Gemini Live audio/vision spine.

This module owns:
  * a schema-clean `LiveConnectConfig` setup frame for gemini-4-live
  * raw 16 kHz microphone streaming and persistent 24 kHz PCM playback
  * sub-50ms barge-in by clearing a callback-driven PCM ring buffer
  * non-blocking local tool dispatch (asyncio tasks) and cancellation
  * LOCAL/private mode (immediate disconnect + no screen egress)
  * EYE screen vision (single fresh JPEG or 1 FPS watched JPEGs)

The local orchestrator/reflex path remains available as the offline fallback;
this class is only instantiated when `[live].enabled = true`.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import queue
import re
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from websockets.exceptions import ConnectionClosed

logger = logging.getLogger("nexus.live")

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - SDK is bundled, but keep imports soft
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


# Tools that must never stall the spoken turn.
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
    """
    Extract a clean typed `properties` map for one local tool from ToolRegistry.

    LangChain `@tool` functions expose `.args` (pydantic-v1 style) or
    `.args_schema`; plain functions are described from their signature. The
    returned schema intentionally omits `additionalProperties` so Gemini Live
    accepts the setup frame without schema warnings.
    """
    schema = _tool_json_schema(name)
    properties = schema.get("properties")
    return dict(properties) if isinstance(properties, dict) else {}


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
    schema["properties"] = properties
    # Gemini Live rejects a root additionalProperties field; retain all other
    # typed MCP schema details for remote tools.
    schema.pop("additionalProperties", None)
    if not schema["properties"] and name in LOCAL_FUNCTION_TOOLS:
        logger.warning("Live tool '%s' has no typed properties in ToolRegistry", name)
    return schema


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
            "If a tool returns `success: false`, tell the user what failed or immediately try an alternate tool/method (e.g., `screen_probe` + `desktop_automation`).\n"
            "- Always complete multi-step GUI workflows end-to-end: observe screen -> execute click/drag/type/copy/paste -> verify."
        ),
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
    """
    Build a schema-clean `LiveConnectConfig`.

    `thinking_config` is omitted for MINIMAL, and `enable_affective_dialog` is
    omitted unless it was explicitly enabled in nexus.toml, so the setup frame
    is never rejected by stricter model revisions.
    """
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
        # Explicit activity signals only: Right Alt / HUD click-to-talk own the
        # turn boundaries, so server-side VAD must not pre-empt them (1007).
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


class GeminiLiveSession:
    """Own one native full-duplex Gemini Live connection and its audio I/O."""

    def __init__(
        self,
        config: Optional[LiveRuntimeConfig] = None,
        callbacks: Optional[LiveSessionCallbacks] = None,
        *,
        client_factory: Optional[Callable[..., Any]] = None,
        audio_capture: Optional[Any] = None,
        output_stream: Optional[Any] = None,
    ) -> None:
        # Default must resolve from nexus.toml + ~/.nexus_ai/.env so a bare
        # GeminiLiveSession() picks up GEMINI_API_KEY automatically.
        self.config = config or LiveRuntimeConfig.from_spec()
        self.callbacks = callbacks or LiveSessionCallbacks()

        self._client_factory = client_factory
        self._client: Optional[Any] = None
        self._session: Optional[Any] = None
        self._connect_cm: Optional[Any] = None
        self._active_model: str = self.config.model
        self._resumption_handle: Optional[str] = None
        self._quota_cooldown_until = 0.0
        self._connect_lock = asyncio.Lock()
        self._setup_ready = asyncio.Event()

        self._running = False
        self._private_mode = False
        self._state = "idle"
        self._activity_active = False
        self._activity_generation = 0
        self._auto_stop_on_silence = False
        self._activity_started_at = 0.0
        self._speech_seen = False
        self._speech_ms = 0
        self._silence_ms = 0
        self._listen_started_at = 0.0
        self.max_listen_s = 20.0
        self.thinking_timeout_s = 12.0
        self._last_server_message_at = 0.0
        self._thinking_started_at = 0.0
        self._thinking_watchdog_task: Optional[asyncio.Task] = None
        self._click_vad: Optional[Any] = None
        self._click_vad_initialized = False
        self._receive_task: Optional[asyncio.Task] = None
        self._audio_task: Optional[asyncio.Task] = None
        self._vision_task: Optional[asyncio.Task] = None
        self._tool_tasks: Dict[str, asyncio.Task] = {}

        self._audio_capture = audio_capture
        self._capture_owner = False
        self._mic_frame_queue: Optional[asyncio.Queue] = None

        # Callback-driven PCM output; Live audio arrives as mono 24 kHz int16.
        self._pcm_buf = bytearray()
        self._buf_lock = threading.Lock()
        self._playback_generation = 0
        self._priming = True
        self._turn_audio_done = False
        self._callback_active_audio = False
        self._output_sample_rate = 24000
        self._prebuffer_bytes = int(24000 * 0.08) * 2
        self._output_stream = output_stream
        self._owns_output_stream = output_stream is None
        self._last_barge_ms = 0.0

        # Vision watch flags (Upgrade #4: EYE frame diffing + rollover)
        self._vision_watch = False
        self._vision_watch_enabled = False  # Persistent flag across rollover
        self._eye_muted_by_user = False
        self._video_session_started_at: Optional[float] = None  # monotonic time of first video frame
        self._last_sent_thumbnail: Optional[Any] = None  # 64x36 grayscale for diffing
        
        self._user_text = ""
        self._assistant_text = ""
        self._output_turn_started = False
        self._last_input_transcript = ""
        self._memory_tasks: set[asyncio.Task] = set()

    # ── Small callback helpers ─────────────────────────────────────────────────

    def _emit(self, name: str, *args: Any) -> None:
        fn = getattr(self.callbacks, name, None)
        if not fn:
            return
        try:
            fn(*args)
        except Exception as exc:  # pragma: no cover - defensive
            logger.debug("Live callback %s failed: %s", name, exc)

    def _set_state(self, state: str) -> None:
        if state not in VALID_STATES:
            return
        self._state = state
        try:
            from nexus_brain.task_kernel import get_task_kernel
            get_task_kernel().set_user_busy(state in ("listening", "speaking", "thinking"))
        except Exception:
            pass
        if state != "thinking":
            self._cancel_thinking_watchdog()
        self._emit("on_state", state)

    def _cancel_thinking_watchdog(self) -> None:
        task = self._thinking_watchdog_task
        self._thinking_watchdog_task = None
        if task is None or task.done():
            return
        try:
            current = asyncio.current_task()
        except RuntimeError:
            current = None
        if task is not current:
            loop = task.get_loop()
            if loop.is_running():
                if current is None:
                    loop.call_soon_threadsafe(task.cancel)
                else:
                    task.cancel()

    def _start_thinking_watchdog(self) -> None:
        self._cancel_thinking_watchdog()
        self._thinking_started_at = time.monotonic()
        self._last_server_message_at = self._thinking_started_at
        self._thinking_watchdog_task = asyncio.create_task(
            self._thinking_watchdog(), name="nexus-live-thinking-watchdog"
        )

    async def _thinking_watchdog(self) -> None:
        try:
            await asyncio.sleep(self.thinking_timeout_s)
            if not self._running or self._state != "thinking":
                return
            logger.warning(
                "Gemini Live produced no response within %.1fs; resetting thinking state",
                self.thinking_timeout_s,
            )
            if self._thinking_watchdog_task is asyncio.current_task():
                self._thinking_watchdog_task = None
            self._set_state("idle")
            if (
                self._session is not None
                and self._last_server_message_at <= self._thinking_started_at
            ):
                reason = RuntimeError(
                    "Gemini Live receive loop had no server activity during thinking watchdog"
                )
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)
        except asyncio.CancelledError:
            return
        finally:
            if self._thinking_watchdog_task is asyncio.current_task():
                self._thinking_watchdog_task = None

    def _status(self) -> Dict[str, Any]:
        return {
            "type": "live_status",
            "enabled": self.config.enabled and not self._private_mode,
            "connected": self.connected,
            "private_mode": self._private_mode,
            "model": self._active_model,
            "voice": self.config.voice,
            "vision_enabled": self.config.vision_enabled,
            "vision_watch": self._vision_watch and bool(self._session),
            "active": self._activity_active,
            "barge_in_ms": round(self._last_barge_ms, 1),
        }

    def _emit_status(self) -> None:
        self._emit("on_status", self._status())

    def _emit_error(self, message: str) -> None:
        if message.startswith("Gemini Live"):
            logger.warning("%s", message)
        else:
            logger.warning("Gemini Live: %s", message)
        self._emit("on_error", message)

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    @property
    def connected(self) -> bool:
        return bool(
            self._session is not None
            and self._receive_task is not None
            and not self._receive_task.done()
            and self._audio_task is not None
            and not self._audio_task.done()
        )

    @property
    def private_mode(self) -> bool:
        return self._private_mode

    @property
    def activity_active(self) -> bool:
        return self._activity_active

    @property
    def quota_cooldown_active(self) -> bool:
        return time.monotonic() < self._quota_cooldown_until

    async def start(self) -> bool:
        self._running_loop = asyncio.get_running_loop()
        """Connect the Live session and start audio I/O. No-op in private mode."""
        async with self._connect_lock:
            return await self._start_locked()

    async def _start_locked(self) -> bool:
        if self._private_mode or not self.config.enabled:
            self._emit_status()
            return False
        if getattr(self, "_live_disabled_reason", None):
            self._emit_status()
            return False
        if self.quota_cooldown_active:
            self._emit_status()
            return False
        if self.connected and self._running:
            self._emit_status()
            return True
        if not self.config.api_key:
            self._emit_error("GEMINI_API_KEY/GOOGLE_API_KEY is not configured")
            self._emit_status()
            return False

        old_tasks = [
            task
            for task in (self._receive_task, self._audio_task)
            if task is not None and task is not asyncio.current_task() and not task.done()
        ]
        if old_tasks:
            self._running = False
        for task in old_tasks:
            task.cancel()
        if old_tasks:
            await asyncio.gather(*old_tasks, return_exceptions=True)
        self._receive_task = None
        self._audio_task = None
        await self._close_session()
        if self._state != "idle":
            self._set_state("idle")
        self._setup_ready.clear()

        try:
            self._client = self._create_client()
            self._session, self._connect_cm = await self._connect_with_fallback()
        except Exception as exc:
            error_text = str(exc)
            if self._is_invalid_resumption_error(exc):
                self._resumption_handle = None
            if "1008" in error_text or "api key not valid" in error_text.lower():
                self._live_disabled_reason = error_text
                self._emit_error(
                    "Gemini Live disabled (invalid API key) — using local/Groq fallback"
                )
            elif "1011" in error_text or "quota" in error_text.lower():
                self._quota_cooldown_until = time.monotonic() + 60.0
                self._emit_error(
                    "Gemini Live quota exceeded — using local/Groq fallback"
                )
            else:
                self._emit_error(f"Live connect failed: {exc}")
            self._emit_status()
            return False

        # __aenter__ completes the SDK setup handshake before it returns.
        self._setup_ready.set()
        self._running = True
        self._ensure_output_stream()
        self._receive_task = asyncio.create_task(self._receive_loop(), name="nexus-live-receive")
        self._audio_task = asyncio.create_task(self._audio_pump_loop(), name="nexus-live-audio")
        if self.config.vision_enabled and not self._private_mode and not getattr(self, "_eye_muted_by_user", False):
            await self.set_vision_watch(True)
        self._emit_status()
        logger.info("Gemini Live connected (%s, voice=%s)", self._active_model, self.config.voice)
        return True

    @staticmethod
    def _is_invalid_resumption_error(error: BaseException) -> bool:
        codes = (
            getattr(error, "code", None),
            getattr(getattr(error, "rcvd", None), "code", None),
            getattr(getattr(error, "sent", None), "code", None),
        )
        return any(code in (1007, 1008, "1007", "1008") for code in codes) or bool(
            re.search(r"\b100[78]\b", str(error))
        )

    @staticmethod
    def _is_receive_disconnect_error(error: BaseException) -> bool:
        if isinstance(error, ConnectionClosed) or GeminiLiveSession._is_invalid_resumption_error(
            error
        ):
            return True
        message = str(error).lower()
        if re.search(r"\b10(?:00|01|06|07|08|11)\b", message):
            return True
        return (
            any(word in message for word in ("closed", "reset", "lost", "terminated"))
            and any(
                word in message for word in ("websocket", "connection", "session", "socket")
            )
        )

    def _create_client(self) -> Any:
        if self._client_factory is not None:
            return self._client_factory(
                api_key=self.config.api_key,
                http_options={"api_version": "v1beta"},
            )
        if genai is None:  # pragma: no cover
            raise RuntimeError("google-genai is not installed")
        return genai.Client(
            api_key=self.config.api_key,
            http_options={"api_version": "v1beta"},
        )

    async def _connect_with_fallback(self) -> Tuple[Any, Any]:
        candidates = [self.config.model]
        fallback = self.config.fallback_model
        if fallback and fallback != self.config.model:
            candidates.append(fallback)

        last_error: Optional[Exception] = None
        for model in candidates:
            if model != candidates[0]:
                self._resumption_handle = None
            config = build_live_connect_config(
                self.config,
                resumption_handle=self._resumption_handle,
                vision_watch_enabled=self._vision_watch_enabled,
            )
            try:
                cm = self._client.aio.live.connect(model=model, config=config)
                session = await cm.__aenter__()
                self._active_model = model
                return session, cm
            except Exception as exc:
                last_error = exc
                if self._is_invalid_resumption_error(exc):
                    self._resumption_handle = None
                logger.warning("Gemini Live model %s rejected: %s", model, exc)
                continue
        raise last_error or RuntimeError("No Gemini Live model available")

    async def stop(self) -> None:
        """Disconnect and release audio resources immediately."""
        async with self._connect_lock:
            await self._stop_locked()

    async def _stop_locked(self) -> None:
        self._running = False
        self._activity_active = False
        self._auto_stop_on_silence = False
        self._setup_ready.clear()
        self.flush_playback()

        tasks = []
        current = asyncio.current_task()
        for task in (
            self._audio_task,
            self._receive_task,
            self._thinking_watchdog_task,
            self._vision_task,
            *tuple(self._memory_tasks),
        ):
            if task is not None and task is not current and not task.done():
                tasks.append(task)
        for task in list(self._tool_tasks.values()):
            if task is not current and not task.done():
                tasks.append(task)
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        self._tool_tasks.clear()
        self._vision_watch = False
        self._vision_watch_enabled = False
        self._last_sent_thumbnail = None
        self._video_session_started_at = None

        self._receive_task = None
        self._audio_task = None
        self._thinking_watchdog_task = None
        self._vision_task = None
        await self._close_session()
        self._stop_output_stream()
        self._emit("on_vision_status", False)
        self._emit_status()

    async def _close_session(self) -> None:
        """Close the current Live session and its context manager exactly once."""
        cm, self._connect_cm = self._connect_cm, None
        session, self._session = self._session, None
        if session is not None:
            try:
                await session.close()
            except Exception:
                pass
        if cm is not None:
            try:
                await cm.__aexit__(None, None, None)
            except Exception:
                pass

    async def close(self) -> None:
        await self.stop()

    # ── Inbound Gemini Live stream ─────────────────────────────────────────────

    async def _receive_loop(self) -> None:
        try:
            await self._receive_messages()
        except asyncio.CancelledError:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live receive loop was cancelled unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await asyncio.shield(self._handle_disconnect(reason))
            raise
        except Exception as exc:
            logger.warning("Gemini Live receive loop exited unexpectedly: %s", exc)
            if self._running and self._session is not None:
                await self._handle_disconnect(exc)
        finally:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live receive loop exited unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)

    async def _receive_messages(self) -> None:
        """
        Keep consuming messages across every turn.

        `turn_complete` only ends *one* model turn — it must never end the
        receive task. A `go_away` frame or a dropped WebSocket closes the dead
        session and clears `self._session`; the next voice turn transparently
        reconnects with `self._resumption_handle`.
        """
        empty_receives = 0
        while self._running and self._session is not None:
            session = self._session
            received = 0
            turn_completed = False
            try:
                async for message in session.receive():
                    if not self._running or self._session is not session:
                        return
                    if getattr(message, "go_away", None):
                        go_away = getattr(message, "go_away", None)
                        time_left = getattr(go_away, "time_left", None)
                        logger.warning("Gemini Live go_away time_left=%s", time_left)
                        reason = RuntimeError(
                            "Gemini Live server sent go_away; session is closing"
                        )
                        self._emit_error(str(reason))
                        try:
                            await asyncio.sleep(min(5.0, 5.0))
                        except asyncio.CancelledError:
                            raise
                        await self._handle_disconnect(reason)
                        return
                    received += 1
                    await self._handle_message(message)
                    content = getattr(message, "server_content", None)
                    turn_completed = turn_completed or bool(
                        getattr(content, "turn_complete", False)
                    )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if not self._running or self._session is not session:
                    return
                if self._is_receive_disconnect_error(exc):
                    self._emit_error(f"Live stream disconnected: {exc}")
                    await self._handle_disconnect(exc)
                    return
                self._emit_error(f"Live receive hiccup; keeping session open: {exc}")
                await asyncio.sleep(0.05)
                continue
            else:
                if not self._running or self._session is not session:
                    return
                if received == 0:
                    empty_receives += 1
                    if empty_receives >= 3:
                        reason = RuntimeError(
                            "Gemini Live receive iterator ended without messages "
                            "three times; treating the socket as closed"
                        )
                        self._emit_error(str(reason))
                        await self._handle_disconnect(reason)
                        return
                else:
                    empty_receives = 0
                    if turn_completed:
                        logger.debug("Gemini Live turn completed; keeping session open")
            if received == 0:
                await asyncio.sleep(0.05)

    async def _handle_disconnect(self, reason: Optional[BaseException] = None) -> None:
        """Close a dead Live session and mark it disconnected for auto-reconnect."""
        async with self._connect_lock:
            self._cancel_thinking_watchdog()
            if reason is not None and self._is_invalid_resumption_error(reason):
                self._resumption_handle = None
            self._activity_active = False
            self._auto_stop_on_silence = False
            self._setup_ready.clear()
            self._output_turn_started = False
            self.flush_playback()
            await self._close_session()
            if reason is not None:
                logger.debug("Gemini Live session released: %s", reason)
            # Deliberately keep `_running = True`: the next activity_start calls
            # start() again, reusing `self._resumption_handle` for continuity.
            self._emit_status()

    async def _handle_message(self, message: Any) -> None:
        if message is None:
            return
        self._last_server_message_at = time.monotonic()
        if getattr(message, "setup_complete", None):
            self._setup_ready.set()
            self._set_state("idle")

        cancellation = getattr(message, "tool_call_cancellation", None)
        if cancellation:
            await self._handle_tool_cancellation(cancellation)

        tool_call = getattr(message, "tool_call", None)
        calls = list(getattr(tool_call, "function_calls", None) or [])
        if calls:
            self._cancel_thinking_watchdog()
            await self._dispatch_tool_calls(calls)

        resumption = getattr(message, "session_resumption_update", None)
        if resumption:
            handle = getattr(resumption, "new_handle", None)
            if handle:
                self._resumption_handle = handle

        content = getattr(message, "server_content", None)
        if not content:
            if getattr(message, "setup_complete", None):
                self._setup_ready.set()
                self._set_state("idle")
            return

        if getattr(content, "interrupted", False):
            self._cancel_thinking_watchdog()
            self.flush_playback()
            self._set_state("idle")
            return

        has_output_transcription = self._handle_transcriptions(content)
        if has_output_transcription:
            self._cancel_thinking_watchdog()

        model_turn = getattr(content, "model_turn", None)
        for part in list(getattr(model_turn, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None) if inline else None
            if data:
                self._cancel_thinking_watchdog()
                self.enqueue_audio(bytes(data))
            text = getattr(part, "text", None)
            if text and not has_output_transcription:
                self._assistant_text += text

        if getattr(content, "turn_complete", False):
            self._cancel_thinking_watchdog()
            self._output_turn_started = False
            self._mark_output_turn_complete()
            self._schedule_memory_extraction()

    def _handle_transcriptions(self, content: Any) -> bool:
        input_tx = getattr(content, "input_transcription", None)
        interim_tx = getattr(content, "interim_input_transcription", None)
        tx = input_tx or interim_tx
        text = str(getattr(tx, "text", "") or "")
        if text and text != self._last_input_transcript:
            self._last_input_transcript = text
            if input_tx is not None:
                self._user_text += text
            self._emit("on_user_transcript", text)
            try:
                from nexus_memory.memory_store import get_memory_store
                get_memory_store().log_session_event("user", text)
            except Exception:
                pass

        output_tx = getattr(content, "output_transcription", None)
        text = str(getattr(output_tx, "text", "") or "")
        has_output_transcription = bool(text)
        if text:
            reset = not self._output_turn_started
            self._output_turn_started = True
            self._assistant_text += text
            self._emit("on_subtitle_delta", text, reset)
            try:
                from nexus_memory.memory_store import get_memory_store
                get_memory_store().log_session_event("assistant", text)
            except Exception:
                pass
            self._set_state("speaking")
        return has_output_transcription

    def _schedule_memory_extraction(self) -> None:
        user = self._user_text.strip()
        assistant = self._assistant_text.strip()
        self._user_text = ""
        self._assistant_text = ""
        self._last_input_transcript = ""
        if not user and not assistant:
            return
        try:
            task = asyncio.create_task(
                self._extract_memory(user, assistant), name="nexus-live-memory"
            )
            self._memory_tasks.add(task)
            task.add_done_callback(self._memory_tasks.discard)
        except RuntimeError:  # pragma: no cover - no running loop
            pass

    async def _extract_memory(self, user: str, assistant: str) -> None:
        try:
            u_clean = (user or "").strip()
            if len(u_clean) < 20:
                return
            if os.environ.get("NEXUS_LIVE_BG_MEMORY", "1") == "0":
                return
            u_low = u_clean.lower()
            _FACT_SIGNALS = (
                "my ", "i am ", "i'm ", "i live", "i like", "i prefer",
                "remember", "call me", "work at", "study ", "my name",
            )
            if not any(sig in u_low for sig in _FACT_SIGNALS):
                return
            now = time.monotonic()
            last = getattr(self, "_last_memory_extract_at", 0.0)
            if now - last < 30.0:
                return
            self._last_memory_extract_at = now
            from nexus_memory.fact_extractor import FactExtractor
            from nexus_memory.user_profile import get_user_profile

            facts = await FactExtractor().extract_async(user, assistant)
            if not facts:
                return
            profile = get_user_profile()
            for fact in facts[:10]:
                await asyncio.to_thread(profile.remember, fact)
        except Exception as exc:
            logger.debug("Live memory extraction skipped: %s", exc)

    # ── Tool bridge ────────────────────────────────────────────────────────────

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
            task.add_done_callback(lambda _t, key=call_id: self._tool_tasks.pop(key, None))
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

                result = await get_tool_registry().execute(name, args)
            if isinstance(result, str):
                try:
                    import json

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
            self._emit("on_tool_event", call_id.split(":", 1)[0], "cancelled", None)

    # ── Microphone input + activity signals ────────────────────────────────────

    def _get_audio_capture(self) -> Optional[Any]:
        if self._audio_capture is not None:
            return self._audio_capture
        try:
            from nexus_audio.capture import get_audio_capture

            self._audio_capture = get_audio_capture()
            self._capture_owner = True
        except Exception as exc:
            logger.debug("Live audio capture unavailable: %s", exc)
        return self._audio_capture

    def _push_mic_frame(self, frame: bytes) -> None:
        """Feed the HUD radial bars; never let a visualization failure kill audio."""
        if not frame:
            return
        data = bytes(frame)
        callback = getattr(self.callbacks, "on_mic_frame", None)
        if callback is not None:
            try:
                callback(data)
                return
            except Exception as exc:  # pragma: no cover - defensive
                logger.debug("Live mic-frame callback failed: %s", exc)
        try:
            from nexus_overlay.audio_tap import get_audio_tap_manager

            get_audio_tap_manager().push_mic_frame(data)
        except Exception:  # pragma: no cover - defensive
            pass

    def _is_speech_frame(self, frame: bytes) -> bool:
        if not self._click_vad_initialized:
            self._click_vad_initialized = True
            try:
                import webrtcvad

                self._click_vad = webrtcvad.Vad(1)
            except ImportError:
                self._click_vad = None
        if self._click_vad is not None:
            try:
                vad_frame = frame[:960]
                if len(vad_frame) == 960:
                    return bool(self._click_vad.is_speech(vad_frame, 16000))
            except (ValueError, TypeError):
                logger.debug("WebRTC VAD rejected a Live input frame; using RMS")

        try:
            import numpy as np

            samples = np.frombuffer(frame, dtype=np.int16).astype(np.float32)
            if samples.size == 0:
                return False
            rms = float(np.sqrt(np.mean(np.square(samples / 32768.0))))
            return rms > 0.003
        except (ImportError, ValueError):
            return False

    def _auto_stop_reason(self, frame: Optional[bytes] = None) -> Optional[str]:
        if not self._auto_stop_on_silence or not self._activity_active:
            return None

        elapsed = time.monotonic() - self._listen_started_at
        if elapsed >= self.max_listen_s:
            return "max_listen"
        if frame:
            if self._is_speech_frame(frame):
                self._speech_seen = True
                self._speech_ms += 30
                self._silence_ms = 0
            elif self._speech_ms >= 150:
                self._silence_ms += 30

        if self._speech_seen and self._speech_ms >= 150:
            if self._silence_ms >= self.config.silence_stop_s * 1000:
                return "silence"
        elif self._speech_ms < 150 and elapsed >= self.config.no_speech_timeout_s:
            return "no_speech"
        return None

    async def _finish_auto_stop(self, reason: str) -> None:
        await self.hold_activity("up")
        if reason in ("no_speech", "max_listen"):
            self._set_state("idle")

    async def _audio_pump_loop(self) -> None:
        try:
            await self._run_audio_pump()
        except asyncio.CancelledError:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live audio pump was cancelled unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await asyncio.shield(self._handle_disconnect(reason))
            raise
        except Exception as exc:
            logger.warning("Gemini Live audio pump exited unexpectedly: %s", exc)
            if self._running and self._session is not None:
                await self._handle_disconnect(exc)
        finally:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live audio pump exited unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)

    async def _run_audio_pump(self) -> None:
        capture = self._get_audio_capture()
        if capture is None:
            return
        try:
            started = await asyncio.to_thread(capture.ensure_started)
        except Exception as exc:
            self._emit_error(f"Microphone start failed: {exc}")
            return
        if not started:
            self._emit_error("Microphone unavailable for Gemini Live")
            return

        loop = asyncio.get_running_loop()
        frame_queue: asyncio.Queue = asyncio.Queue(maxsize=32)
        self._mic_frame_queue = frame_queue
        subscribe = getattr(capture, "subscribe_live_frames", None)
        unsubscribe = getattr(capture, "unsubscribe_live_frames", None)
        subscribed = callable(subscribe)
        if subscribed:
            subscribe(loop, frame_queue)
        try:
            while self._running and not self._private_mode:
                if not self._activity_active:
                    await asyncio.sleep(0.01)
                    continue
                await self._wait_setup_ready()
                generation = self._activity_generation
                try:
                    if subscribed:
                        frame = await asyncio.wait_for(frame_queue.get(), timeout=0.1)
                    else:
                        # Compatibility for injected capture fakes and older
                        # capture providers; production uses the callback queue.
                        frame = await asyncio.to_thread(capture.get_frame, 0.10)
                except asyncio.TimeoutError:
                    reason = self._auto_stop_reason()
                    if reason:
                        await self._finish_auto_stop(reason)
                    continue
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.warning("Live mic frame error; retrying: %s", exc)
                    await asyncio.sleep(0.05)
                    continue
                if not frame:
                    reason = self._auto_stop_reason()
                    if reason:
                        await self._finish_auto_stop(reason)
                    continue
                session = self._session
                if generation != self._activity_generation or not self._activity_active:
                    continue
                self._push_mic_frame(bytes(frame))
                if session is None or types is None:
                    continue
                try:
                    await session.send_realtime_input(
                        audio=types.Blob(
                            data=bytes(frame), mime_type="audio/pcm;rate=16000"
                        )
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    error_text = str(exc).lower()
                    fatal_closed = (
                        isinstance(exc, ConnectionClosed)
                        or bool(getattr(session, "closed", False))
                        or (
                            any(
                                word in error_text
                                for word in ("websocket", "session", "connection")
                            )
                            and "closed" in error_text
                        )
                    )
                    if fatal_closed:
                        if self._session is session:
                            await self._handle_disconnect(exc)
                        break
                    logger.warning("Transient Live audio send failed; retrying: %s", exc)
                    await asyncio.sleep(0.05)
                    continue
                reason = self._auto_stop_reason(bytes(frame))
                if reason:
                    await self._finish_auto_stop(reason)
        finally:
            if subscribed and callable(unsubscribe):
                unsubscribe(frame_queue)
            if self._mic_frame_queue is frame_queue:
                self._mic_frame_queue = None

    async def _wait_setup_ready(self) -> None:
        if self._setup_ready.is_set():
            return
        await self._setup_ready.wait()

    async def hold_activity(self, phase: str, auto_stop: bool = False) -> None:
        """Hold-to-talk: activity_start on key down, activity_end on key up."""
        session = self._session
        if session is None or self._private_mode or types is None:
            return
        if phase == "down":
            if self._activity_active:
                return
            self._cancel_thinking_watchdog()
            self._speech_seen = False
            self._speech_ms = 0
            self._silence_ms = 0
            self._listen_started_at = time.monotonic()
            await self._wait_setup_ready()
            if self._session is not session:
                return
            self.flush_playback()  # barge-in on Right Alt press
            self._activity_generation += 1
            self._drain_mic_frames()
            try:
                await session.send_realtime_input(activity_start=types.ActivityStart())
            except Exception as exc:
                logger.debug("Live activity_start failed: %s", exc)
                return
            self._drain_mic_frames()
            self._activity_active = True
            self._auto_stop_on_silence = bool(auto_stop)
            self._activity_started_at = self._listen_started_at
            self._set_state("listening")
        elif phase == "up":
            if not self._activity_active:
                return
            self._activity_active = False
            self._auto_stop_on_silence = False
            self._activity_generation += 1
            try:
                # Automatic VAD is disabled — sending audio_stream_end here
                # closes the input stream and breaks subsequent turns.
                await session.send_realtime_input(activity_end=types.ActivityEnd())
            except Exception as exc:
                logger.debug("Live activity_end failed: %s", exc)
            self._set_state("thinking")
            self._start_thinking_watchdog()
        self._emit_status()

    async def toggle_activity(self) -> bool:
        """HUD click-to-talk toggle mapped onto activity start/end."""
        if not self.connected or self._private_mode:
            return False
        if self._activity_active:
            await self.hold_activity("up")
        else:
            await self.hold_activity("down", auto_stop=True)
        return self._activity_active

    # ── Playback / barge-in ────────────────────────────────────────────────────

    def _stop_output_stream(self) -> None:
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.stop()
            except Exception as exc:
                logger.warning("Live output stream stop failed: %s", exc)
            try:
                stream.close()
            except Exception as exc:
                logger.warning("Live output stream close failed: %s", exc)
            self._output_stream = None

    def _ensure_output_stream(self) -> None:
        if self._output_stream is not None or not self._owns_output_stream:
            return
        try:
            import sounddevice as sd

            candidate_rates = []
            for sample_rate in (24000, 48000):
                try:
                    sd.check_output_settings(
                        samplerate=sample_rate, channels=1, dtype="int16"
                    )
                    candidate_rates.append(sample_rate)
                except Exception as exc:
                    logger.info(
                        "Live output does not support %s Hz: %s", sample_rate, exc
                    )

            try:
                output_device = sd.query_devices(kind="output")
                default_rate = int(float(output_device.get("default_samplerate") or 0))
                if default_rate and default_rate not in candidate_rates:
                    sd.check_output_settings(
                        samplerate=default_rate, channels=1, dtype="int16"
                    )
                    candidate_rates.append(default_rate)
            except Exception as exc:
                logger.info("Live output default-rate probe failed: %s", exc)

            for sample_rate in candidate_rates:
                stream = None
                try:
                    stream = sd.RawOutputStream(
                        samplerate=sample_rate,
                        channels=1,
                        dtype="int16",
                        blocksize=max(1, int(round(sample_rate * 0.04))),
                        latency=0.15,
                        callback=self._audio_output_callback,
                    )
                    stream.start()
                    self._output_stream = stream
                    self._output_sample_rate = sample_rate
                    self._prebuffer_bytes = int(sample_rate * 0.12) * 2
                    logger.info(
                        "Live PCM output started at %s Hz", sample_rate
                    )
                    return
                except Exception as exc:
                    logger.warning(
                        "Live output stream failed at %s Hz: %s", sample_rate, exc
                    )
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception as close_exc:
                            logger.warning(
                                "Failed Live output stream close after open error: %s",
                                close_exc,
                            )
            logger.warning("No supported Live PCM output sample rate was found")
        except Exception as exc:
            logger.warning("Live PCM output unavailable: %s", exc)

    def enqueue_audio(self, pcm: bytes) -> None:
        if not pcm:
            return
        data = bytes(pcm)
        if len(data) % 2:
            data = data[:-1]
        if not data:
            return
        with self._buf_lock:
            generation = self._playback_generation
            output_rate = self._output_sample_rate
        if output_rate != 24000:
            try:
                import numpy as np

                samples = np.frombuffer(data, dtype=np.int16)
                if output_rate == 48000:
                    resampled = np.empty(samples.size * 2, dtype=np.int16)
                    resampled[::2] = samples
                    if samples.size > 1:
                        mids = (
                            samples[:-1].astype(np.int32)
                            + samples[1:].astype(np.int32)
                        ) / 2.0
                        resampled[1:-1:2] = np.rint(mids).astype(np.int16)
                    resampled[-1] = samples[-1]
                else:
                    output_count = max(
                        1, int(round(samples.size * output_rate / 24000))
                    )
                    source_positions = np.arange(samples.size, dtype=np.float64)
                    target_positions = (
                        np.arange(output_count, dtype=np.float64) * 24000 / output_rate
                    )
                    resampled = np.interp(
                        target_positions, source_positions, samples
                    ).astype(np.int16)
                data = resampled.tobytes()
            except Exception as exc:
                logger.warning("Live PCM resampling failed: %s", exc)
                return
        with self._buf_lock:
            if generation != self._playback_generation:
                return
            if self._turn_audio_done or self._prebuffer_bytes == 0:
                self._priming = True
                self._turn_audio_done = False
                if self._prebuffer_bytes == 0 and output_rate:
                    self._prebuffer_bytes = int(output_rate * 0.12) * 2
            self._pcm_buf.extend(data)

    def flush_playback(self) -> float:
        """Clear pending PCM and abort active audio output buffer immediately."""
        started = time.perf_counter()
        with self._buf_lock:
            self._playback_generation += 1
            self._pcm_buf.clear()
            self._prebuffer_bytes = 0
            self._priming = True
            self._turn_audio_done = False
            self._callback_active_audio = False
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.abort()
                stream.start()
            except Exception:
                pass
        self._last_barge_ms = (time.perf_counter() - started) * 1000.0
        return self._last_barge_ms

    def is_playing(self) -> bool:
        with self._buf_lock:
            return bool(self._pcm_buf) or self._callback_active_audio

    def _audio_output_callback(
        self, outdata: Any, frames: int, time_info: Any, status: Any
    ) -> None:
        """Drain buffered PCM into sounddevice without blocking the audio callback."""
        if status:
            logger.warning("Live output callback status: %s", status)
        needed = max(0, int(frames)) * 2
        played = b""
        try:
            with self._buf_lock:
                if self._priming and (
                    len(self._pcm_buf) >= self._prebuffer_bytes
                    or self._turn_audio_done
                ):
                    self._priming = False
                if self._priming:
                    output = b"\x00" * needed
                    self._callback_active_audio = False
                else:
                    take = min(needed, len(self._pcm_buf))
                    played = bytes(self._pcm_buf[:take])
                    output = played + b"\x00" * (needed - take)
                    del self._pcm_buf[:take]
                    self._callback_active_audio = take > 0
                outdata[:needed] = output
                finished = (
                    self._turn_audio_done
                    and not self._pcm_buf
                    and not self._callback_active_audio
                )
            if played:
                self._emit_played_audio(played)
            if finished:
                self._set_state("idle")
                self._emit_status()
        except Exception as exc:
            logger.warning("Live output callback failed: %s", exc, exc_info=True)
            try:
                outdata[:] = b"\x00" * len(outdata)
            except Exception as silence_exc:
                logger.warning(
                    "Live output callback could not zero-fill: %s", silence_exc
                )
            with self._buf_lock:
                self._callback_active_audio = False
                finished = self._turn_audio_done and not self._pcm_buf
            if finished:
                self._set_state("idle")
                self._emit_status()

    def _emit_played_audio(self, pcm: bytes) -> None:
        """Forward audio to the FFT tap at the rate it is actually played."""
        try:
            import numpy as np

            samples = np.frombuffer(pcm, dtype=np.int16)
            if samples.size == 0:
                return
            output_count = max(
                1, int(round(samples.size * 16000 / self._output_sample_rate))
            )
            positions = (
                np.arange(output_count, dtype=np.float64)
                * self._output_sample_rate
                / 16000
            )
            resampled = np.interp(
                positions,
                np.arange(samples.size, dtype=np.float64),
                samples.astype(np.float64),
            ).astype(np.int16)
            self._emit("on_audio_output", resampled.tobytes())
        except Exception as exc:
            logger.warning("Live playback audio tap failed: %s", exc)

    def _mark_output_turn_complete(self) -> None:
        with self._buf_lock:
            self._turn_audio_done = True
            finished = not self._pcm_buf and not self._callback_active_audio
        if finished:
            self._set_state("idle")
            self._emit_status()

    def _drain_mic_frames(self) -> None:
        capture = self._get_audio_capture()
        frame_queue = getattr(capture, "_frame_queue", None)
        for target in (frame_queue, self._mic_frame_queue):
            if target is None:
                continue
            while True:
                try:
                    target.get_nowait()
                except (queue.Empty, asyncio.QueueEmpty):
                    break

    # ── Private mode + screen vision ───────────────────────────────────────────

    async def set_private_mode(self, enabled: bool) -> Dict[str, Any]:
        """LOCAL mode: disconnect immediately and block every outbound frame."""
        enabled = bool(enabled)
        self._private_mode = enabled
        self._vision_watch = False
        self._vision_watch_enabled = False
        self._last_sent_thumbnail = None
        self._video_session_started_at = None
        if self._vision_task and not self._vision_task.done():
            self._vision_task.cancel()
            self._vision_task = None
        if enabled:
            await self.stop()
        elif self.config.enabled:
            await self.start()
        self._emit("on_vision_status", False)
        self._emit_status()
        return self._status()

    @staticmethod
    def _capture_screen_jpeg() -> bytes:
        """Backward compatibility: capture screen as JPEG only (for existing tests)."""
        jpeg_bytes, _ = GeminiLiveSession._capture_screen_jpeg_and_thumbnail()
        return jpeg_bytes

    @staticmethod
    def _capture_screen_jpeg_and_thumbnail() -> Tuple[bytes, Any]:
        """
        Capture screen as JPEG and also return 64x36 grayscale NumPy thumbnail for diffing.
        Returns: (jpeg_bytes, thumbnail_array)
        """
        import numpy as np
        from PIL import ImageGrab

        image = ImageGrab.grab().convert("RGB")
        try:
            from nexus_tools.screen_probe import apply_privacy_masks
            image = apply_privacy_masks(image)
        except Exception:
            pass
        # Full JPEG for sending
        image_full = image.copy()
        image_full.thumbnail((1024, 1024))
        buffer = io.BytesIO()
        image_full.save(buffer, format="JPEG", quality=72)
        jpeg_bytes = buffer.getvalue()
        
        # Thumbnail for diffing (64x36 grayscale)
        thumb = image.copy()
        thumb.thumbnail((64, 36))
        thumb_gray = thumb.convert("L")  # grayscale
        thumb_array = np.array(thumb_gray, dtype=np.float32)  # 0-255
        return jpeg_bytes, thumb_array

    async def send_text_turn(self, text: str) -> bool:
        if not text or self._session is None:
            return False
        try:
            await self._session.send_client_content(
                turns={"role": "user", "parts": [{"text": json.loads(json.dumps(text))}]},
                turn_complete=True,
            )
            return True
        except Exception as exc:
            logger.warning("Live text turn failed: %s", exc)
            return False

    def push_video_frame_threadsafe(self, jpeg_bytes: bytes) -> bool:
        if not jpeg_bytes:
            return False
        loop = getattr(self, "_running_loop", None)
        if loop is None or not loop.is_running():
            return False
        try:
            asyncio.run_coroutine_threadsafe(self._push_video_frame(jpeg_bytes), loop)
            return True
        except Exception:
            return False

    async def _push_video_frame(self, jpeg_bytes: bytes) -> None:
        if self._session is not None:
            await self._session.send_realtime_input(
                video=types.Blob(data=jpeg_bytes, mime_type="image/jpeg")
            )

    async def send_screen_frame(self, *, watch: bool = False) -> bool:
        """Send one fresh JPEG, or start/stop a 1 FPS watch stream."""
        if watch:
            return await self.set_vision_watch(True)
        return await self._send_one_screen_frame()

    async def _send_one_screen_frame(self) -> bool:
        # An EYE click is explicit opt-in; [live].vision_enabled only governs
        # automatic vision on boot, never a deliberate user action.
        if self._private_mode or self._session is None or types is None:
            self._emit("on_vision_status", False)
            return False
        try:
            jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
            
            # Track video session start for rollover (Part 4)
            if self._video_session_started_at is None:
                self._video_session_started_at = time.monotonic()
            
            await self._session.send_realtime_input(
                video=types.Blob(data=jpeg, mime_type="image/jpeg")
            )
            self._last_sent_thumbnail = thumb
            self._emit("on_vision_status", self._vision_watch_enabled)
            return True
        except Exception as exc:
            logger.debug("Live screen frame failed: %s", exc)
            return False

    async def set_vision_watch(self, enabled: bool) -> bool:
        self._eye_muted_by_user = not bool(enabled)
        enabled = (
            bool(enabled) and not self._private_mode and self._session is not None
        )
        # Vision watch enabled flag persists across rollover reconnects
        self._vision_watch_enabled = enabled
        self._vision_watch = enabled
        if not enabled:
            if self._vision_task and not self._vision_task.done():
                self._vision_task.cancel()
            self._vision_task = None
            self._last_sent_thumbnail = None
            self._video_session_started_at = None
            self._emit("on_vision_status", False)
            return False
        await self._send_one_screen_frame()
        if self._vision_task is None or self._vision_task.done():
            self._vision_task = asyncio.create_task(
                self._vision_watch_loop(), name="nexus-live-vision"
            )
        self._emit("on_vision_status", True)
        return True

    async def _vision_watch_loop(self) -> None:
        """
        EYE frame diffing + seamless rollover (Upgrade #4).
        
        - Compute 64x36 grayscale thumbnail of each frame
        - Compare mean absolute diff against last sent thumbnail
        - Skip unchanged frames (threshold >= 1.8 on 0-255 scale)
        - 15.0s max quiet-screen heartbeat
        - Rollover at 110.0s: wait up to 5s for active speech/turn, then reconnect
        """
        import numpy as np
        
        DIFF_THRESHOLD = 1.8  # mean absolute diff on 0-255 scale
        QUIET_HEARTBEAT = 15.0  # seconds
        ROLLOVER_AT = 110.0  # seconds
        ROLLOVER_GRACE = 5.0  # seconds
        
        last_sent_time = time.monotonic()
        
        try:
            while self._vision_watch_enabled and self._session is not None and not self._private_mode:
                await asyncio.sleep(1.0)
                
                if self._session is None or self._private_mode:
                    break
                
                # Check rollover
                if self._video_session_started_at is not None:
                    elapsed = time.monotonic() - self._video_session_started_at
                    if elapsed >= ROLLOVER_AT:
                        # Rollover: wait up to 5s for active turn to finish
                        grace_deadline = time.monotonic() + ROLLOVER_GRACE
                        while time.monotonic() < grace_deadline:
                            # Check if model is currently speaking/thinking
                            if self._state in ("speaking", "thinking"):
                                await asyncio.sleep(0.2)
                                continue
                            break
                        # Reconnect transparently
                        logger.info("EYE rollover: reconnecting Live session at %.1fs", elapsed)
                        self._vision_watch = False  # Stop current loop
                        try:
                            # Keep _vision_watch_enabled = True
                            # Reset video session timer
                            self._video_session_started_at = None
                            self._last_sent_thumbnail = None
                            # Trigger reconnect with resumption handle
                            await self._handle_disconnect(RuntimeError("EYE rollover reconnect"))
                            self._vision_watch_enabled = True
                            await self.start()
                            if self._session is not None:
                                # Restart vision watch
                                self._vision_watch = True
                                await self._send_one_screen_frame()
                                last_sent_time = time.monotonic()
                                continue
                        except Exception as e:
                            logger.error("EYE rollover reconnect failed: %s", e)
                        break
                
                # Capture frame and thumbnail
                try:
                    jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
                except Exception as e:
                    logger.debug("Screen capture failed in watch loop: %s", e)
                    continue
                
                # Frame diffing: compare mean absolute diff
                send_frame = True
                if self._last_sent_thumbnail is not None:
                    # Ensure same shape
                    if thumb.shape == self._last_sent_thumbnail.shape:
                        diff = np.mean(np.abs(thumb.astype(np.float32) - self._last_sent_thumbnail.astype(np.float32)))
                        if diff < DIFF_THRESHOLD:
                            send_frame = False
                
                # Quiet heartbeat: force send every 15s even if unchanged
                if not send_frame:
                    if time.monotonic() - last_sent_time >= QUIET_HEARTBEAT:
                        send_frame = True
                
                if send_frame:
                    try:
                        await self._session.send_realtime_input(
                            video=types.Blob(data=jpeg, mime_type="image/jpeg")
                        )
                        self._last_sent_thumbnail = thumb
                        last_sent_time = time.monotonic()
                    except Exception as e:
                        logger.debug("Live vision send failed: %s", e)
                        # Session might be dead; loop will exit
                        break
                        
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error("Vision watch loop error: %s", e)

    # ── Diagnostics (used by selftest / tests) ─────────────────────────────────

    def setup_frame(self) -> Dict[str, Any]:
        """Serialized setup frame with all None fields removed."""
        config = build_live_connect_config(self.config)
        return config.model_dump(exclude_none=True) if hasattr(config, "model_dump") else {}
