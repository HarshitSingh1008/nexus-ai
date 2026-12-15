This file is a merged representation of a subset of the codebase, containing specifically included files, combined into a single document by Repomix.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Only files matching these patterns are included: nexus_brain/live_session.py, nexus_overlay/core_integration.py, frontend/src/App.tsx
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
```
frontend/
  src/
    App.tsx
nexus_brain/
  live_session.py
nexus_overlay/
  core_integration.py
```

# Files

## File: nexus_brain/live_session.py
```python
"""
NEXUS AI v4.0 — Native full-duplex Gemini Live audio/vision spine.

This module owns:
  * a schema-clean `LiveConnectConfig` setup frame for gemini-4-live
  * raw 16 kHz microphone streaming and persistent 24 kHz PCM playback
  * sub-50ms barge-in (queue flush + stream abort)
  * non-blocking local tool dispatch (asyncio tasks) and cancellation
  * LOCAL/private mode (immediate disconnect + no screen egress)
  * EYE screen vision (single fresh JPEG or 1 FPS watched JPEGs)

The local orchestrator/reflex path remains available as the offline fallback;
this class is only instantiated when `[live].enabled = true`.
"""

from __future__ import annotations

import asyncio
import io
import logging
import os
import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger("nexus.live")

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - SDK is bundled, but keep imports soft
    genai = None  # type: ignore[assignment]
    types = None  # type: ignore[assignment]


# Tools that must never stall the spoken turn. `google_search` is server-side
# (built-in) but is grouped here so its response is scheduled WHEN_IDLE too.
NON_BLOCKING_TOOLS = frozenset(
    {
        "open_application",
        "window_manager",
        "device_control",
        "system_monitor",
        "file_manager",
        "clipboard_manager",
        "knowledge_memory",
        "screen_vision",
        "browser_open_url",
        "google_search",
    }
)

BLOCKING_TOOLS = frozenset(
    {
        "run_system_command",
        "python_interpreter",
        "desktop_automation",
        "email_client",
        "approval_guard",
    }
)

LOCAL_FUNCTION_TOOLS = tuple(sorted((NON_BLOCKING_TOOLS | BLOCKING_TOOLS) - {"google_search"}))

TOOL_DESCRIPTIONS = {
    "open_application": "Open an installed application or URL in the default browser.",
    "window_manager": "List, focus, minimize, maximize, move, or close desktop windows.",
    "device_control": "Control local device settings such as volume, brightness, or power state.",
    "system_monitor": "Read CPU, memory, disk, process, and network status on this machine.",
    "file_manager": "Create, list, read, copy, move, or rename local files and folders.",
    "clipboard_manager": "Read or write the local clipboard.",
    "knowledge_memory": "Store or recall durable user facts and knowledge-graph entries.",
    "screen_vision": "Capture the current screen and describe what is visible.",
    "browser_open_url": "Open an HTTP/HTTPS URL in the user's default browser.",
    "run_system_command": "Run a whitelisted system command with strict validation.",
    "python_interpreter": "Execute a short sandboxed Python snippet.",
    "desktop_automation": "Click, type, scroll, or press keys on the local desktop.",
    "email_client": "Compose or send an email through the configured local client.",
    "approval_guard": "Request or resolve a human approval for a sensitive action.",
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
    vision_enabled: bool = False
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
            vision_enabled=bool(getattr(live, "vision_enabled", False)),
            api_key=key,
        )


def build_tool_declarations() -> List[Any]:
    """Return Gemini Live tool declarations (local functions + built-in search)."""
    if types is None:  # pragma: no cover
        return []
    declarations = [
        types.FunctionDeclaration(
            name=name,
            description=TOOL_DESCRIPTIONS.get(name, name.replace("_", " ").capitalize()),
            parameters_json_schema={
                "type": "object",
                "properties": {},
                "additionalProperties": True,
            },
        )
        for name in LOCAL_FUNCTION_TOOLS
    ]
    return [
        types.Tool(function_declarations=declarations),
        {"google_search": {}},
    ]


def build_live_connect_config(
    spec: LiveRuntimeConfig,
    *,
    resumption_handle: Optional[str] = None,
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
        "context_window_compression": types.ContextWindowCompressionConfig(
            sliding_window=types.SlidingWindow(target_tokens=8192)
        ),
        "session_resumption": types.SessionResumptionConfig(handle=resumption_handle),
        "tools": build_tool_declarations(),
    }

    level = (spec.thinking_level or "MINIMAL").upper()
    if level != "MINIMAL":
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=level)
    if spec.affective_dialog:
        kwargs["enable_affective_dialog"] = True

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
        self.config = config or LiveRuntimeConfig()
        self.callbacks = callbacks or LiveSessionCallbacks()

        self._client_factory = client_factory
        self._client: Optional[Any] = None
        self._session: Optional[Any] = None
        self._connect_cm: Optional[Any] = None
        self._active_model: str = self.config.model
        self._resumption_handle: Optional[str] = None

        self._running = False
        self._private_mode = False
        self._activity_active = False
        self._receive_task: Optional[asyncio.Task] = None
        self._audio_task: Optional[asyncio.Task] = None
        self._vision_task: Optional[asyncio.Task] = None
        self._tool_tasks: Dict[str, asyncio.Task] = {}

        self._audio_capture = audio_capture
        self._capture_owner = False

        # Persistent 24 kHz int16 playback path.
        self._playback_queue: "queue.Queue[Tuple[int, bytes]]" = queue.Queue(maxsize=256)
        self._playback_generation = 0
        self._queue_lock = threading.Lock()
        self._writing = False
        self._playback_thread: Optional[threading.Thread] = None
        self._playback_running = False
        self._output_stream = output_stream
        self._owns_output_stream = output_stream is None
        self._last_barge_ms = 0.0

        self._vision_watch = False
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
        self._emit("on_state", state)

    def _status(self) -> Dict[str, Any]:
        return {
            "type": "live_status",
            "enabled": self.config.enabled and not self._private_mode,
            "connected": bool(self._session),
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
        logger.warning("Gemini Live: %s", message)
        self._emit("on_error", message)

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    @property
    def connected(self) -> bool:
        return self._session is not None

    @property
    def private_mode(self) -> bool:
        return self._private_mode

    @property
    def activity_active(self) -> bool:
        return self._activity_active

    async def start(self) -> bool:
        """Connect the Live session and start audio I/O. No-op in private mode."""
        if self._private_mode or not self.config.enabled:
            self._emit_status()
            return False
        if self._session is not None:
            self._emit_status()
            return True
        if not self.config.api_key:
            self._emit_error("GEMINI_API_KEY/GOOGLE_API_KEY is not configured")
            self._emit_status()
            return False

        try:
            self._client = self._create_client()
            self._session, self._connect_cm = await self._connect_with_fallback()
        except Exception as exc:
            self._emit_error(f"Live connect failed: {exc}")
            self._emit_status()
            return False

        self._running = True
        self._start_playback_thread()
        self._ensure_output_stream()
        self._receive_task = asyncio.create_task(self._receive_loop(), name="nexus-live-receive")
        self._audio_task = asyncio.create_task(self._audio_pump_loop(), name="nexus-live-audio")
        self._emit_status()
        logger.info("Gemini Live connected (%s, voice=%s)", self._active_model, self.config.voice)
        return True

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
            config = build_live_connect_config(
                self.config, resumption_handle=self._resumption_handle
            )
            try:
                cm = self._client.aio.live.connect(model=model, config=config)
                session = await cm.__aenter__()
                self._active_model = model
                return session, cm
            except Exception as exc:
                last_error = exc
                logger.warning("Gemini Live model %s rejected: %s", model, exc)
                continue
        raise last_error or RuntimeError("No Gemini Live model available")

    async def stop(self) -> None:
        """Disconnect and release audio resources immediately."""
        self._running = False
        self.flush_playback()

        for task in (self._audio_task, self._receive_task, self._vision_task):
            if task and not task.done():
                task.cancel()
        for task in list(self._tool_tasks.values()):
            if not task.done():
                task.cancel()
        self._tool_tasks.clear()
        self._vision_watch = False

        self._receive_task = None
        self._audio_task = None
        self._vision_task = None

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

        self._stop_playback_thread()
        self._emit("on_vision_status", False)
        self._emit_status()

    async def close(self) -> None:
        await self.stop()

    # ── Inbound Gemini Live stream ─────────────────────────────────────────────

    async def _receive_loop(self) -> None:
        session = self._session
        if session is None:
            return
        try:
            async for message in session.receive():
                if not self._running:
                    break
                await self._handle_message(message)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._emit_error(f"Live receive loop stopped: {exc}")

    async def _handle_message(self, message: Any) -> None:
        if message is None:
            return

        cancellation = getattr(message, "tool_call_cancellation", None)
        if cancellation:
            await self._handle_tool_cancellation(cancellation)

        tool_call = getattr(message, "tool_call", None)
        calls = list(getattr(tool_call, "function_calls", None) or [])
        if calls:
            await self._dispatch_tool_calls(calls)

        resumption = getattr(message, "session_resumption_update", None)
        if resumption:
            handle = getattr(resumption, "new_handle", None)
            if handle:
                self._resumption_handle = handle

        content = getattr(message, "server_content", None)
        if not content:
            if getattr(message, "setup_complete", None):
                self._set_state("idle")
            return

        if getattr(content, "interrupted", False):
            self.flush_playback()
            self._set_state("idle")
            return

        self._handle_transcriptions(content)

        model_turn = getattr(content, "model_turn", None)
        for part in list(getattr(model_turn, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None) if inline else None
            if data:
                self.enqueue_audio(bytes(data))
            text = getattr(part, "text", None)
            if text:
                self._assistant_text += text

        if getattr(content, "turn_complete", False):
            self._output_turn_started = False
            self._set_state("idle")
            self._schedule_memory_extraction()

    def _handle_transcriptions(self, content: Any) -> None:
        input_tx = getattr(content, "input_transcription", None)
        interim_tx = getattr(content, "interim_input_transcription", None)
        tx = input_tx or interim_tx
        text = str(getattr(tx, "text", "") or "").strip()
        if text and text != self._last_input_transcript:
            self._last_input_transcript = text
            self._user_text = text
            self._emit("on_user_transcript", text)

        output_tx = getattr(content, "output_transcription", None)
        text = str(getattr(output_tx, "text", "") or "").strip()
        if text:
            reset = not self._output_turn_started
            self._output_turn_started = True
            self._assistant_text += text
            self._emit("on_subtitle_delta", text, reset)
            self._set_state("speaking")

    def _schedule_memory_extraction(self) -> None:
        user = self._user_text.strip()
        assistant = self._assistant_text.strip()
        self._assistant_text = ""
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
            from nexus_tools.registry import get_tool_registry

            result: Any = await get_tool_registry().execute(name, args)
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
        self._emit("on_tool_event", name, status, duration_ms)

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

    async def _audio_pump_loop(self) -> None:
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

        while self._running and self._session is not None and not self._private_mode:
            try:
                frame = await asyncio.to_thread(capture.get_frame, 0.10)
            except Exception as exc:
                logger.debug("Live mic frame error: %s", exc)
                await asyncio.sleep(0.05)
                continue
            if frame and types is not None:
                try:
                    await self._session.send_realtime_input(
                        audio=types.Blob(
                            data=bytes(frame), mime_type="audio/pcm;rate=16000"
                        )
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.debug("Live audio send failed: %s", exc)
                    break
            else:
                await asyncio.sleep(0.01)

    async def hold_activity(self, phase: str) -> None:
        """Hold-to-talk: activity_start on key down, activity_end on key up."""
        session = self._session
        if session is None or self._private_mode or types is None:
            return
        if phase == "down":
            if self._activity_active:
                return
            self.flush_playback()  # barge-in on Right Alt press
            try:
                await session.send_realtime_input(activity_start=types.ActivityStart())
            except Exception as exc:
                logger.debug("Live activity_start failed: %s", exc)
                return
            self._activity_active = True
            self._set_state("listening")
        elif phase == "up":
            if not self._activity_active:
                return
            try:
                await session.send_realtime_input(
                    activity_end=types.ActivityEnd(), audio_stream_end=True
                )
            except Exception as exc:
                logger.debug("Live activity_end failed: %s", exc)
            self._activity_active = False
            self._set_state("thinking")
        self._emit_status()

    async def toggle_activity(self) -> bool:
        """HUD click-to-talk toggle mapped onto activity start/end."""
        if not self.connected or self._private_mode:
            return False
        await self.hold_activity("up" if self._activity_active else "down")
        return self._activity_active

    # ── Playback / barge-in ────────────────────────────────────────────────────

    def _start_playback_thread(self) -> None:
        if self._playback_thread and self._playback_thread.is_alive():
            return
        self._playback_running = True
        self._playback_thread = threading.Thread(
            target=self._playback_worker,
            daemon=True,
            name="nexus-live-playback",
        )
        self._playback_thread.start()

    def _stop_playback_thread(self) -> None:
        self._playback_running = False
        thread = self._playback_thread
        if thread and thread.is_alive():
            try:
                thread.join(timeout=0.5)
            except RuntimeError:  # pragma: no cover - current thread
                pass
        self._playback_thread = None
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.stop()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass
            self._output_stream = None

    def _ensure_output_stream(self) -> None:
        if self._output_stream is not None or not self._owns_output_stream:
            return
        try:
            import numpy as np  # noqa: F401  (required by RawOutputStream.write)
            import sounddevice as sd

            self._output_stream = sd.RawOutputStream(
                samplerate=24000,
                channels=1,
                dtype="int16",
            )
            self._output_stream.start()
        except Exception as exc:
            logger.debug("Live 24 kHz output stream unavailable: %s", exc)

    def enqueue_audio(self, pcm: bytes) -> None:
        if not pcm:
            return
        data = bytes(pcm)
        if len(data) % 2:
            data = data[:-1]
        with self._queue_lock:
            generation = self._playback_generation
        self._emit("on_audio_output", data)
        try:
            self._playback_queue.put_nowait((generation, data))
        except queue.Full:
            # Drop oldest PCM chunk rather than blocking the receive loop.
            try:
                self._playback_queue.get_nowait()
            except queue.Empty:
                pass
            self._playback_queue.put_nowait((generation, data))

    def flush_playback(self) -> float:
        """Flush queued speech and abort the device stream in <50ms."""
        started = time.perf_counter()
        with self._queue_lock:
            self._playback_generation += 1
        while True:
            try:
                self._playback_queue.get_nowait()
            except queue.Empty:
                break
        stream = self._output_stream
        if stream is not None:
            try:
                stream.abort()
            except Exception:
                pass
            try:
                stream.start()
            except Exception:
                pass
        self._last_barge_ms = (time.perf_counter() - started) * 1000.0
        return self._last_barge_ms

    def is_playing(self) -> bool:
        return self._writing or not self._playback_queue.empty()

    def _playback_worker(self) -> None:
        while self._playback_running:
            try:
                generation, pcm = self._playback_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            with self._queue_lock:
                current = self._playback_generation
            if generation != current:
                continue
            stream = self._output_stream
            if stream is None:
                continue
            try:
                import numpy as np

                samples = np.frombuffer(pcm, dtype=np.int16)
                if samples.size:
                    self._writing = True
                    stream.write(samples)
            except Exception as exc:
                logger.debug("Live playback write failed: %s", exc)
            finally:
                self._writing = False

    # ── Private mode + screen vision ───────────────────────────────────────────

    async def set_private_mode(self, enabled: bool) -> Dict[str, Any]:
        """LOCAL mode: disconnect immediately and block every outbound frame."""
        enabled = bool(enabled)
        self._private_mode = enabled
        self._vision_watch = False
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
        from PIL import ImageGrab

        image = ImageGrab.grab().convert("RGB")
        image.thumbnail((1024, 1024))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=72)
        return buffer.getvalue()

    async def send_screen_frame(self, *, watch: bool = False) -> bool:
        """Send one fresh JPEG, or start/stop a 1 FPS watch stream."""
        if watch:
            return await self.set_vision_watch(True)
        return await self._send_one_screen_frame()

    async def _send_one_screen_frame(self) -> bool:
        if (
            self._private_mode
            or not self.config.vision_enabled
            or self._session is None
            or types is None
        ):
            self._emit("on_vision_status", False)
            return False
        try:
            jpeg = await asyncio.to_thread(self._capture_screen_jpeg)
            await self._session.send_realtime_input(
                media=types.Blob(data=jpeg, mime_type="image/jpeg")
            )
            self._emit("on_vision_status", self._vision_watch)
            return True
        except Exception as exc:
            logger.debug("Live screen frame failed: %s", exc)
            return False

    async def set_vision_watch(self, enabled: bool) -> bool:
        enabled = bool(enabled) and not self._private_mode and self.config.vision_enabled
        self._vision_watch = enabled
        if not enabled:
            if self._vision_task and not self._vision_task.done():
                self._vision_task.cancel()
            self._vision_task = None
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
        try:
            while self._vision_watch and self._session is not None and not self._private_mode:
                await asyncio.sleep(1.0)
                await self._send_one_screen_frame()
        except asyncio.CancelledError:
            raise

    # ── Diagnostics (used by selftest / tests) ─────────────────────────────────

    def setup_frame(self) -> Dict[str, Any]:
        """Serialized setup frame with all None fields removed."""
        config = build_live_connect_config(self.config)
        return config.model_dump(exclude_none=True) if hasattr(config, "model_dump") else {}
```

