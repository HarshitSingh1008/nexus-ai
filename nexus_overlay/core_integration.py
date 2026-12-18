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
from typing import Optional, Dict, Any, List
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


class HudStateMachine:
    """Monotonic turn_id state machine for HUD ring transitions."""

    def __init__(self, broadcast_fn):
        self._state = "idle"
        self._turn_id = 0
        self._broadcast = broadcast_fn
        self._lock = asyncio.Lock()

    async def start_turn(self) -> int:
        async with self._lock:
            self._turn_id += 1
            self._state = "listening"
            await self._broadcast({"type": "state", "state": "listening", "turn_id": self._turn_id})
            return self._turn_id

    async def transition(self, state: str, turn_id: int) -> bool:
        async with self._lock:
            if turn_id != self._turn_id:
                return False
            if self._state == state:
                return True
            self._state = state
            await self._broadcast({"type": "state", "state": state, "turn_id": turn_id})
            return True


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
        self._initialized: bool = False
        self._started: bool = False
        self._demote_timer: Optional[threading.Timer] = None
        self._demote_lock = threading.Lock()
        self._hud_sm = HudStateMachine(self._broadcast_hud_state)

    async def _broadcast_hud_state(self, payload: dict) -> None:
        self._ws_server._enqueue(json.dumps(payload))

    def initialize(
        self, orchestrator=None, wake_word_daemon=None, tts_engine=None
    ) -> bool:
        """
        Initialize integration with core components.

        Called after components are created but before they are started.
        """
        if getattr(self, "_initialized", False):
            return True
        self._initialized = True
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
        if hasattr(self._ws_server, "set_live_status_provider"):
            self._ws_server.set_live_status_provider(self._current_live_status)

        # main.py initializes twice (early UI boot, then with real components).
        # Never clobber an existing/connecting Live session on the second call.
        if self._live_session is None:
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
                text = (
                    message
                    if message.startswith("Gemini Live quota exceeded")
                    else f"Gemini Live: {message}"
                )
                self._ws_server.send_message("system", text)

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
                    on_mic_frame=self._audio_tap.push_mic_frame,
                    on_error=on_error,
                ),
            )
            try:
                from nexus_tools.screen_probe import set_active_live_session
                set_active_live_session(self._live_session)
            except Exception:
                pass
            return self._live_session
        except Exception as exc:
            logger.debug("Gemini Live spine unavailable: %s", exc)
            return None

    def _current_live_status(self) -> Optional[Dict[str, Any]]:
        """Latest Live status, used to re-sync a (re)connecting HUD immediately."""
        live = getattr(self, "_live_session", None)
        if live is not None:
            try:
                return live._status()
            except Exception:
                pass
        return {
            "type": "live_status",
            "enabled": False,
            "connected": False,
            "private_mode": bool(self._private_mode),
            "model": "",
            "vision_enabled": False,
            "vision_watch": False,
            "active": False,
        }

    def _live_enabled(self) -> bool:
        """Whether the native Live spine is configured for voice turns."""
        live = getattr(self, "_live_session", None)
        if live is None:
            return False
        spec = getattr(self, "_live_spec", None)
        return bool(getattr(spec, "enabled", True))

    async def _ensure_live_for_voice(self) -> bool:
        """
        Transparently reconnect a Live socket dropped by the 120s idle timeout.

        Returns True only when Live is actually usable; the caller then falls
        back to Groq/local with a visible status note when this is False.
        """
        live = getattr(self, "_live_session", None)
        if live is None or self._private_mode or live.private_mode or not self._live_enabled():
            return False
        if live.connected:
            return True
        try:
            ok = await asyncio.wait_for(live.start(), timeout=10.0)
        except Exception as exc:
            logger.debug("Live transparent reconnect failed: %s", exc)
            ok = False
        if ok and live.connected:
            self._hook_live_barge_in()
            return True
        if not bool(getattr(live, "quota_cooldown_active", False)):
            self._ws_server.send_message("system", "Live offline — using fallback")
        return False

    def _barge_in_is_speaking(self) -> bool:
        """Only enable passive mic VAD interruption for local TTS."""
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected:
            return False
        return bool(self._tts_engine and self._tts_engine.is_speaking())

    @staticmethod
    def _filter_fallback_transcript(transcript: str) -> str:
        cleaned = (transcript or "").strip()
        if not cleaned:
            return ""
        try:
            from nexus_audio.wake_word import is_whisper_hallucination

            return "" if is_whisper_hallucination(cleaned) else cleaned
        except Exception as exc:
            logger.warning("Fallback transcript validation failed: %s", exc)
            return ""

    def _dispatch_barge_in(self) -> None:
        """Ignore passive VAD during Live; Live barge-in is always explicit."""
        live = getattr(self, "_live_session", None)
        if live is not None and live.connected:
            return
        self._on_vad_barge_in()

    def _register_barge_in_handler(self) -> None:
        """Register the one barge-in handler; never overwrite it later."""
        try:
            from nexus_audio.capture import get_audio_capture

            get_audio_capture().set_barge_in_handler(
                on_barge_in=self._dispatch_barge_in,
                is_speaking_fn=self._barge_in_is_speaking,
            )
        except Exception as exc:
            logger.debug("Unified barge-in registration skipped: %s", exc)

    def _hook_live_barge_in(self) -> None:
        """Register the VAD dispatcher; it suppresses passive interruption in Live."""
        self._register_barge_in_handler()

    def start(self) -> bool:
        """Start all overlay services."""
        if getattr(self, "_started", False):
            return True
        self._started = True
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
        try:
            from nexus_brain.task_kernel import set_task_kernel_broadcast_enabled
            set_task_kernel_broadcast_enabled(True)
        except Exception:
            pass
        return success

    def stop(self) -> None:
        """Stop all overlay services."""
        try:
            from nexus_brain.task_kernel import set_task_kernel_broadcast_enabled
            set_task_kernel_broadcast_enabled(False)
        except Exception:
            pass
        self._monitor_running = False
        self._hold_running = False
        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=2.0)
        if self._hold_thread and self._hold_thread.is_alive():
            self._hold_thread.join(timeout=1.0)
        if self._live_session is not None:
            self._run_coro_threadsafe(self._live_session.stop())
        try:
            from nexus_tools.screen_probe import set_active_live_session
            set_active_live_session(None)
        except Exception:
            pass
        self._audio_tap.stop()
        self._ws_server.stop()
        logger.info("Overlay integration stopped")

    def cancel_demote(self) -> None:
        """Cancel any pending idle demote timer."""
        lock = getattr(self, "_demote_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._demote_lock = lock
        with lock:
            timer = getattr(self, "_demote_timer", None)
            if timer is not None:
                try:
                    timer.cancel()
                except Exception:
                    pass
                self._demote_timer = None

    def summon_overlay(self) -> None:
        """Cancel pending demote and summon the overlay window without stealing focus."""
        self.cancel_demote()
        cfg = getattr(self, "_config", None)
        if cfg is not None and not getattr(cfg, "auto_summon_on_wake", True):
            return
        ws = getattr(self, "_ws_server", None)
        if ws is not None and hasattr(ws, "send_summon_command"):
            ws.send_summon_command()

    def demote_overlay(self) -> None:
        """Drop the overlay window behind active apps unless always_on_top is locked True."""
        cfg = getattr(self, "_config", None)
        if cfg is not None and getattr(cfg, "always_on_top", False):
            return
        ws = getattr(self, "_ws_server", None)
        if ws is not None and hasattr(ws, "send_demote_command"):
            ws.send_demote_command()

    def schedule_demote(self) -> None:
        """Schedule idle overlay demotion after the configured grace delay."""
        self.cancel_demote()
        cfg = getattr(self, "_config", None)
        if cfg is not None and getattr(cfg, "always_on_top", False):
            return
        delay = float(getattr(cfg, "idle_demote_delay_sec", 2.0) or 2.0) if cfg is not None else 2.0
        lock = getattr(self, "_demote_lock", None)
        if lock is None:
            lock = threading.Lock()
            self._demote_lock = lock
        with lock:
            timer = threading.Timer(max(0.0, delay), self.demote_overlay)
            timer.daemon = True
            self._demote_timer = timer
            timer.start()

    def set_state(self, state: str) -> None:
        """Set overlay state (thread-safe). Delegated to ws_server.send_state."""
        with self._state_lock:
            if state == self._current_state:
                return
            self._current_state = state
        if state in ("listening", "thinking", "processing", "speaking"):
            self.summon_overlay()
        elif state == "idle":
            self.schedule_demote()
        if self._wake_word_daemon:
            setter = getattr(self._wake_word_daemon, "set_nexus_state", None)
            if callable(setter):
                setter(state)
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
                self.summon_overlay()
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

        # Register ONE dispatcher that prefers Live playback and falls back to
        # local TTS. This must not clobber the Live barge-in hook on the second
        # initialize() call from main.py.
        self._register_barge_in_handler()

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
        Keep-alive monitor for Live PCM and local TTS playback completion.
        Re-broadcasts current state every ~5s for reconnecting overlays.
        """
        ticks = 0
        while self._monitor_running:
            try:
                with self._state_lock:
                    cur = self._current_state
                if cur == "speaking":
                    live = getattr(self, "_live_session", None)
                    live_playing = bool(live and live.is_playing())
                    tts_playing = bool(
                        self._tts_engine and self._tts_engine.is_speaking()
                    )
                    if not live_playing and not tts_playing:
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
            def _load_models() -> Dict[str, Any]:
                models = []
                try:
                    import json as _json
                    import urllib.request
                    from nexus_config.settings import get_settings
                    from nexus_brain.complexity import is_embed_only_model

                    settings = get_settings()
                    try:
                        with urllib.request.urlopen(
                            f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=1.5
                        ) as response:
                            data = _json.loads(response.read().decode("utf-8"))
                            for model in data.get("models", []):
                                name = model.get("name")
                                if name and not is_embed_only_model(name):
                                    models.append({"id": name, "provider": "ollama"})
                    except Exception:
                        pass
                    for fallback, provider in (
                        (getattr(settings, "GROQ_MODEL", ""), "groq"),
                        (settings.OLLAMA_MODEL, "configured"),
                        (settings.OLLAMA_INTENT_MODEL, "configured"),
                        (settings.PLANNER_MODEL, "configured"),
                    ):
                        if (
                            fallback
                            and not is_embed_only_model(fallback)
                            and not any(model["id"] == fallback for model in models)
                        ):
                            models.append({"id": fallback, "provider": provider})
                    current = (
                        getattr(settings, "GROQ_MODEL", "")
                        if getattr(settings, "GROQ_API_KEY", "")
                        else settings.OLLAMA_MODEL
                    )
                    return {"type": "models", "models": models, "current": current}
                except Exception:
                    return {"type": "models", "models": [], "current": ""}

            return await asyncio.to_thread(_load_models)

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
            def _load_actions() -> Dict[str, Any]:
                try:
                    from nexus_tools.security_guard import recent_actions
                    return {"type": "actions_log", "actions": recent_actions(limit=30)}
                except Exception:
                    return {"type": "actions_log", "actions": []}

            return await asyncio.to_thread(_load_actions)

        if action == "get_app_usage":
            def _load_app_usage() -> Dict[str, Any]:
                try:
                    from nexus_brain.app_tracker import get_app_tracker
                    return {"type": "app_usage", "summary": get_app_tracker().summary(days=1)}
                except Exception:
                    return {"type": "app_usage", "summary": []}

            return await asyncio.to_thread(_load_app_usage)

        if action == "get_approvals":
            def _load_approvals() -> Dict[str, Any]:
                try:
                    from dataclasses import asdict
                    from nexus_brain.action_policy import ActionRiskClassifier
                    from nexus_brain.approval_store import get_approval_store
                    from nexus_config.runtime_spec import load_runtime_spec

                    store = get_approval_store()
                    mode = "delete_only"
                    try:
                        mode = load_runtime_spec().agents.approval_mode
                    except Exception:
                        pass

                    rows = store.list_pending()
                    if mode in ("delete_only", "auto"):
                        filtered = []
                        for item in rows:
                            atype = str(getattr(item, "action_type", "") or "")
                            tname, _, act = atype.partition(":")
                            if ActionRiskClassifier.requires_approval(
                                tname, act, mode, tool_input=getattr(item, "payload", None)
                            ):
                                filtered.append(asdict(item))
                            else:
                                try:
                                    store.decide(item.id, "auto_expired_non_delete")
                                except Exception:
                                    pass
                        pending = filtered
                    else:
                        pending = [asdict(item) for item in rows]
                    return {"type": "approval_requests", "actions": pending}
                except Exception:
                    return {"type": "approval_requests", "actions": []}

            return await asyncio.to_thread(_load_approvals)

        if action.startswith("approval_decision:"):
            raw_json = action[len("approval_decision:") :].strip()
            def _record_approval() -> Dict[str, Any]:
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
                    pending = [asdict(item) for item in store.list_pending()]
                    return {
                        "type": "approval_updated",
                        "action_id": action_id,
                        "decision": decision,
                        "action": asdict(updated) if updated else None,
                        "pending": pending,
                    }
                except Exception as exc:
                    logger.warning("approval_decision failed: %s", exc)
                    return {"type": "error", "message": str(exc)}

            return await asyncio.to_thread(_record_approval)

        if action == "get_knowledge_graph":
            def _load_knowledge_graph() -> Dict[str, Any]:
                entities = []
                relations = []
                due_items = []
                try:
                    from nexus_memory.knowledge_graph import get_knowledge_graph

                    snapshot = get_knowledge_graph().snapshot(limit=40)
                    entities = snapshot.get("entities", [])
                    relations = snapshot.get("relations", [])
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
                except Exception:
                    pass
                return {
                    "type": "knowledge_graph",
                    "entities": entities,
                    "relations": relations,
                    "due_items": due_items,
                }

            return await asyncio.to_thread(_load_knowledge_graph)

        # ── Native Live / LOCAL private mode / EYE screen vision ─────────────
        if action == "get_live_status":
            status = self._current_live_status()
            self._push_live_status(status)
            return status

        if action.startswith("toggle_hands_free"):
            raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
            enabled = raw in ("1", "true", "yes", "on")
            if self._wake_word_daemon:
                if enabled:
                    resume = getattr(self._wake_word_daemon, "resume", None)
                    if callable(resume):
                        resume()
                else:
                    pause = getattr(self._wake_word_daemon, "pause", None)
                    if callable(pause):
                        pause()
            self._ws_server._enqueue(json.dumps({"type": "hands_free_status", "enabled": enabled}))
            return {"type": "hands_free_status", "enabled": enabled}

        if action == "enroll_voiceprint":
            try:
                import threading
                from nexus_audio.capture import get_audio_capture
                capture = get_audio_capture()
                if not hasattr(capture, "capture_once"):
                    return {"type": "voiceprint_status", "success": False, "error": "Audio capture unavailable"}
                captured_chunks: list[bytes] = []
                done = threading.Event()

                def _on_audio(chunk: bytes) -> None:
                    captured_chunks.append(chunk)
                    done.set()

                capture.capture_once(callback=_on_audio)
                done.wait(timeout=2.5)
                pcm = b"".join(captured_chunks)
                return {"type": "voiceprint_status", "success": bool(pcm)}
            except Exception as exc:
                return {"type": "voiceprint_status", "success": False, "error": str(exc)}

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

        if action == "get_routines":
            try:
                from nexus_memory.memory_store import get_memory_store
                rows = get_memory_store().list_routines()
            except Exception:
                rows = []
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_routines_snapshot"):
                ws.send_routines_snapshot(rows)
            return {"type": "routines_snapshot", "routines": rows}

        if action.startswith("run_routine:"):
            raw_payload = action[len("run_routine:") :].strip()
            routine_params: dict = {}
            if raw_payload.startswith("{"):
                parsed = json.loads(raw_payload)
                rname = parsed.get("name", "")
                routine_params = parsed.get("params") or {}
            else:
                rname = raw_payload
            try:
                from nexus_brain.routine_compiler import RoutineRunner
                res = await RoutineRunner().run_routine(rname, **routine_params)
            except Exception as exc:
                res = {"success": False, "error": str(exc)}
            return {"type": "routine_result", "name": rname, **res}

        if action == "get_clocks":
            try:
                from nexus_brain.six_clocks import get_six_clocks
                sc = get_six_clocks()
                summary = sc.summarize(limit=100)
                recent = sc.get_recent(limit=5)
            except Exception:
                summary, recent = {"count": 0, "zero_llm_ratio": 0.0, "verified_ratio": 0.0, "clocks": {}}, []
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_clocks_snapshot"):
                ws.send_clocks_snapshot(summary, recent)
            return {"type": "clocks_snapshot", "summary": summary, "recent": recent}

        if action.startswith("canvas_user_input:"):
            raw_json = action[len("canvas_user_input:") :].strip()
            try:
                parsed = json.loads(raw_json) if raw_json else {}
            except Exception:
                parsed = {}
            if live is not None and live.connected and hasattr(live, "send_text_turn"):
                try:
                    await live.send_text_turn(f"[Canvas User Input] {json.dumps(parsed)}")
                except Exception:
                    pass
            return {"type": "canvas_user_input_ack", "received": parsed}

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
        if phase == "down":
            self.on_user_turn_start()
        try:
            from nexus_audio.capture import get_audio_capture
            capture = get_audio_capture()
        except Exception as e:
            logger.debug("Hold-to-talk capture unavailable: %s", e)
            return

        live = getattr(self, "_live_session", None)
        if live is not None and not live.private_mode and self._live_enabled():
            # Transparently reconnect a socket dropped by idle timeout; only
            # fall through to Groq/local when the reconnect really fails.
            use_live = live.connected
            if not use_live and phase == "down":
                use_live = await self._ensure_live_for_voice()
            if not use_live or not live.connected:
                # _ensure_live_for_voice() already emitted the visible
                # "Live offline — using fallback" note; just use local STT.
                pass
            else:
                # Full-duplex path: signal activity to Gemini instead of
                # running a second local STT capture. The audio pump streams
                # mic PCM only inside this activity window.
                if phase == "down":
                    with self._hold_lock:
                        if self._hold_active:
                            return
                        self._hold_active = True

                    self.summon_overlay()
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

            self.summon_overlay()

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
                    cleaned = self._filter_fallback_transcript(transcript)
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
        self.on_user_turn_start()
        live = getattr(self, "_live_session", None)
        if live is not None and not live.private_mode and self._live_enabled():
            # HUD click-to-talk maps onto Gemini Live activity signals. A
            # dropped socket reconnects transparently before any fallback.
            if not live.connected and action != "mic_stop":
                await self._ensure_live_for_voice()
            if live.connected:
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
                cleaned = self._filter_fallback_transcript(transcript)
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
        turn_id = await self._hud_sm.start_turn()
        await self._hud_sm.transition("thinking", turn_id)
        self._ws_server.send_message("system", "Transcribing…")
        try:
            raw_bytes = base64.b64decode(audio_b64)
            text = await asyncio.to_thread(
                self._transcribe_uploaded_audio, raw_bytes, audio_fmt
            )
            text = self._filter_fallback_transcript(text)
            if text:
                self._ws_server.send_message("user", text, source="voice")
                await self._hud_sm.transition("processing", turn_id)
                return await self._process_text_input(text, input_type="voice")
            self._ws_server.send_message("system", "No speech detected.")
            return ""
        except Exception as e:
            logger.warning("Voice input handling failed: %s", e)
            self._ws_server.send_message("system", f"Voice transcription failed: {e}")
            return ""
        finally:
            await self._hud_sm.transition("idle", turn_id)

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
                            prompt="Nexus, Chrome, YouTube, VS Code, PowerShell",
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
        self.on_user_turn_start()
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
            self.set_state("idle")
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

            def _knowledge_sources() -> List[Dict[str, str]]:
                result: List[Dict[str, str]] = []
                try:
                    from nexus_memory.knowledge_graph import get_knowledge_graph

                    graph = get_knowledge_graph()
                    count = graph.entity_count()
                    if count > 0:
                        result.append(
                            {
                                "kind": "knowledge_graph",
                                "name": f"KG ({count} nodes)",
                                "status": "active",
                            }
                        )
                except Exception:
                    pass
                return result

            try:
                sources.extend(await asyncio.to_thread(_knowledge_sources))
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
                    def _pending_approvals() -> List[Dict[str, Any]]:
                        from dataclasses import asdict
                        from nexus_brain.approval_store import get_approval_store

                        return [
                            asdict(action)
                            for action in get_approval_store().list_pending()
                        ]

                    for act in await asyncio.to_thread(_pending_approvals):
                        self._ws_server.send_approval_request(act)
            except Exception:
                pass

            # Emit Approval Diff Card for DESTRUCTIVE_OR_EXTERNAL actions requiring approval
            try:
                preview = str(getattr(event, "result", "") or "")
                if preview and preview.strip().startswith("{"):
                    parsed = json.loads(preview)
                    if isinstance(parsed, dict):
                        requires_approval = parsed.get("requires_approval")
                        action_id = parsed.get("action_id")
                        risk = parsed.get("risk")
                        if requires_approval and action_id and risk == "DESTRUCTIVE_OR_EXTERNAL":
                            # Emit approval diff card with full payload for HUD
                            self._ws_server._enqueue(
                                json.dumps({
                                    "type": "approval_diff_card",
                                    "action_id": action_id,
                                    "risk": risk,
                                    "description": f"Pending approval: {tool_name}",
                                    "payload": getattr(event, "tool_args", {}),
                                    "timestamp": time.time(),
                                })
                            )
            except Exception:
                pass

            try:
                preview = str(getattr(event, "result", "") or "")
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

    def on_user_turn_start(self) -> None:
        """
        Called when an explicit user voice/text turn begins.
        Resets AutomationGuard abort event so double-Escape can be used again.
        """
        try:
            from nexus_tools.automation_guard import get_automation_guard
            get_automation_guard().reset_abort()
            logger.debug("AutomationGuard abort reset at user turn start")
        except Exception:
            pass

    def on_guard_alert(self, message: str, level: str = "warning") -> None:
        """Emit AutomationGuard status alert to HUD."""
        if hasattr(self._ws_server, "send_status_alert"):
            self._ws_server.send_status_alert(message, level)
        else:
            self._ws_server._enqueue(
                json.dumps({
                    "type": "status_alert",
                    "message": message,
                    "level": level,
                    "timestamp": time.time(),
                })
            )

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
