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