## File: frontend/src/App.tsx
```typescript
import { useEffect, useRef, useState } from 'react'
import { RingHUD } from './components/RingHUD'
import { WsClient } from './bridge/ws'
import { DEFAULT_STATES } from './config/hud.config'
import type {
  AuditActionEntry,
  ConstellationSource,
  DueItem,
  KnowledgeEntity,
  KnowledgeRelation,
  ModelInfo,
  PendingApproval,
  State,
  ToolActivity,
  UiPointerTarget,
} from './types'

declare global {
  interface Window {
    pywebview?: {
      api?: {
        minimize?: () => void
        close?: () => void
        toggle_stealth?: (enabled?: boolean) => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        get_stealth_status?: () => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
      }
    }
  }
}

export default function App() {
  const [state, setState] = useState<State>('idle')
  const [connected, setConnected] = useState(false)
  const [audioLevel, setAudioLevel] = useState(0.2)
  const [audioBins, setAudioBins] = useState<number[]>(Array(40).fill(0.1))
  const [subtitle, setSubtitle] = useState('')
  const [heard, setHeard] = useState('')
  const [statusNote, setStatusNote] = useState('')
  const [toolEvents, setToolEvents] = useState<ToolActivity[]>([])
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [paletteTab, setPaletteTab] = useState<'models' | 'actions' | 'usage'>('models')
  const [models, setModels] = useState<ModelInfo[]>([])
  const [currentModel, setCurrentModel] = useState('')
  const [actionsLog, setActionsLog] = useState<AuditActionEntry[]>([])
  const [appUsage, setAppUsage] = useState<Array<{ app?: string; seconds?: number }>>([])
  const [stealthEnabled, setStealthEnabled] = useState(false)
  const [liveAvailable, setLiveAvailable] = useState(false)
  const [liveConnected, setLiveConnected] = useState(false)
  const [privateMode, setPrivateMode] = useState(false)
  const [visionWatch, setVisionWatch] = useState(false)
  const [constellationSources, setConstellationSources] = useState<ConstellationSource[]>([])
  const [pendingApprovals, setPendingApprovals] = useState<PendingApproval[]>([])
  const [editingApprovalId, setEditingApprovalId] = useState<string | null>(null)
  const [editedPayloadText, setEditedPayloadText] = useState('')
  const [kgDrawerOpen, setKgDrawerOpen] = useState(false)
  const [kgFilter, setKgFilter] = useState('')
  const [kgEntities, setKgEntities] = useState<KnowledgeEntity[]>([])
  const [kgRelations, setKgRelations] = useState<KnowledgeRelation[]>([])
  const [dueItems, setDueItems] = useState<DueItem[]>([])
  const [uiPointer, setUiPointer] = useState<UiPointerTarget | null>(null)

  const wsRef = useRef<WsClient | null>(null)
  const pointerTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioChunksRef = useRef<Blob[]>([])

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((open) => {
          const next = !open
          if (next) {
            wsRef.current?.sendGetModels()
            wsRef.current?.sendGetActions()
            wsRef.current?.sendGetAppUsage()
          }
          return next
        })
      } else if (e.key === 'Escape') {
        setPaletteOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    const client = new WsClient({
      onOpen: () => {
        setConnected(true)
        client.sendGetModels()
        client.sendGetApprovals()
      },
      onClose: () => {
        setConnected(false)
      },
      onMessage: (data) => {
        if (data.type === 'state' && data.value) {
          const nextState = data.value as State
          setState(nextState)
          if (nextState === 'idle') {
            setConstellationSources([])
            setStatusNote((prev) =>
              prev === 'Listening…' || prev === 'Transcribing…' ? '' : prev
            )
          } else if (nextState === 'speaking') {
            setStatusNote('')
          }
        } else if (data.type === 'mic_fallback') {
          setStatusNote(
            data.reason
              ? `Using browser mic (${String(data.reason).slice(0, 60)})`
              : 'Using browser microphone…'
          )
          void startBrowserRecordingFallback()
        } else if (data.type === 'audio') {
          if (typeof data.level === 'number') setAudioLevel(data.level)
          if (Array.isArray(data.bins)) setAudioBins(data.bins)
        } else if (data.type === 'context_constellation') {
          if (Array.isArray(data.sources)) {
            setConstellationSources(data.sources.slice(0, 8))
          }
        } else if (data.type === 'approval_request' && data.action) {
          const incoming = data.action as PendingApproval
          setPendingApprovals((prev) => {
            const exists = prev.some((a) => a.id === incoming.id)
            return exists ? prev.map((a) => (a.id === incoming.id ? incoming : a)) : [...prev, incoming]
          })
        } else if (data.type === 'approval_requests' && Array.isArray(data.actions)) {
          setPendingApprovals(data.actions)
        } else if (data.type === 'approval_updated') {
          if (Array.isArray(data.pending)) {
            setPendingApprovals(data.pending)
          } else if (data.action_id) {
            setPendingApprovals((prev) => prev.filter((a) => a.id !== data.action_id))
          }
          setEditingApprovalId(null)
        } else if (data.type === 'knowledge_graph') {
          if (Array.isArray(data.entities)) setKgEntities(data.entities)
          if (Array.isArray(data.relations)) setKgRelations(data.relations)
          if (Array.isArray(data.due_items)) setDueItems(data.due_items)
        } else if (data.type === 'ui_pointer' && typeof data.x === 'number' && typeof data.y === 'number') {
          setUiPointer({
            x: data.x,
            y: data.y,
            label: data.label,
            width: data.width,
            height: data.height,
            duration_ms: data.duration_ms,
          })
          if (pointerTimerRef.current !== null) clearTimeout(pointerTimerRef.current)
          pointerTimerRef.current = setTimeout(() => setUiPointer(null), data.duration_ms ?? 5000)
        } else if (data.type === 'tool_event' && data.tool) {
          setToolEvents((prev) => {
            const idx = prev.findIndex((t) => t.tool === data.tool && t.status === 'running')
            const entry: ToolActivity = {
              tool: data.tool,
              status: data.status ?? 'running',
              duration_ms: data.duration_ms,
            }
            if (idx >= 0) {
              const copy = [...prev]
              copy[idx] = entry
              return copy.slice(-4)
            }
            return [...prev.slice(-3), entry]
          })
        } else if (data.type === 'set_stealth') {
          const target = Boolean(data.enabled)
          const api = window.pywebview?.api
          if (api?.toggle_stealth) {
            void api
              .toggle_stealth(target)
              .then((res) => {
                const applied = Boolean(res?.enabled)
                setStealthEnabled(applied)
                client.sendStealthResult({
                  supported: Boolean(res?.supported),
                  enabled: applied,
                  reason: res?.reason,
                })
              })
              .catch((err) => {
                client.sendStealthResult({
                  supported: false,
                  enabled: false,
                  reason: String(err ?? 'toggle_stealth error'),
                })
              })
          } else {
            client.sendStealthResult({
              supported: false,
              enabled: false,
              reason: 'pywebview native API unavailable',
            })
          }
        } else if (data.type === 'stealth_status') {
          if (typeof data.enabled === 'boolean' && data.applied !== false) {
            setStealthEnabled(Boolean(data.enabled))
          }
        } else if (data.type === 'live_status') {
          setLiveAvailable(Boolean(data.enabled))
          setLiveConnected(Boolean(data.connected))
          setPrivateMode(Boolean(data.private_mode))
          if (typeof data.vision_watch === 'boolean') setVisionWatch(data.vision_watch)
          if (data.private_mode) setVisionWatch(false)
        } else if (data.type === 'vision_status') {
          setVisionWatch(Boolean(data.enabled))
        } else if (data.type === 'models') {
          if (Array.isArray(data.models)) setModels(data.models)
          if (typeof data.current === 'string') setCurrentModel(data.current)
        } else if (data.type === 'actions_log') {
          if (Array.isArray(data.actions)) setActionsLog(data.actions)
        } else if (data.type === 'app_usage') {
          if (Array.isArray(data.summary)) setAppUsage(data.summary)
        } else if (data.type === 'model_changed' && data.model) {
          setCurrentModel(data.model)
        } else if (data.type === 'subtitle_delta') {
          const delta = typeof data.text === 'string' ? data.text : ''
          if (data.reset) {
            setSubtitle(delta)
            setStatusNote('')
          } else if (delta) {
            setSubtitle((prev) => prev + delta)
          }
        } else if (data.type === 'message') {
          const text = typeof data.text === 'string' ? data.text.trim() : ''
          if (!text) return
          if (data.role === 'user') {
            setHeard(text)
          } else if (data.role === 'assistant') {
            setSubtitle(text)
            setStatusNote('')
          } else {
            setStatusNote(text)
          }
        } else if (data.type === 'error' && data.message) {
          setStatusNote(String(data.message))
          setState('error')
        }
      },
    })
    wsRef.current = client
    client.connect()
    return () => {
      stopBrowserRecording()
      client.close()
    }
  }, [])

  const stopBrowserRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop()
      } catch {
        // ignore
      }
    }
    mediaRecorderRef.current = null
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop())
      mediaStreamRef.current = null
    }
  }

  const startBrowserRecordingFallback = async () => {
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        setStatusNote('Microphone API not available in this view.')
        return
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      mediaStreamRef.current = stream
      const recorder = new MediaRecorder(stream)
      mediaRecorderRef.current = recorder
      audioChunksRef.current = []

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        const reader = new FileReader()
        reader.onloadend = () => {
          const result = typeof reader.result === 'string' ? reader.result : ''
          const base64 = result.split(',')[1]
          if (base64 && wsRef.current) {
            setStatusNote('Transcribing…')
            wsRef.current.sendVoiceInput(base64, 'webm')
          }
        }
        reader.readAsDataURL(blob)
        stream.getTracks().forEach((t) => t.stop())
        mediaStreamRef.current = null
      }
      recorder.start(100)
      setStatusNote('Listening (browser mic)…')
      setState('listening')
    } catch {
      setStatusNote('Microphone access denied or unavailable.')
    }
  }

  const toggleMicOrAction = async () => {
    const client = wsRef.current
    if (!client || !client.isOpen()) {
      setStatusNote('Connecting to NEXUS core... please wait.')
      client?.connect()
      return
    }

    if (state === 'speaking') {
      client.sendStopSpeaking()
      return
    }

    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      stopBrowserRecording()
      setState('thinking')
      return
    }

    if (state === 'idle' || state === 'error') {
      setStatusNote('Listening…')
    }
    const sent = client.sendMicToggle()
    if (!sent) {
      await startBrowserRecordingFallback()
    }
  }

  const replaySubtitle = () => {
    const text = subtitle.trim()
    if (!text) {
      setStatusNote('Nothing to replay yet.')
      return
    }
    if (!wsRef.current?.sendSpeakText(text)) {
      setStatusNote('Not connected to NEXUS core yet.')
      wsRef.current?.connect()
    }
  }

  const clearSubtitle = () => {
    setSubtitle('')
    setStatusNote('')
  }

  const openPalette = () => {
    wsRef.current?.sendGetModels()
    setPaletteOpen((prev) => !prev)
  }

  const toggleKgDrawer = () => {
    setKgDrawerOpen((prev) => {
      const next = !prev
      if (next) {
        wsRef.current?.sendGetKnowledgeGraph()
        wsRef.current?.sendGetApprovals()
      }
      return next
    })
  }

  const handleTogglePrivateMode = () => {
    wsRef.current?.sendTogglePrivateMode()
  }

  const handleScreenVision = (event: { shiftKey: boolean; ctrlKey: boolean; metaKey: boolean }) => {
    // Click: one fresh JPEG. Shift/Ctrl-click: toggle 1 FPS watched vision.
    if (event.shiftKey || event.ctrlKey || event.metaKey) {
      wsRef.current?.sendScreenVision('toggle')
    } else {
      wsRef.current?.sendScreenVision('single')
    }
  }

  const handleToggleStealth = async () => {
    const next = !stealthEnabled
    try {
      const api = window.pywebview?.api
      if (api?.toggle_stealth) {
        const res = await api.toggle_stealth(next)
        const applied = Boolean(res?.enabled)
        setStealthEnabled(applied)
        wsRef.current?.sendStealthResult({
          supported: Boolean(res?.supported),
          enabled: applied,
          reason: res?.reason,
        })
        return
      }
    } catch (err) {
      wsRef.current?.sendStealthResult({
        supported: false,
        enabled: false,
        reason: String(err ?? 'toggle_stealth failed'),
      })
    }
    wsRef.current?.sendToggleStealth(next)
  }

  const handleApprovalDecision = (
    act: PendingApproval,
    decision: 'approve' | 'always_allow' | 'deny'
  ) => {
    let customPayload: Record<string, any> | undefined
    if (editingApprovalId === act.id) {
      try {
        customPayload = JSON.parse(editedPayloadText)
      } catch {
        setStatusNote('Edited payload must be valid JSON before approving.')
        return
      }
    }
    wsRef.current?.sendApprovalDecision(act.id, decision, customPayload)
    setPendingApprovals((prev) => prev.filter((item) => item.id !== act.id))
    setEditingApprovalId(null)
  }

  const handleMinimize = () => {
    window.pywebview?.api?.minimize?.()
  }

  const handleClose = () => {
    if (window.pywebview?.api?.close) {
      window.pywebview.api.close()
    } else {
      window.close()
    }
  }

  const stateColor = (DEFAULT_STATES[state] ?? DEFAULT_STATES.idle).color
  const isListening = state === 'listening'
  const isSpeaking = state === 'speaking'
  const isThinking = state === 'thinking'

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'radial-gradient(circle at 50% 30%, #09182c 0%, #050a14 75%)',
        border: '1px solid rgba(63, 211, 255, 0.25)',
        display: 'flex',
        flexDirection: 'column',
        color: '#e0f7ff',
        fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, Ubuntu, sans-serif",
        overflow: 'hidden',
      }}
    >
      {/* Top Drag & Window Controls Bar */}
      <div
        className="pywebview-drag-region"
        style={{
          height: '34px',
          flexShrink: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 10px 0 12px',
          background: 'rgba(0, 12, 24, 0.9)',
          borderBottom: '1px solid rgba(63, 211, 255, 0.16)',
          cursor: 'grab',
          userSelect: 'none',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', fontWeight: 600, letterSpacing: '1px' }}>
          <span
            style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: connected ? stateColor : '#ff5252',
              boxShadow: `0 0 8px ${connected ? stateColor : '#ff5252'}`,
            }}
          />
          <span style={{ color: '#e0f7ff' }}>NEXUS</span>
          <span style={{ fontSize: '10px', color: connected ? '#3fffb0' : '#ffab3f', fontWeight: 500 }}>
            {connected ? state.toUpperCase() : 'CONNECTING'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
          <button
            type="button"
            onClick={handleTogglePrivateMode}
            title={
              privateMode
                ? 'LOCAL private mode — Live disconnected'
                : liveConnected
                  ? 'Native Gemini Live full-duplex connected'
                  : liveAvailable
                    ? 'Native Gemini Live full-duplex — connecting…'
                    : 'Gemini Live unavailable (check API key)'
            }
            aria-label={privateMode ? 'Enable local private mode' : 'Enable Gemini Live'}
            style={{
              height: '22px',
              padding: '0 6px',
              borderRadius: '6px',
              border: privateMode
                ? '1px solid rgba(255, 171, 63, 0.65)'
                : liveConnected
                  ? '1px solid rgba(63, 255, 176, 0.65)'
                  : '1px solid rgba(63, 211, 255, 0.25)',
              background: privateMode
                ? 'rgba(90, 52, 10, 0.5)'
                : liveConnected
                  ? 'rgba(63, 255, 176, 0.16)'
                  : 'rgba(10, 24, 42, 0.85)',
              color: privateMode ? '#ffb83f' : liveConnected ? '#3fffb0' : '#8be9ff',
              boxShadow: liveConnected && !privateMode ? '0 0 8px rgba(63,255,176,0.45)' : 'none',
              cursor: 'pointer',
              fontSize: '10px',
              fontWeight: 700,
              letterSpacing: '0.5px',
            }}
          >
            {privateMode ? 'LOCAL' : 'LIVE'}
          </button>
          <button
            type="button"
            onClick={handleScreenVision}
            title="EYE: click for one fresh screen JPEG; Shift-click toggles 1 FPS watch"
            aria-label="Send screen vision frame"
            style={{
              height: '22px',
              padding: '0 6px',
              borderRadius: '6px',
              border: visionWatch
                ? '1px solid rgba(63, 255, 176, 0.8)'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: visionWatch ? 'rgba(63, 255, 176, 0.22)' : 'rgba(10, 24, 42, 0.85)',
              color: visionWatch ? '#3fffb0' : '#8be9ff',
              boxShadow: visionWatch ? '0 0 12px rgba(63,255,176,0.9)' : 'none',
              cursor: 'pointer',
              fontSize: '10px',
              fontWeight: 700,
            }}
          >
            EYE
          </button>
          <button
            type="button"
            onClick={handleToggleStealth}
            title="Toggle Screen-Share Stealth Mode (WDA_EXCLUDEFROMCAPTURE)"
            aria-label="Toggle Stealth Mode"
            style={{
              height: '22px',
              padding: '0 6px',
              borderRadius: '6px',
              border: stealthEnabled
                ? '1px solid rgba(63, 255, 176, 0.55)'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: stealthEnabled ? 'rgba(63, 255, 176, 0.16)' : 'rgba(10, 24, 42, 0.85)',
              color: stealthEnabled ? '#3fffb0' : '#8be9ff',
              cursor: 'pointer',
              fontSize: '10px',
              fontWeight: 600,
            }}
          >
            {stealthEnabled ? 'STEALTH' : 'HIDE'}
          </button>
          <button
            type="button"
            onClick={toggleKgDrawer}
            title="Knowledge Graph Explorer & Deadlines"
            aria-label="Toggle Knowledge Graph Explorer"
            style={{
              height: '22px',
              padding: '0 6px',
              borderRadius: '6px',
              border: kgDrawerOpen
                ? '1px solid #3fd3ff'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: kgDrawerOpen ? 'rgba(63, 211, 255, 0.2)' : 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              fontSize: '10px',
              fontWeight: 600,
            }}
          >
            ✦ KG
          </button>
          <button
            type="button"
            onClick={openPalette}
            title="Command & Model Palette (Ctrl+K)"
            aria-label="Open command palette"
            style={{
              height: '22px',
              padding: '0 6px',
              borderRadius: '6px',
              border: '1px solid rgba(63, 211, 255, 0.25)',
              background: 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              fontSize: '10px',
              fontWeight: 600,
            }}
          >
            ⌘K
          </button>
          <button
            type="button"
            onClick={handleMinimize}
            title="Minimize"
            aria-label="Minimize window"
            style={{
              width: '22px',
              height: '22px',
              borderRadius: '6px',
              border: '1px solid rgba(63, 211, 255, 0.2)',
              background: 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              lineHeight: 1,
              fontSize: '13px',
            }}
          >
            −
          </button>
          <button
            type="button"
            onClick={handleClose}
            title="Close"
            aria-label="Close window"
            style={{
              width: '22px',
              height: '22px',
              borderRadius: '6px',
              border: '1px solid rgba(255, 82, 82, 0.35)',
              background: 'rgba(40, 12, 18, 0.85)',
              color: '#ffb0b0',
              cursor: 'pointer',
              lineHeight: 1,
              fontSize: '13px',
            }}
          >
            ×
          </button>
        </div>
      </div>

      {/* Interactive Ring HUD */}
      <div style={{ flex: 1, position: 'relative', minHeight: '170px', overflow: 'hidden' }}>
        <RingHUD
          state={state}
          audioLevel={audioLevel}
          audioBins={audioBins}
          onRingClick={toggleMicOrAction}
        />

        {/* Visual UI Pointer / Highlight Reticle */}
        {uiPointer && (
          <div
            style={{
              position: 'absolute',
              bottom: '8px',
              left: '10px',
              right: '10px',
              padding: '6px 10px',
              borderRadius: '10px',
              background: 'rgba(6, 20, 38, 0.92)',
              border: '1px solid rgba(63, 255, 176, 0.65)',
              boxShadow: '0 0 12px rgba(63, 255, 176, 0.25)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontSize: '11px',
              color: '#c9ffe8',
            }}
          >
            <span>
              ◎ Highlighting <strong>{uiPointer.label || 'Target'}</strong> at ({uiPointer.x}, {uiPointer.y})
            </span>
            <button
              type="button"
              onClick={() => setUiPointer(null)}
              style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '12px' }}
            >
              ×
            </button>
          </div>
        )}
      </div>

      {/* Subtitle Stage: what Nexus heard + the latest spoken reply */}
      <div className="subtitle-stage">
        <div className="subtitle-heard">
          {heard ? `You: "${heard}"` : 'Tap the ring or the mic to speak'}
        </div>
        <div className={`subtitle-box${isSpeaking ? ' subtitle-speaking' : ''}`}>
          {subtitle ||
            (isThinking
              ? 'Thinking…'
              : isListening
              ? 'Listening…'
              : 'Ask by voice — Nexus answers out loud here.')}
        </div>
        {statusNote && <div className="subtitle-status">{statusNote}</div>}
      </div>

      {/* Live Context Constellation (shown while consulting tools/memories/KG) */}
      {(isThinking || constellationSources.length > 0) && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: '5px',
            padding: '4px 10px',
            background: 'rgba(5, 14, 28, 0.95)',
            borderTop: '1px solid rgba(63, 211, 255, 0.14)',
            fontSize: '10px',
          }}
        >
          <span style={{ color: '#8be9ff', opacity: 0.75 }}>✦ Context:</span>
          {constellationSources.length === 0 ? (
            <span style={{ color: 'rgba(224,247,255,0.6)' }}>Indexing workspace & memory…</span>
          ) : (
            constellationSources.map((src, idx) => (
              <span
                key={`${src.kind}-${src.name}-${idx}`}
                style={{
                  padding: '1px 7px',
                  borderRadius: '10px',
                  background: 'rgba(63, 211, 255, 0.12)',
                  border: '1px solid rgba(63, 211, 255, 0.28)',
                  color: '#c9f6ff',
                }}
              >
                {src.kind}: {src.name}
              </span>
            ))
          )}
        </div>
      )}

      {/* Propose-Before-Write Approval Diff Cards */}
      {pendingApprovals.length > 0 && (
        <div
          className="nexus-scroll"
          style={{
            maxHeight: '165px',
            overflowY: 'auto',
            padding: '6px 10px',
            background: '#050d1a',
            borderTop: '1px solid rgba(255, 171, 63, 0.35)',
            display: 'flex',
            flexDirection: 'column',
            gap: '6px',
          }}
        >
          {pendingApprovals.map((act) => {
            const isEditing = editingApprovalId === act.id
            const canAlwaysAllow = act.tier !== 'high'
            return (
              <div
                key={act.id}
                style={{
                  padding: '8px',
                  borderRadius: '8px',
                  background: '#081629',
                  border: '1px solid rgba(255, 171, 63, 0.45)',
                  fontSize: '11px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span style={{ color: '#ffd180', fontWeight: 700 }}>
                    {act.action_type} · {act.tier.toUpperCase()}
                  </span>
                  <span style={{ color: 'rgba(224,247,255,0.55)', fontSize: '10px' }}>#{act.id}</span>
                </div>
                <div style={{ color: '#e0f7ff', marginBottom: '5px' }}>{act.description}</div>
                {isEditing ? (
                  <textarea
                    value={editedPayloadText}
                    onChange={(e) => setEditedPayloadText(e.target.value)}
                    rows={3}
                    style={{
                      width: '100%',
                      boxSizing: 'border-box',
                      borderRadius: '6px',
                      border: '1px solid rgba(63, 211, 255, 0.35)',
                      background: '#040a14',
                      color: '#c9f6ff',
                      fontFamily: 'monospace',
                      fontSize: '10px',
                      padding: '4px',
                      marginBottom: '6px',
                    }}
                  />
                ) : (
                  <pre
                    style={{
                      margin: '0 0 6px',
                      padding: '4px 6px',
                      borderRadius: '6px',
                      background: '#040a14',
                      color: '#8be9ff',
                      fontSize: '10px',
                      maxHeight: '58px',
                      overflow: 'auto',
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    {JSON.stringify(act.payload, null, 2)}
                  </pre>
                )}
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    onClick={() => handleApprovalDecision(act, 'approve')}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: 'none',
                      background: '#3fffb0',
                      color: '#050a14',
                      fontWeight: 700,
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    Approve
                  </button>
                  {canAlwaysAllow && (
                    <button
                      type="button"
                      onClick={() => handleApprovalDecision(act, 'always_allow')}
                      style={{
                        padding: '3px 8px',
                        borderRadius: '6px',
                        border: '1px solid rgba(63, 211, 255, 0.45)',
                        background: 'rgba(63, 211, 255, 0.14)',
                        color: '#8be9ff',
                        fontSize: '10px',
                        cursor: 'pointer',
                      }}
                    >
                      Always Allow
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      if (isEditing) {
                        setEditingApprovalId(null)
                      } else {
                        setEditingApprovalId(act.id)
                        setEditedPayloadText(JSON.stringify(act.payload ?? {}, null, 2))
                      }
                    }}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                      background: '#0b1c32',
                      color: '#e0f7ff',
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    {isEditing ? 'Cancel Edit' : 'Edit Payload'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleApprovalDecision(act, 'deny')}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: '1px solid rgba(255, 82, 82, 0.45)',
                      background: 'rgba(255, 82, 82, 0.15)',
                      color: '#ffb0b0',
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    Deny
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Toggleable Knowledge Graph & Deadlines Drawer */}
      {kgDrawerOpen && (
        <div
          style={{
            maxHeight: '175px',
            display: 'flex',
            flexDirection: 'column',
            padding: '8px 10px',
            background: '#061222',
            borderTop: '1px solid rgba(63, 211, 255, 0.3)',
            gap: '6px',
          }}
        >
          <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
            <span style={{ fontSize: '11px', fontWeight: 700, color: '#8be9ff' }}>MEMORY GRAPH</span>
            <input
              value={kgFilter}
              onChange={(e) => setKgFilter(e.target.value)}
              placeholder="Filter entities or deadlines..."
              style={{
                flex: 1,
                height: '24px',
                borderRadius: '6px',
                border: '1px solid rgba(63, 211, 255, 0.25)',
                background: '#040a14',
                color: '#e0f7ff',
                fontSize: '11px',
                padding: '0 8px',
                outline: 'none',
              }}
            />
            <button
              type="button"
              onClick={() => wsRef.current?.sendGetKnowledgeGraph()}
              style={{
                height: '24px',
                padding: '0 7px',
                borderRadius: '6px',
                border: '1px solid rgba(63, 211, 255, 0.25)',
                background: '#0b1d34',
                color: '#8be9ff',
                fontSize: '10px',
                cursor: 'pointer',
              }}
            >
              ↻
            </button>
          </div>
          <div className="nexus-scroll" style={{ overflowY: 'auto', fontSize: '10px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {dueItems
              .filter((d) => !kgFilter || `${d.title} ${d.due_date}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 4)
              .map((d, idx) => (
                <div
                  key={`due-${idx}`}
                  style={{
                    padding: '4px 7px',
                    borderRadius: '6px',
                    background: 'rgba(255, 171, 63, 0.12)',
                    border: '1px solid rgba(255, 171, 63, 0.28)',
                    color: '#ffd9a0',
                  }}
                >
                  DUE {d.due_date}: {d.title}
                </div>
              ))}
            {kgEntities
              .filter((en) => !kgFilter || `${en.name} ${en.type}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 10)
              .map((en) => (
                <div
                  key={en.id}
                  style={{
                    padding: '4px 7px',
                    borderRadius: '6px',
                    background: '#08182d',
                    border: '1px solid rgba(63, 211, 255, 0.14)',
                    color: '#d6f4ff',
                  }}
                >
                  <span style={{ color: '#3fffb0', fontWeight: 600 }}>{en.type}</span> · {en.name}
                </div>
              ))}
            {kgRelations
              .filter((rl) => !kgFilter || `${rl.source} ${rl.type} ${rl.target}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 8)
              .map((rl, idx) => (
                <div key={`rel-${idx}`} style={{ color: '#8be9ff', paddingLeft: '4px' }}>
                  {rl.source} —[{rl.type}]→ {rl.target}
                </div>
              ))}
            {dueItems.length === 0 && kgEntities.length === 0 && (
              <div style={{ color: 'rgba(224,247,255,0.5)' }}>No Knowledge Graph entries yet.</div>
            )}
          </div>
        </div>
      )}

      {/* Live Tool Activity Bar */}
      {toolEvents.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '6px',
            padding: '5px 10px',
            background: '#040912',
            borderTop: '1px solid rgba(63, 211, 255, 0.14)',
          }}
        >
          {toolEvents.map((t, idx) => (
            <span
              key={`${t.tool}-${idx}`}
              style={{
                fontSize: '10px',
                padding: '2px 7px',
                borderRadius: '10px',
                border: `1px solid ${
                  t.status === 'running'
                    ? 'rgba(255,171,63,0.4)'
                    : t.status === 'success'
                    ? 'rgba(63,255,176,0.35)'
                    : 'rgba(255,82,82,0.4)'
                }`,
                color:
                  t.status === 'running' ? '#ffd9a0' : t.status === 'success' ? '#3fffb0' : '#ffb0b0',
                background: 'rgba(10, 22, 38, 0.8)',
              }}
            >
              {t.status === 'running' ? '⟳ ' : t.status === 'success' ? '✓ ' : '✗ '}
              {t.tool}
              {t.duration_ms != null ? ` · ${Math.round(t.duration_ms)}ms` : ''}
            </span>
          ))}
        </div>
      )}

      {/* Centered Voice Dock */}
      <div className="voice-dock">
        <button
            type="button"
            onClick={toggleMicOrAction}
            title={
              isListening
                ? 'Listening (click to stop)'
                : isSpeaking
                ? 'Speaking (click to stop)'
                : 'Voice input (click to speak)'
            }
            aria-label="Toggle microphone"
            style={{
              width: '40px',
              height: '40px',
              flexShrink: 0,
              borderRadius: '50%',
              border: `1px solid ${
                isListening ? '#3fd3ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : 'rgba(63,211,255,0.4)'
              }`,
              background: isListening
                ? 'rgba(63, 211, 255, 0.28)'
                : isSpeaking
                ? 'rgba(63, 255, 176, 0.25)'
                : isThinking
                ? 'rgba(255, 171, 63, 0.22)'
                : 'rgba(10, 26, 46, 0.9)',
              color: isListening ? '#c9f6ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : '#3fd3ff',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              animation: isListening ? 'micPulse 1.2s ease-in-out infinite' : 'none',
            }}
          >
            {isSpeaking ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <line x1="23" y1="9" x2="17" y2="15" />
                <line x1="17" y1="9" x2="23" y2="15" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="22" />
              </svg>
            )}
          </button>

        <button
          type="button"
          className="voice-btn"
          onClick={replaySubtitle}
          title="Replay the current subtitle"
          aria-label="Replay subtitle"
        >
          🔊 Replay
        </button>
        <button
          type="button"
          className="voice-btn"
          onClick={clearSubtitle}
          title="Clear the subtitle"
          aria-label="Clear subtitle"
        >
          Clear
        </button>
      </div>

      {/* Ctrl+K Quick Command & Model Palette */}
      {paletteOpen && (
        <div
          onClick={() => setPaletteOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(2, 6, 14, 0.78)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '16px',
            zIndex: 50,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              width: '100%',
              maxWidth: '320px',
              background: '#081426',
              border: '1px solid rgba(63, 211, 255, 0.35)',
              borderRadius: '12px',
              padding: '12px',
              boxShadow: '0 12px 32px rgba(0, 0, 0, 0.6)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontSize: '12px', fontWeight: 700, color: '#8be9ff' }}>COMMAND PALETTE</span>
              <button
                type="button"
                onClick={() => setPaletteOpen(false)}
                style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '14px' }}
              >
                ×
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '10px' }}>
              <button
                type="button"
                onClick={() => {
                  setSubtitle('')
                  setStatusNote('')
                  setToolEvents([])
                  setPaletteOpen(false)
                }}
                style={{
                  textAlign: 'left',
                  padding: '6px 10px',
                  borderRadius: '8px',
                  border: '1px solid rgba(63,211,255,0.2)',
                  background: '#0c1c33',
                  color: '#e0f7ff',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                Clear subtitle & tool log
              </button>
              <button
                type="button"
                onClick={() => {
                  wsRef.current?.sendStopSpeaking()
                  setPaletteOpen(false)
                }}
                style={{
                  textAlign: 'left',
                  padding: '6px 10px',
                  borderRadius: '8px',
                  border: '1px solid rgba(63,211,255,0.2)',
                  background: '#0c1c33',
                  color: '#e0f7ff',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                Stop voice / TTS playback
              </button>
            </div>

            <div style={{ display: 'flex', gap: '4px', marginBottom: '8px' }}>
              {(['models', 'actions', 'usage'] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => {
                    setPaletteTab(tab)
                    if (tab === 'models') wsRef.current?.sendGetModels()
                    if (tab === 'actions') wsRef.current?.sendGetActions()
                    if (tab === 'usage') wsRef.current?.sendGetAppUsage()
                  }}
                  style={{
                    flex: 1,
                    padding: '4px 6px',
                    borderRadius: '6px',
                    border: paletteTab === tab ? '1px solid #3fd3ff' : '1px solid rgba(63,211,255,0.18)',
                    background: paletteTab === tab ? 'rgba(63,211,255,0.16)' : '#0a182b',
                    color: paletteTab === tab ? '#8be9ff' : 'rgba(224,247,255,0.65)',
                    cursor: 'pointer',
                    fontSize: '10px',
                    textTransform: 'uppercase',
                  }}
                >
                  {tab === 'models' ? 'Models' : tab === 'actions' ? 'Audit Log' : 'App Usage'}
                </button>
              ))}
            </div>

            {paletteTab === 'models' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {models.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No models reported.</div>
                ) : (
                  models.map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => {
                        wsRef.current?.sendSetModel(m.id)
                        setPaletteOpen(false)
                      }}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '6px 8px',
                        borderRadius: '8px',
                        border: m.id === currentModel ? '1px solid #3fffb0' : '1px solid rgba(63,211,255,0.15)',
                        background: m.id === currentModel ? 'rgba(63,255,176,0.12)' : '#0a182b',
                        color: '#e0f7ff',
                        cursor: 'pointer',
                        fontSize: '11px',
                      }}
                    >
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{m.id}</span>
                      <span style={{ fontSize: '9px', color: '#8be9ff', marginLeft: '6px' }}>{m.provider}</span>
                    </button>
                  ))
                )}
              </div>
            )}

            {paletteTab === 'actions' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {actionsLog.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No audited tool actions yet.</div>
                ) : (
                  actionsLog.slice(0, 15).map((a, idx) => {
                    const toolName = a.tool || 'unknown'
                    const tsLabel =
                      typeof a.ts === 'number'
                        ? new Date(a.ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
                        : ''
                    const rawRes = String(a.result ?? '')
                    let isErr = false
                    if (rawRes.trim().startsWith('{')) {
                      try {
                        const parsed = JSON.parse(rawRes)
                        if (parsed && typeof parsed === 'object' && parsed.success === false) isErr = true
                      } catch {
                        // keep non-JSON fallback check
                      }
                    } else if (/^(error|failed|blocked)\b/i.test(rawRes.trim())) {
                      isErr = true
                    }
                    const argsPreview = String(a.args ?? '').trim()
                    return (
                      <div
                        key={`${a.ts ?? idx}-${idx}`}
                        style={{
                          padding: '5px 8px',
                          borderRadius: '8px',
                          background: '#0a182b',
                          border: `1px solid ${isErr ? 'rgba(255,95,95,0.28)' : 'rgba(63,211,255,0.12)'}`,
                          fontSize: '10px',
                          color: '#d6f4ff',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
                          <span style={{ color: isErr ? '#ff8b8b' : '#3fffb0', fontWeight: 600 }}>{toolName}</span>
                          <span style={{ fontSize: '9px', color: 'rgba(224,247,255,0.55)' }}>
                            {isErr ? 'FAIL' : 'OK'}{tsLabel ? ` · ${tsLabel}` : ''}
                          </span>
                        </div>
                        {argsPreview && argsPreview !== '{}' && (
                          <div style={{ fontSize: '9px', color: 'rgba(224,247,255,0.68)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginTop: '2px' }}>
                            {argsPreview.slice(0, 56)}
                          </div>
                        )}
                      </div>
                    )
                  })
                )}
              </div>
            )}

            {paletteTab === 'usage' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {appUsage.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No foreground app activity recorded today.</div>
                ) : (
                  appUsage.slice(0, 12).map((u, idx) => (
                    <div
                      key={u.app ?? idx}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        padding: '5px 8px',
                        borderRadius: '8px',
                        background: '#0a182b',
                        border: '1px solid rgba(63,211,255,0.12)',
                        fontSize: '10px',
                        color: '#d6f4ff',
                      }}
                    >
                      <span>{u.app}</span>
                      <span style={{ color: '#8be9ff' }}>{Math.round((u.seconds ?? 0) / 60)}m</span>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
```

## File: nexus_overlay/core_integration.py
```python
"""
NEXUS AI v4.0 — Ring Overlay Core Integration
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Integrates the ring overlay with NEXUS core components:
- AgentOrchestrator: state transitions (idle -> thinking -> speaking)
- WakeWordDaemon: mic audio tap + listening state + voice input transcription
- AudioCapture: push-to-talk mic capture when wake word is disabled/manual
- TTSEngine: TTS audio tap + speaking state

All integration is non-blocking and follows the existing callback architecture.
"""

import asyncio
import base64
import enum as _enum
import json
import logging
import os
import tempfile
import threading
import time
from typing import Optional, Dict, Any
from functools import lru_cache

from nexus_overlay.config import get_overlay_config
from nexus_overlay.websocket_server import get_ws_server
from nexus_overlay.audio_tap import get_audio_tap_manager
from nexus_brain.events import (
    get_event_bus,
    EventType,
    AssistantTextFinal,
    UserMessage,
)

logger = logging.getLogger("nexus.overlay.integration")


class OverlayIntegration:
    """
    Central integration point for the ring overlay.

    Wires together:
    - WebSocket server (core <-> overlay)
    - Audio tap manager (mic/TTS -> FFT -> overlay)
    - Orchestrator state transitions
    - Wake word daemon + push-to-talk AudioCapture (mic tap + voice input)
    - TTS engine (speaking state + audio tap)

    All state pushes go through ws_server.send_state()/send_audio() which are
    non-blocking (thread-safe enqueue). The core ReAct loop is never blocked.
    """

    def __init__(self):
        self._config = get_overlay_config()
        self._ws_server = get_ws_server()
        self._audio_tap = get_audio_tap_manager()
        self._orchestrator = None
        self._wake_word_daemon = None
        self._tts_engine = None
        self._current_state = "idle"
        self._state_lock = threading.Lock()
        self._monitor_thread = None
        self._monitor_running = False
        self._main_loop: Optional[asyncio.AbstractEventLoop] = None
        self._chat_history: list = []
        self._thread_id: str = "overlay-main"
        self._ready_event = threading.Event()
        self._bus_subscribed = False
        self._speaking_started_at: float = 0.0
        self._mic_toggling: bool = False
        # Hold-to-speak (global hotkey)
        self._hold_thread: Optional[threading.Thread] = None
        self._hold_running = False
        self._hold_active = False
        self._hold_lock = threading.Lock()
        # Native Gemini Live full-duplex spine (LOCAL/private mode toggles here)
        self._live_session: Optional[Any] = None
        self._live_spec: Optional[Any] = None
        self._private_mode: bool = False

    def initialize(
        self, orchestrator=None, wake_word_daemon=None, tts_engine=None
    ) -> bool:
        """
        Initialize integration with core components.

        Called after components are created but before they are started.
        """
        self._orchestrator = orchestrator
        self._wake_word_daemon = wake_word_daemon
        self._tts_engine = tts_engine

        if wake_word_daemon:
            self._audio_tap.set_wake_word_daemon(wake_word_daemon)
            self._hook_wake_word_callback()

        if tts_engine:
            self._audio_tap.set_tts_engine(tts_engine)
            self._hook_tts_engine()

        # Wire orchestrator state changes to overlay
        if orchestrator:
            self._hook_orchestrator()
            if hasattr(self, "_ready_event"):
                self._ready_event.set()

        # Wire websocket callbacks (text, mic toggle, voice audio, controls)
        self._ws_server.set_input_callback(self._process_text_input)
        self._ws_server.set_mic_callback(self._handle_mic_toggle)
        self._ws_server.set_voice_input_callback(self._handle_voice_input)
        self._ws_server.set_control_callback(self._handle_control)

        # Build (but do not connect) the native full-duplex Live spine here.
        self._build_live_session()

        # Subscribe to EventBus once to broadcast clean final messages & tool status to overlay
        if not getattr(self, "_bus_subscribed", False):
            try:
                bus = get_event_bus()
                bus.subscribe(EventType.ASSISTANT_TEXT_DELTA, self._on_assistant_delta)
                bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, self._on_assistant_final)
                bus.subscribe(EventType.UI_STATE_CHANGE, self._on_ui_state_change)
                bus.subscribe(EventType.USER_MESSAGE, self._on_user_message)
                bus.subscribe(EventType.TOOL_CALL, self._on_tool_call)
                bus.subscribe(EventType.TOOL_RESULT, self._on_tool_result)
                self._bus_subscribed = True
            except Exception as e:
                logger.debug("EventBus subscription failed: %s", e)

        logger.info("Overlay integration initialized")
        return True

    def _push_live_status(self, payload: Dict[str, Any]) -> None:
        ws = self._ws_server
        if hasattr(ws, "send_live_status"):
            ws.send_live_status(payload)
        elif hasattr(ws, "_enqueue"):
            ws._enqueue(json.dumps(payload))

    def _push_vision_status(self, enabled: bool) -> None:
        ws = self._ws_server
        if hasattr(ws, "send_vision_status"):
            ws.send_vision_status(enabled)
        elif hasattr(ws, "_enqueue"):
            ws._enqueue(json.dumps({"type": "vision_status", "enabled": bool(enabled)}))

    def _build_live_session(self) -> Optional[Any]:
        """Construct the Gemini Live spine from [live] config (no network yet)."""
        try:
            from nexus_brain.live_session import (
                GeminiLiveSession,
                LiveRuntimeConfig,
                LiveSessionCallbacks,
            )
            from nexus_config.runtime_spec import load_runtime_spec

            spec = load_runtime_spec().live
            if not bool(getattr(spec, "enabled", True)):
                return None
            cfg = LiveRuntimeConfig.from_spec(spec)
            self._live_spec = spec

            def on_state(state: str) -> None:
                self.set_state(state)

            def on_user_transcript(text: str) -> None:
                self._ws_server.send_message("user", text, source="voice")

            def on_subtitle_delta(text: str, reset: bool) -> None:
                self._ws_server.send_subtitle_delta(text, reset=bool(reset))

            def on_tool_event(tool: str, status: str, duration_ms) -> None:
                self._ws_server.send_tool_event(tool, status, duration_ms)

            def on_audio_output(pcm: bytes) -> None:
                self._audio_tap.push_tts_data(pcm)

            def on_error(message: str) -> None:
                self._ws_server.send_message("system", f"Gemini Live: {message}")

            self._live_session = GeminiLiveSession(
                cfg,
                callbacks=LiveSessionCallbacks(
                    on_state=on_state,
                    on_user_transcript=on_user_transcript,
                    on_subtitle_delta=on_subtitle_delta,
                    on_tool_event=on_tool_event,
                    on_status=self._push_live_status,
                    on_vision_status=self._push_vision_status,
                    on_audio_output=on_audio_output,
                    on_error=on_error,
                ),
            )
            return self._live_session
        except Exception as exc:
            logger.debug("Gemini Live spine unavailable: %s", exc)
            return None

    def _hook_live_barge_in(self) -> None:
        """Route microphone VAD barge-in straight to the Live playback queue."""
        live = self._live_session
        if live is None:
            return
        try:
            from nexus_audio.capture import get_audio_capture

            capture = get_audio_capture()
            capture.set_barge_in_handler(
                lambda: live.flush_playback(),
                is_speaking_fn=lambda: bool(live.is_playing()),
            )
        except Exception as exc:
            logger.debug("Live barge-in hook failed: %s", exc)

    def start(self) -> bool:
        """Start all overlay services."""
        success = True

        if not self._ws_server.start():
            logger.warning("Failed to start WebSocket server")
            success = False

        if not self._audio_tap.start():
            logger.warning("Failed to start audio tap manager")
            success = False

        # Lazily hook mic capture now that the daemon thread may have started
        if self._wake_word_daemon:
            self._audio_tap.set_wake_word_daemon(self._wake_word_daemon)
            self._hook_mic_capture()

        self._monitor_running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="nexus-overlay-monitor",
        )
        self._monitor_thread.start()

        self._start_hold_to_talk_hotkey()

        if self._live_session is not None and not self._private_mode:
            self._run_coro_threadsafe(self._live_session.start())
            self._hook_live_barge_in()

        self.set_state("idle")
        logger.info("Overlay integration started")
        return success

    def stop(self) -> None:
        """Stop all overlay services."""
        self._monitor_running = False
        self._hold_running = False
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2.0)
        if self._hold_thread and self._hold_thread.is_alive():
            self._hold_thread.join(timeout=1.0)
        if self._live_session is not None:
            self._run_coro_threadsafe(self._live_session.stop())
        self._audio_tap.stop()
        self._ws_server.stop()
        logger.info("Overlay integration stopped")

    def set_state(self, state: str) -> None:
        """Set overlay state (thread-safe). Delegated to ws_server.send_state."""
        with self._state_lock:
            if state == self._current_state:
                return
            self._current_state = state
        self._ws_server.send_state(state)
        logger.debug("Overlay state: %s", state)

    def _run_coro_threadsafe(self, coro) -> None:
        """Schedule an async coroutine on the WS server loop or a daemon thread."""
        loop = getattr(self._ws_server, "_loop", None) or self._main_loop
        if loop is not None and loop.is_running():
            asyncio.run_coroutine_threadsafe(coro, loop)
            return

        def _runner():
            try:
                asyncio.run(coro)
            except Exception as e:
                logger.debug("Background coro runner error: %s", e)

        threading.Thread(target=_runner, daemon=True, name="nexus-overlay-async").start()

    def _hook_orchestrator(self) -> None:
        """Hook into orchestrator to send state updates to overlay."""
        if not self._orchestrator:
            return

        original_run = self._orchestrator.run

        async def wrapped_run(
            user_input: str,
            session_context: Optional[Dict[str, Any]] = None,
            input_type: str = "text",
        ):
            self.set_state("thinking")
            try:
                result = await original_run(
                    user_input, session_context=session_context, input_type=input_type
                )
                if self._tts_engine and self._tts_engine.is_speaking():
                    self.set_state("speaking")
                else:
                    self.set_state("idle")
                return result
            except Exception as e:
                logger.error("Orchestrator run error: %s", e)
                self.set_state("error")
                raise

        self._orchestrator.run = wrapped_run
        logger.debug("Orchestrator hooked for overlay state updates")

    def _hook_wake_word_callback(self) -> None:
        """Hook the wake-word daemon event callback to overlay state transitions."""
        if not self._wake_word_daemon:
            return

        original_callback = self._wake_word_daemon._callback

        def combined_callback(event):
            from nexus_audio.wake_word import WakeWordState

            if event.type == "wake":
                self.set_state("listening")
            elif event.type == "transcription":
                text = getattr(event, "text", "").strip()
                if text:
                    logger.info("Wake word transcription: %s", text[:80])
                    self._run_coro_threadsafe(
                        self._process_text_input(text, input_type="voice")
                    )
            elif event.type == "state_change":
                if event.state == WakeWordState.IDLE:
                    if not (self._tts_engine and self._tts_engine.is_speaking()):
                        self.set_state("idle")
                elif event.state == WakeWordState.WAKE_DETECTED:
                    self.set_state("listening")
                elif event.state == WakeWordState.TRANSCRIBING:
                    self.set_state("thinking")
                elif event.state == WakeWordState.ERROR:
                    self.set_state("error")

            if original_callback:
                try:
                    original_callback(event)
                except Exception as e:
                    logger.debug("Original wake word callback error: %s", e)

        self._wake_word_daemon.set_callback(combined_callback)
        logger.debug("Wake word callback hooked for overlay state updates")

    def _hook_mic_capture(self) -> None:
        """Hook the wake-word daemon's microphone recorder to push audio frames."""
        if not self._wake_word_daemon:
            return

        daemon = self._wake_word_daemon
        recorder = None
        for _ in range(30):
            recorder = getattr(daemon, "_recorder", None)
            if recorder is not None:
                break
            time.sleep(0.1)

        if recorder is None or not hasattr(recorder, "read"):
            logger.debug("Overlay: wake-word recorder not active, skipping PvRecorder tap")
            return

        original_read = recorder.read

        def tapped_read():
            try:
                frame = original_read()
                if frame:
                    self._audio_tap.push_mic_frame(frame)
                return frame
            except Exception as e:
                logger.debug("Overlay: mic frame tap error: %s", e)
                try:
                    return original_read()
                except Exception:
                    return None

        recorder.read = tapped_read
        logger.debug("Overlay: mic capture hooked (recorder.read wrapped)")

    def _hook_tts_engine(self) -> None:
        """Register TTS callbacks and wrap say() for speaking state."""
        if not self._tts_engine:
            return
        try:
            from nexus_audio.tts_engine import (
                set_tts_audio_tap_callback,
                set_tts_failure_callback,
            )

            set_tts_audio_tap_callback(self._tts_frame_pushed)
            set_tts_failure_callback(self._on_tts_failure)
        except Exception as e:
            logger.warning("Failed to register TTS callbacks: %s", e)

        original_say = getattr(self._tts_engine, "say", None)
        if callable(original_say) and not getattr(self._tts_engine, "_nexus_overlay_hooked", False):
            async def wrapped_say(*args, **kwargs):
                ok = await original_say(*args, **kwargs)
                if ok:
                    self._speaking_started_at = time.monotonic()
                    self.set_state("speaking")
                return ok

            self._tts_engine.say = wrapped_say

            original_begin = getattr(self._tts_engine, "begin_sentence_stream", None)
            if callable(original_begin):
                def wrapped_begin(*args, **kwargs):
                    gen_id = original_begin(*args, **kwargs)
                    if gen_id:
                        self._speaking_started_at = time.monotonic()
                    return gen_id

                self._tts_engine.begin_sentence_stream = wrapped_begin

            original_enqueue = getattr(self._tts_engine, "enqueue_sentence", None)
            if callable(original_enqueue):
                def wrapped_enqueue(*args, **kwargs):
                    ok = original_enqueue(*args, **kwargs)
                    if ok:
                        self._speaking_started_at = time.monotonic()
                        self.set_state("speaking")
                    return ok

                self._tts_engine.enqueue_sentence = wrapped_enqueue

            try:
                self._tts_engine._nexus_overlay_hooked = True
            except Exception:
                pass

        try:
            from nexus_audio.capture import get_audio_capture

            cap = get_audio_capture()
            cap.set_barge_in_handler(
                on_barge_in=self._on_vad_barge_in,
                is_speaking_fn=lambda: bool(self._tts_engine and self._tts_engine.is_speaking()),
            )
        except Exception as e:
            logger.debug("VAD barge-in registration skipped: %s", e)

    def _on_tts_failure(self, message: str) -> None:
        """Show a clear subtitle warning when every audio backend fails."""
        text = f"Voice output unavailable: {message}"
        logger.warning("TTS audio failure reported to HUD: %s", message)
        try:
            self._ws_server.send_message("system", text)
        except Exception as e:
            logger.warning("Could not broadcast TTS warning: %s", e)

    def _on_vad_barge_in(self) -> None:
        """Immediately cancel TTS and transition HUD straight to listening on speech."""
        # Our own speakers feed the mic; ignore echo right after playback starts.
        if time.monotonic() - self._speaking_started_at < 0.5:
            logger.debug("Barge-in ignored (playback just started)")
            return
        if self._tts_engine:
            barge_fn = getattr(self._tts_engine, "barge_in", None)
            if callable(barge_fn):
                barge_fn()
            else:
                stop_sync = getattr(self._tts_engine, "_stop_current", None)
                if callable(stop_sync):
                    stop_sync()
        self.set_state("listening")

    def _tts_frame_pushed(self, pcm_data: bytes) -> None:
        """Called back by the TTS engine each time an utterance's PCM is ready."""
        if pcm_data:
            self._audio_tap.push_tts_data(pcm_data)

    def _monitor_loop(self) -> None:
        """
        Keep-alive monitor & TTS speaking completion watcher.
        Transitions speaking -> idle promptly when pygame playback stops, and
        re-broadcasts current state every ~5s for reconnecting overlays.
        """
        ticks = 0
        while self._monitor_running:
            try:
                with self._state_lock:
                    cur = self._current_state
                if cur == "speaking" and self._tts_engine:
                    if not self._tts_engine.is_speaking():
                        self.set_state("idle")
                if ticks % 10 == 0:
                    self._ws_server.send_state(self._current_state)
            except Exception as e:
                logger.debug("Monitor state push error: %s", e)
            ticks += 1
            time.sleep(0.5)

    async def _handle_control(self, action: str) -> Any:
        """Handle overlay control actions (stop TTS, replay TTS, models, Live)."""
        live = getattr(self, "_live_session", None)

        if action == "stop_speaking":
            # Barge-in from the HUD must halt Live playback immediately.
            if live is not None and live.connected:
                live.flush_playback()
                self.set_state("idle")
                return None
            if self._tts_engine:
                try:
                    await self._tts_engine.stop()
                except Exception:
                    pass
            self.set_state("idle")
            return None

        if action.startswith("speak_text:"):
            text = action[len("speak_text:"):].strip()
            if text and self._tts_engine:
                try:
                    ok = await self._tts_engine.say(text)
                    if ok is False:
                        logger.warning("TTS replay did not speak (no audio backend)")
                except Exception as e:
                    logger.warning("TTS replay failed: %s", e)
            return None

        if action == "get_models":
            models = []
            try:
                import json as _json
                import urllib.request
                from nexus_config.settings import get_settings
                from nexus_brain.complexity import is_embed_only_model

                s = get_settings()
                try:
                    with urllib.request.urlopen(f"{s.OLLAMA_BASE_URL}/api/tags", timeout=1.5) as resp:
                        data = _json.loads(resp.read().decode("utf-8"))
                        for m in data.get("models", []):
                            name = m.get("name")
                            if name and not is_embed_only_model(name):
                                models.append({"id": name, "provider": "ollama"})
                except Exception:
                    pass
                for fallback, prov in (
                    (getattr(s, "GROQ_MODEL", ""), "groq"),
                    (s.OLLAMA_MODEL, "configured"),
                    (s.OLLAMA_INTENT_MODEL, "configured"),
                    (s.PLANNER_MODEL, "configured"),
                ):
                    if fallback and not is_embed_only_model(fallback) and not any(m["id"] == fallback for m in models):
                        models.append({"id": fallback, "provider": prov})
                current_active = getattr(s, "GROQ_MODEL", "") if getattr(s, "GROQ_API_KEY", "") else s.OLLAMA_MODEL
                return {"type": "models", "models": models, "current": current_active}
            except Exception:
                return {"type": "models", "models": [], "current": ""}

        if action.startswith("set_model:"):
            model = action[len("set_model:"):].strip()
            if model:
                try:
                    import os
                    os.environ["OLLAMA_MODEL"] = model
                    if self._orchestrator and getattr(self._orchestrator, "_llm_router", None):
                        router = self._orchestrator._llm_router
                        if hasattr(router, "_settings"):
                            router._settings.OLLAMA_MODEL = model
                    self._ws_server.send_message("system", f"Active local model set to: {model}")
                    return {"type": "model_changed", "model": model}
                except Exception as e:
                    logger.debug("Model switch failed: %s", e)
            return None

        if action == "get_actions":
            try:
                from nexus_tools.security_guard import recent_actions
                actions = recent_actions(limit=30)
                return {"type": "actions_log", "actions": actions}
            except Exception:
                return {"type": "actions_log", "actions": []}

        if action == "get_app_usage":
            try:
                from nexus_brain.app_tracker import get_app_tracker
                summary = get_app_tracker().summary(days=1)
                return {"type": "app_usage", "summary": summary}
            except Exception:
                return {"type": "app_usage", "summary": []}

        if action == "get_approvals":
            try:
                from dataclasses import asdict
                from nexus_brain.approval_store import get_approval_store

                pending = [asdict(a) for a in get_approval_store().list_pending()]
                return {"type": "approval_requests", "actions": pending}
            except Exception:
                return {"type": "approval_requests", "actions": []}

        if action.startswith("approval_decision:"):
            raw_json = action[len("approval_decision:") :].strip()
            try:
                from dataclasses import asdict
                from nexus_brain.approval_store import get_approval_store

                data = json.loads(raw_json) if raw_json else {}
                action_id = str(data.get("action_id") or "").strip()
                decision = str(data.get("decision") or "").strip().lower()
                edited_payload = data.get("payload")
                store = get_approval_store()
                if isinstance(edited_payload, dict) and action_id:
                    store.update_payload(action_id, edited_payload)

                if decision in ("approve", "approved", "yes", "always_allow", "always_approve"):
                    approved = True
                    remember = decision in ("always_allow", "always_approve")
                elif decision in ("deny", "denied", "no", "reject"):
                    approved = False
                    remember = False
                else:
                    return {"type": "error", "message": f"Invalid approval decision: {decision}"}

                updated = store.record_decision(action_id, approved, remember=remember)
                pending = [asdict(a) for a in store.list_pending()]
                return {
                    "type": "approval_updated",
                    "action_id": action_id,
                    "decision": decision,
                    "action": asdict(updated) if updated else None,
                    "pending": pending,
                }
            except Exception as e:
                logger.warning("approval_decision failed: %s", e)
                return {"type": "error", "message": str(e)}

        if action == "get_knowledge_graph":
            entities = []
            relations = []
            due_items = []
            try:
                from nexus_memory.knowledge_graph import get_knowledge_graph

                snap = get_knowledge_graph().snapshot(limit=40)
                entities = snap.get("entities", [])
                relations = snap.get("relations", [])
            except Exception:
                pass
            try:
                from nexus_brain.chief_of_staff import get_chief_of_staff

                due = get_chief_of_staff().get_due(days_ahead=14)
                if isinstance(due, dict):
                    due_items = (
                        list(due.get("overdue", []))
                        + list(due.get("today", []))
                        + list(due.get("upcoming", []))
                    ) or list(due.get("items", []))
                else:
                    due_items = []
            except Exception:
                pass
            return {
                "type": "knowledge_graph",
                "entities": entities,
                "relations": relations,
                "due_items": due_items,
            }

        # ── Native Live / LOCAL private mode / EYE screen vision ─────────────
        if action in ("toggle_private_mode", "set_private_mode") or action.startswith(
            "set_private_mode:"
        ):
            if live is None:
                status = {
                    "type": "live_status",
                    "enabled": False,
                    "connected": False,
                    "private_mode": True,
                    "model": "",
                    "vision_enabled": False,
                    "vision_watch": False,
                    "active": False,
                }
                self._private_mode = True
                self._push_live_status(status)
                return status
            raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
            enabled = (
                (raw in ("1", "true", "yes", "on"))
                if raw
                else (not bool(live.private_mode) if action == "toggle_private_mode" else True)
            )
            status = await live.set_private_mode(enabled)
            self._private_mode = bool(status.get("private_mode", enabled))
            self._push_live_status(status)
            self._push_vision_status(False)
            return status

        if action == "toggle_live":
            if live is None:
                return {"type": "live_status", "enabled": False, "connected": False}
            if live.private_mode:
                status = await live.set_private_mode(False)
            elif live.connected:
                await live.stop()
                status = live._status()
            else:
                await live.start()
                status = live._status()
            self._private_mode = bool(status.get("private_mode", False))
            self._push_live_status(status)
            return status

        if action == "screen_vision" or action.startswith("screen_vision:"):
            mode = action.split(":", 1)[1].strip().lower() if ":" in action else "single"
            if live is None or live.private_mode:
                self._push_vision_status(False)
                return {"type": "vision_status", "enabled": False, "reason": "private_mode"}
            if mode == "toggle":
                enabled = await live.set_vision_watch(not bool(getattr(live, "_vision_watch", False)))
            elif mode == "watch":
                enabled = await live.set_vision_watch(True)
            else:
                enabled = await live.send_screen_frame(watch=False)
            self._push_vision_status(bool(enabled))
            return {"type": "vision_status", "enabled": bool(enabled)}

        if action.startswith("toggle_stealth") or action.startswith("set_stealth"):
            raw_flag = action.split(":", 1)[1].strip().lower() if ":" in action else "true"
            enabled = raw_flag in ("1", "true", "yes", "on")
            applied = False
            try:
                from nexus_ui.webview_app import set_stealth_mode

                applied = bool(set_stealth_mode(enabled))
            except Exception:
                applied = False
            broadcast = False
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_stealth_command"):
                try:
                    broadcast = bool(ws.send_stealth_command(enabled))
                except Exception:
                    broadcast = False
            return {
                "type": "stealth_status",
                "enabled": enabled,
                "applied": applied,
                "broadcast": broadcast,
            }

        if action.startswith("stealth_result:"):
            raw_json = action[len("stealth_result:") :].strip()
            try:
                parsed = json.loads(raw_json) if raw_json else {}
            except Exception:
                parsed = {}
            supported = bool(parsed.get("supported", False))
            enabled = bool(parsed.get("enabled", False))
            reason = parsed.get("reason")
            self._stealth_status = {"supported": supported, "enabled": enabled, "reason": reason}
            return {
                "type": "stealth_status",
                "supported": supported,
                "enabled": enabled,
                "applied": bool(supported and enabled) if enabled else bool(supported),
                "reason": reason,
            }

    async def _handle_mic_toggle(self, action: str) -> None:
        """Handle mic toggle/start/stop from overlay UI."""
        if getattr(self, "_mic_toggling", False):
            return
        self._mic_toggling = True
        try:
            await self._handle_mic_toggle_inner(action)
        finally:
            self._mic_toggling = False

    def _start_hold_to_talk_hotkey(self) -> None:
        """Start a lightweight global hold-to-talk hotkey (Windows GetAsyncKeyState polling)."""
        if os.name != "nt":
            return
        try:
            from nexus_config.runtime_spec import load_runtime_spec
            spec = load_runtime_spec()
            enabled = bool(getattr(spec.tools_and_memory.audio, "hold_to_talk_enabled", True))
            hotkey = str(getattr(spec.tools_and_memory.audio, "hold_to_talk_hotkey", "right_alt") or "right_alt")
        except Exception:
            enabled, hotkey = True, "right_alt"
        if not enabled:
            logger.info("Hold-to-talk hotkey disabled by config")
            return
        if self._hold_thread and self._hold_thread.is_alive():
            return
        self._hold_running = True
        self._hold_thread = threading.Thread(
            target=self._hold_to_talk_loop,
            args=(hotkey,),
            daemon=True,
            name="nexus-hold-to-talk",
        )
        self._hold_thread.start()
        logger.info("Hold-to-talk hotkey enabled: %s", hotkey)

    @staticmethod
    def _hold_hotkey_vk(hotkey: str) -> tuple[int, int | None]:
        """Map config hotkey name to (primary_vk, modifier_vk_or_None)."""
        hk = (hotkey or "").strip().lower().replace("-", "+").replace(" ", "+")
        mapping = {
            "right_alt": (0xA5, None),  # VK_RMENU
            "alt_gr": (0xA5, None),
            "left_alt": (0xA4, None),
            "right_ctrl": (0xA3, None),
            "left_ctrl": (0xA2, None),
            "ctrl+space": (0x20, 0x11),  # VK_SPACE + VK_CONTROL
            "control+space": (0x20, 0x11),
            "right_shift": (0xA1, None),
        }
        return mapping.get(hk, (0xA5, None))  # default Right Alt

    @staticmethod
    def _is_vk_down(vk: int) -> bool:
        try:
            import ctypes
            return bool(ctypes.windll.user32.GetAsyncKeyState(int(vk)) & 0x8000)
        except Exception:
            return False

    def _hold_to_talk_loop(self, hotkey: str) -> None:
        """Poll global key state; on press start capture, on release finalize immediately."""
        primary_vk, mod_vk = self._hold_hotkey_vk(hotkey)
        was_down = False
        # Debounce / startup settle
        time.sleep(0.5)
        while self._hold_running:
            try:
                down = self._is_vk_down(primary_vk) and (self._is_vk_down(mod_vk) if mod_vk else True)
                if down and not was_down:
                    # Key down -> start hold capture
                    self._run_coro_threadsafe(self._handle_hold_to_talk("down"))
                elif (not down) and was_down:
                    # Key up -> finalize immediately (no silence wait)
                    self._run_coro_threadsafe(self._handle_hold_to_talk("up"))
                was_down = down
            except Exception as e:
                logger.debug("Hold-to-talk loop error: %s", e)
            time.sleep(0.03)

    async def _handle_hold_to_talk(self, phase: str) -> None:
        """Start/stop hold-to-talk capture (global hotkey)."""
        try:
            from nexus_audio.capture import get_audio_capture
            capture = get_audio_capture()
        except Exception as e:
            logger.debug("Hold-to-talk capture unavailable: %s", e)
            return

        live = getattr(self, "_live_session", None)
        if live is not None and live.connected and not live.private_mode:
            # Full-duplex path: signal activity to Gemini instead of running a
            # second local STT capture. The audio pump already streams mic PCM.
            if phase == "down":
                with self._hold_lock:
                    if self._hold_active:
                        return
                    self._hold_active = True
                if self._wake_word_daemon:
                    pause_fn = getattr(self._wake_word_daemon, "pause", None)
                    if callable(pause_fn):
                        try:
                            pause_fn()
                        except Exception:
                            pass
            elif phase == "up":
                with self._hold_lock:
                    if not self._hold_active:
                        return
            await live.hold_activity(phase)
            if phase == "up":
                if self._wake_word_daemon:
                    resume_fn = getattr(self._wake_word_daemon, "resume", None)
                    if callable(resume_fn):
                        try:
                            resume_fn()
                        except Exception:
                            pass
                with self._hold_lock:
                    self._hold_active = False
            return

        if phase == "down":
            with self._hold_lock:
                if self._hold_active or capture.is_capturing() or getattr(self, "_mic_toggling", False):
                    return
                self._hold_active = True

            # Barge-in: stop speaking when user presses hold key
            if self._tts_engine and self._tts_engine.is_speaking():
                try:
                    await self._tts_engine.stop()
                except Exception:
                    pass

            def _pause_wake_word() -> None:
                if self._wake_word_daemon:
                    pause_fn = getattr(self._wake_word_daemon, "pause", None)
                    if callable(pause_fn):
                        try:
                            pause_fn()
                        except Exception:
                            pass

            def _resume_wake_word() -> None:
                if self._wake_word_daemon:
                    resume_fn = getattr(self._wake_word_daemon, "resume", None)
                    if callable(resume_fn):
                        try:
                            resume_fn()
                        except Exception:
                            pass

            _pause_wake_word()
            started = await asyncio.to_thread(capture.ensure_started)
            if not started:
                _resume_wake_word()
                with self._hold_lock:
                    self._hold_active = False
                return

            def on_transcript(transcript: str) -> None:
                try:
                    cleaned = (transcript or "").strip()
                    if cleaned:
                        self.set_state("thinking")
                        self._ws_server.send_message("user", cleaned, source="voice")
                        self._run_coro_threadsafe(self._process_text_input(cleaned, input_type="voice"))
                    else:
                        self.set_state("idle")
                finally:
                    _resume_wake_word()
                    with self._hold_lock:
                        self._hold_active = False

            ok = capture.capture_once(
                callback=on_transcript,
                max_duration=30.0,
                silence_timeout=0.55,
                min_speech_duration=0.15,
                on_frame=self._audio_tap.push_mic_frame,
                on_transcribing=lambda: (self.set_state("thinking"), self._ws_server.send_message("system", "Transcribing...")),
                hold_mode=True,
            )
            if ok:
                try:
                    import winsound
                    winsound.Beep(880, 40)
                except Exception:
                    pass
                self.set_state("listening")
                self._ws_server.send_message("system", "Listening (hold)...")
            else:
                _resume_wake_word()
                with self._hold_lock:
                    self._hold_active = False
            return

        # phase == "up"
        with self._hold_lock:
            if not self._hold_active:
                return
        # Finalize immediately: no silence-timeout wait
        try:
            if capture.is_capturing():
                try:
                    import winsound
                    winsound.Beep(660, 35)
                except Exception:
                    pass
                self.set_state("thinking")
                self._ws_server.send_message("system", "Transcribing...")
                capture.stop_capture()  # triggers finalize + transcribe in capture session thread
        except Exception as e:
            logger.debug("Hold-to-talk release finalize error: %s", e)
            with self._hold_lock:
                self._hold_active = False

    async def _handle_mic_toggle_inner(self, action: str) -> None:
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected and not live.private_mode:
            # HUD click-to-talk maps onto Gemini Live activity signals.
            if action == "mic_stop":
                await live.hold_activity("up")
            else:
                await live.toggle_activity()
            self.set_state("listening" if live.activity_active else "thinking")
            return

        if self._tts_engine and self._tts_engine.is_speaking():
            await self._handle_control("stop_speaking")
            if action == "mic_stop":
                return

        # Push-to-talk always uses shared AudioCapture (adaptive calibration, AGC, VAD, Groq STT)
        try:
            from nexus_audio.capture import get_audio_capture

            capture = get_audio_capture()
        except Exception as e:
            logger.warning("AudioCapture unavailable: %s", e)
            self._ws_server.send_message(
                "system", "Microphone subsystem unavailable."
            )
            self.set_state("idle")
            return

        def _pause_wake_word() -> None:
            if self._wake_word_daemon:
                pause_fn = getattr(self._wake_word_daemon, "pause", None)
                if callable(pause_fn):
                    try:
                        pause_fn()
                    except Exception:
                        pass

        def _resume_wake_word() -> None:
            if self._wake_word_daemon:
                resume_fn = getattr(self._wake_word_daemon, "resume", None)
                if callable(resume_fn):
                    try:
                        resume_fn()
                    except Exception:
                        pass

        if capture.is_capturing() or action == "mic_stop":
            capture.stop_capture()
            _resume_wake_word()
            self.set_state("idle")
            return

        _pause_wake_word()
        started = await asyncio.to_thread(capture.ensure_started)
        if not started:
            _resume_wake_word()
            reason = getattr(capture, "last_error", None) or "Check audio device permissions."
            self._ws_server.send_message(
                "system",
                f"Could not open microphone ({reason}); switching to browser mic…",
            )
            self.set_state("error")
            if hasattr(self._ws_server, "_enqueue"):
                self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": reason}))
            return

        def on_transcribing() -> None:
            self.set_state("thinking")
            self._ws_server.send_message("system", "Transcribing…")

        def on_transcript(transcript: str) -> None:
            try:
                cleaned = (transcript or "").strip()
                if cleaned:
                    self.set_state("thinking")
                    self._ws_server.send_message("user", cleaned, source="voice")
                    self._run_coro_threadsafe(
                        self._process_text_input(cleaned, input_type="voice")
                    )
                elif getattr(capture, "last_error", None):
                    err_reason = str(capture.last_error)
                    self.set_state("error")
                    self._ws_server.send_message(
                        "system", f"Microphone error: {err_reason}"
                    )
                    if hasattr(self._ws_server, "_enqueue"):
                        self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": err_reason}))
                else:
                    self.set_state("idle")
                    self._ws_server.send_message("system", "No speech detected.")
            finally:
                _resume_wake_word()

        session_ok = capture.capture_once(
            callback=on_transcript,
            max_duration=20.0,
            silence_timeout=0.55,
            min_speech_duration=0.25,
            on_frame=self._audio_tap.push_mic_frame,
            on_transcribing=on_transcribing,
        )
        if session_ok:
            self.set_state("listening")
            self._ws_server.send_message("system", "Listening…")
        elif getattr(capture, "last_error", None):
            _resume_wake_word()
            err_reason = str(capture.last_error)
            self.set_state("error")
            if hasattr(self._ws_server, "_enqueue"):
                self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": err_reason}))
        else:
            _resume_wake_word()
            self.set_state("idle")

    async def _handle_voice_input(self, audio_b64: str, audio_fmt: str) -> str:
        """Handle base64-encoded voice audio uploaded from the browser fallback."""
        self.set_state("thinking")
        self._ws_server.send_message("system", "Transcribing…")
        try:
            raw_bytes = base64.b64decode(audio_b64)
            text = await asyncio.to_thread(
                self._transcribe_uploaded_audio, raw_bytes, audio_fmt
            )
            if text:
                self._ws_server.send_message("user", text, source="voice")
                return await self._process_text_input(text, input_type="voice")
            self._ws_server.send_message("system", "No speech detected.")
            self.set_state("idle")
            return ""
        except Exception as e:
            logger.warning("Voice input handling failed: %s", e)
            self._ws_server.send_message("system", f"Voice transcription failed: {e}")
            self.set_state("idle")
            return ""

    def _transcribe_uploaded_audio(self, raw_bytes: bytes, audio_fmt: str) -> str:
        """Transcribe uploaded audio bytes (webm/wav) via pydub + Whisper/Groq."""
        suffix = f".{audio_fmt or 'webm'}"
        tmp_in = None
        tmp_wav = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
                f.write(raw_bytes)
                tmp_in = f.name

            wav_path = tmp_in
            if suffix.lower() != ".wav":
                from pydub import AudioSegment

                seg = AudioSegment.from_file(tmp_in)
                seg = seg.set_frame_rate(16000).set_channels(1).set_sample_width(2)
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as wf:
                    tmp_wav = wf.name
                seg.export(tmp_wav, format="wav")
                wav_path = tmp_wav

            from nexus_config.settings import get_settings
            from nexus_audio.wake_word import is_whisper_hallucination, normalize_wake_transcript

            settings = get_settings()
            if settings.GROQ_API_KEY:
                try:
                    from groq import Groq

                    client = Groq(api_key=settings.GROQ_API_KEY)
                    with open(wav_path, "rb") as af:
                        resp = client.audio.transcriptions.create(
                            file=af,
                            model="whisper-large-v3-turbo",
                            language="en",
                            response_format="text",
                            temperature=0.0,
                        )
                    if resp and str(resp).strip():
                        clean_text = normalize_wake_transcript(str(resp).strip())
                        return "" if is_whisper_hallucination(clean_text) else clean_text
                except Exception as e:
                    logger.debug("Groq transcription failed, falling back: %s", e)

            from faster_whisper import WhisperModel

            model = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
            segments, _ = model.transcribe(wav_path, beam_size=1, language="en")
            clean_text = normalize_wake_transcript(" ".join(s.text for s in segments).strip())
            return "" if is_whisper_hallucination(clean_text) else clean_text
        finally:
            for p in (tmp_in, tmp_wav):
                if p and os.path.exists(p):
                    try:
                        os.unlink(p)
                    except Exception:
                        pass

    async def _process_text_input(
        self, text: str, input_type: str = "text"
    ) -> str:
        """Route transcribed or typed text through the orchestrator."""
        if not self._orchestrator:
            ready_ev = getattr(self, "_ready_event", None)
            if ready_ev is not None:
                await asyncio.to_thread(ready_ev.wait, 15.0)
        if not self._orchestrator:
            logger.error("Handoff[ws->orchestrator] failed: orchestrator not initialized after wait")
            self._ws_server.send_message(
                "system", "NEXUS core is still initializing or failed to start; please retry."
            )
            self.set_state("error")
            return ""
        if not isinstance(text, str) or not text.strip():
            logger.warning("Handoff[ws->orchestrator] rejected empty text")
            return ""
        logger.debug("Handoff[bridge->orchestrator] forwarding %d chars", len(text.strip()))
        # Barge-in: talking or typing while NEXUS is speaking interrupts TTS immediately
        if self._tts_engine and self._tts_engine.is_speaking():
            try:
                await self._tts_engine.stop()
            except Exception:
                pass
        try:
            history = getattr(self, "_chat_history", None)
            if history is None:
                history = []
                self._chat_history = history
            thread_id = getattr(self, "_thread_id", "overlay-main")
            session_ctx = {"history": list(history[-12:]), "thread_id": thread_id}
            result = await self._orchestrator.run(
                text, session_context=session_ctx, input_type=input_type
            )
            final_resp = result.get("final_response", "") if isinstance(result, dict) else ""
            if text.strip():
                history.append({"role": "user", "content": text})
            if final_resp:
                history.append({"role": "assistant", "content": final_resp})
            if len(history) > 24:
                del history[:-24]
            return final_resp
        except Exception as e:
            logger.error("Overlay: submit text to orchestrator failed: %s", e, exc_info=True)
            self._ws_server.send_message("system", f"Request failed: {e}")
            self.set_state("error")
            return ""

    async def _on_assistant_delta(self, event) -> None:
        text = str(getattr(event, "content", "") or "")
        is_first = bool(getattr(event, "is_first", False))
        if not text and not is_first:
            return
        try:
            from nexus_brain.orchestrator import contains_tool_leak

            if contains_tool_leak(text):
                return
        except Exception:
            pass
        if hasattr(self._ws_server, "send_subtitle_delta"):
            self._ws_server.send_subtitle_delta(text, reset=is_first)

    async def _on_ui_state_change(self, event) -> None:
        raw_state = getattr(event, "state", None)
        val = raw_state.value if hasattr(raw_state, "value") else str(raw_state or "").lower()
        if val == "speaking":
            self._speaking_started_at = time.monotonic()
            self.set_state("speaking")
        elif val == "thinking":
            self.set_state("thinking")
        elif val == "listening":
            self.set_state("listening")
        elif val == "error":
            self.set_state("error")
        elif val == "idle":
            if not (
                self._tts_engine
                and callable(getattr(self._tts_engine, "is_speaking", None))
                and self._tts_engine.is_speaking()
            ):
                self.set_state("idle")

    async def _on_assistant_final(self, event: AssistantTextFinal) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        cleaned = self._sanitize_for_chat(text)
        if not cleaned:
            return
        self._ws_server.send_message("assistant", cleaned)

    async def _on_user_message(self, event: UserMessage) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        source = getattr(event, "source", "text")
        self._ws_server.send_message("user", text, source=source)

    async def _on_tool_call(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            self._ws_server.send_tool_event(tool_name, "running")
            sources = [{"kind": "tool", "name": tool_name, "status": "reading"}]
            try:
                from nexus_memory.knowledge_graph import get_knowledge_graph

                kg = get_knowledge_graph()
                if kg.entity_count() > 0:
                    sources.append({"kind": "knowledge_graph", "name": f"KG ({kg.entity_count()} nodes)", "status": "active"})
            except Exception:
                pass
            self._ws_server.send_context_constellation(sources)

    async def _on_tool_result(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            status = "success" if getattr(event, "success", False) else "error"
            dur = getattr(event, "duration_ms", None)
            self._ws_server.send_tool_event(tool_name, status, duration_ms=dur)

            # Surface new pending approval cards or screen pointer highlights cleanly
            try:
                if tool_name in ("approval_guard", "email_client"):
                    from dataclasses import asdict
                    from nexus_brain.approval_store import get_approval_store

                    for act in get_approval_store().list_pending():
                        self._ws_server.send_approval_request(asdict(act))
            except Exception:
                pass

            try:
                preview = str(getattr(event, "result_preview", "") or "")
                if tool_name in ("screen_probe", "desktop_automation") and preview:
                    parsed = json.loads(preview) if preview.strip().startswith("{") else {}
                    res = parsed.get("result") if isinstance(parsed, dict) else None
                    if isinstance(res, dict) and isinstance(res.get("matches"), list) and res["matches"]:
                        m0 = res["matches"][0]
                        if "cx" in m0 and "cy" in m0:
                            self._ws_server.send_ui_pointer(
                                int(m0["cx"]),
                                int(m0["cy"]),
                                label=str(m0.get("text", "Target")),
                            )
            except Exception:
                pass

    def _sanitize_for_chat(self, text: str) -> str:
        return sanitize_for_chat(text)


def sanitize_for_chat(text: str) -> str:
    """
    Bridge-level leak elimination: delegates to canonical orchestrator sanitizer
    and runs secret redaction before emitting assistant messages to the HUD.
    """
    if not text:
        return ""
    from nexus_brain.orchestrator import sanitize_assistant_output

    cleaned = sanitize_assistant_output(text)
    if not cleaned:
        return ""
    try:
        from nexus_tools.security_guard import redact_secrets

        cleaned = redact_secrets(cleaned)
    except Exception as exc:
        logger.error("Bridge redact_secrets failed: %s", exc, exc_info=True)
    return cleaned


class OverlayState(_enum.Enum):
    """Enum of the five ring states — single source of truth for state values."""

    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    ERROR = "error"


@lru_cache(maxsize=1)
def get_overlay_integration() -> OverlayIntegration:
    """Get or create the OverlayIntegration singleton."""
    return OverlayIntegration()
```
