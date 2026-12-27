"""NEXUS AI v4.0 — Native full-duplex Gemini Live audio/vision spine."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import threading
import time
from typing import Any, Callable, Dict, Optional, Tuple

from websockets.exceptions import ConnectionClosed

from nexus_brain.live_audio import LiveAudioMixin
from nexus_brain.live_audio_output import LiveAudioOutput
from nexus_brain.live_config import (
    BLOCKING_TOOLS, LOCAL_FUNCTION_TOOLS, NON_BLOCKING_TOOLS, TOOL_DESCRIPTIONS,
    VALID_STATES, LiveRuntimeConfig, LiveSessionCallbacks, LiveToolMixin,
    _ensure_tool_schemas_loaded, _tool_json_schema, _tool_properties,
    build_live_connect_config, build_system_instruction, build_tool_declarations,
    genai, types,
)
from nexus_brain.live_vision import LiveVisionMixin

logger = logging.getLogger("nexus.live")

__all__ = [
    "BLOCKING_TOOLS", "LOCAL_FUNCTION_TOOLS", "NON_BLOCKING_TOOLS", "TOOL_DESCRIPTIONS",
    "VALID_STATES", "LiveRuntimeConfig", "LiveSessionCallbacks", "GeminiLiveSession",
    "_ensure_tool_schemas_loaded", "_tool_json_schema", "_tool_properties",
    "build_live_connect_config", "build_system_instruction", "build_tool_declarations",
    "genai", "types",
]


class GeminiLiveSession(LiveAudioMixin, LiveVisionMixin, LiveToolMixin):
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
        self._tool_call_names: Dict[str, str] = {}

        self._audio_capture = audio_capture
        self._capture_owner = False
        self._mic_frame_queue: Optional[asyncio.Queue] = None

        # Dedicated jitter-free PCM output (24 kHz int16 -> native rate float32).
        self._pcm_buf, self._buf_lock = bytearray(), threading.Lock()
        self._playback_generation, self._priming, self._turn_done, self._turn_audio_done = 0, True, False, False
        self._callback_active_audio, self._output_sample_rate, self._prebuffer_bytes = False, 24000, int(24000 * 0.08) * 2
        self._output_stream, self._owns_output_stream, self._last_barge_ms = output_stream, output_stream is None, 0.0
        self._audio_out = LiveAudioOutput(on_played_audio=lambda pcm: self._emit("on_audio_output", pcm), on_turn_finished=self._on_audio_turn_finished)
        self._vision_watch, self._vision_watch_enabled, self._eye_muted_by_user = False, False, False
        self._video_session_started_at, self._last_sent_thumbnail = None, None
        self._user_text, self._assistant_text, self._output_turn_started, self._current_user_prompt = "", "", False, ""
        self._turn_tool_history: list[Dict[str, Any]] = []
        self._task_progress: Dict[str, Any] = {"active": False, "phase": "IDLE", "step_current": 0, "step_total": 0, "current_tool": "", "label": "READY", "can_abort": False}
        self._turn_nudge_count, self._total_nudges_used, self._verifier_task, self._last_input_transcript = 0, 0, None, ""
        self._memory_tasks: set[asyncio.Task] = set()
        self._offline, self._last_mono_tick, self._last_wall_tick = False, time.monotonic(), time.time()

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
                self._resumption_handle = None
                try:
                    from nexus_brain.api_key_pool import get_api_key_pool
                    pool = get_api_key_pool()
                    slot, _ = pool.get_active_key()
                    if slot > 0 and pool.slot_count() > 1:
                        pool.mark_rate_limited(slot, is_daily=False, model=self._active_model)
                except Exception:
                    pass
                await self._handle_disconnect(reason)
                if self._running and not self._private_mode:
                    async def _delayed_reconnect() -> None:
                        await asyncio.sleep(0.5)
                        if self._running and not self._private_mode and self._session is None:
                            await self.start()

                    asyncio.create_task(_delayed_reconnect(), name="nexus-live-watchdog-reconnect")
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
            "offline": self._offline,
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
            self._offline = True
            self._activity_active = False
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
                self._emit_error("Gemini Live quota exceeded — using local/Groq fallback")
            else:
                self._emit_error(f"Live connect failed: {exc}")
            self._emit_status()
            return False

        # __aenter__ completes the SDK setup handshake before it returns.
        self._setup_ready.set()
        self._offline = False
        self._running = True
        self._video_session_started_at = time.monotonic()
        await asyncio.to_thread(self._ensure_output_stream)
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
        from nexus_brain.api_key_pool import get_api_key_pool
        key = get_api_key_pool().get_active_key()[1] or self.config.api_key
        return genai.Client(api_key=key, http_options={"api_version": "v1beta"})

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
        """Consume messages across turns until disconnect or go_away."""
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
            self._video_session_started_at = None
            for call_id, task in list(self._tool_tasks.items()):
                if not task.done():
                    task.cancel()
                tool_name = self._tool_call_names.get(call_id, "tool")
                self._emit("on_tool_event", tool_name, "cancelled", None)
            self._tool_tasks.clear()
            self._tool_call_names.clear()
            self.flush_playback()
            await self._close_session()
            self._set_state("idle")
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
            self._video_session_started_at = time.monotonic()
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
            self._verifier_task = asyncio.create_task(self._finalize_or_nudge_turn())

    async def _finalize_or_nudge_turn(self) -> None:
        from nexus_brain.completion_verifier import maybe_nudge_session_completion
        if await maybe_nudge_session_completion(self):
            return
        if self._running:
            self._mark_output_turn_complete()
            self._schedule_memory_extraction()

    def _handle_transcriptions(self, content: Any) -> bool:
        input_tx = getattr(content, "input_transcription", None)
        interim_tx = getattr(content, "interim_input_transcription", None)
        tx = input_tx or interim_tx
        text = str(getattr(tx, "text", "") or "")
        if text and text != self._last_input_transcript:
            if not self._user_text:
                from nexus_tools.loop_guard import get_loop_guard
                get_loop_guard().reset_turn()
                self._current_user_prompt = ""
                self._turn_tool_history.clear()
                self._turn_nudge_count = 0
            self._last_input_transcript = text
            if input_tx is not None:
                self._user_text += text
                self._current_user_prompt = self._user_text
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
            if len(u_clean) < 20 or os.environ.get("NEXUS_LIVE_BG_MEMORY", "0") != "1":
                return
            u_low = u_clean.lower()
            _FACT_SIGNALS = ("my ", "i am ", "i'm ", "i live", "i like", "i prefer", "remember", "call me", "work at", "study ", "my name")
            if not any(sig in u_low for sig in _FACT_SIGNALS):
                return
            now = time.monotonic()
            if now - getattr(self, "_last_memory_extract_at", 0.0) < 30.0:
                return
            self._last_memory_extract_at = now
            from nexus_memory.fact_extractor import FactExtractor
            from nexus_memory.user_profile import get_user_profile
            facts = await FactExtractor().extract_async(user, assistant)
            if facts:
                profile = get_user_profile()
                for fact in facts[:10]:
                    await asyncio.to_thread(profile.remember, fact)
        except Exception as exc:
            logger.debug("Live memory extraction skipped: %s", exc)

    async def send_text_turn(self, text: str, force_live: bool = False) -> bool:
        if not text or self._session is None:
            return False
        from nexus_brain.completion_verifier import is_compound_request
        from nexus_tools.loop_guard import get_loop_guard
        get_loop_guard().reset_turn()
        self._current_user_prompt = str(text)
        self._turn_tool_history.clear()
        self._turn_nudge_count = 0
        if not force_live and os.environ.get("NEXUS_DUAL_BRAIN", "1") != "0" and is_compound_request(str(text)):
            from nexus_brain.thinking_executor import run_thinking_turn
            self._verifier_task = asyncio.create_task(run_thinking_turn(self, str(text)))
            return True
        self._last_engine = "Live"
        try:
            await self._session.send_client_content(
                turns={"role": "user", "parts": [{"text": json.loads(json.dumps(text))}]},
                turn_complete=True,
            )
            return True
        except Exception as exc:
            logger.warning("Live text turn failed: %s", exc)
            return False
    def setup_frame(self) -> Dict[str, Any]:
        """Serialized setup frame with all None fields removed."""
        config = build_live_connect_config(self.config)
        return config.model_dump(exclude_none=True) if hasattr(config, "model_dump") else {}
