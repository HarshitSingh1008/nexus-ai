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
import enum as _enum
import json
import logging
import threading
import time
from typing import Optional, Dict, Any
from functools import lru_cache

from nexus_overlay.control_handlers import OverlayControlMixin
from nexus_overlay.cockpit_mixin import OverlayCockpitMixin
from nexus_overlay.turn_router import OverlayTurnRouterMixin
from nexus_overlay.voice_input import OverlayVoiceMixin

from nexus_overlay.config import get_overlay_config
from nexus_overlay.websocket_server import get_ws_server
from nexus_overlay.audio_tap import get_audio_tap_manager
from nexus_brain.events import (
    get_event_bus,
    EventType,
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


class OverlayIntegration(OverlayCockpitMixin, OverlayControlMixin, OverlayTurnRouterMixin, OverlayVoiceMixin):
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
        self._hold_started_at: float = 0.0
        self._hold_lock = threading.Lock()
        # Native Gemini Live full-duplex spine (LOCAL/private mode toggles here)
        self._live_session: Optional[Any] = None
        self._live_spec: Optional[Any] = None
        self._private_mode: bool = False
        self._initialized: bool = False
        self._started: bool = False
        self._demote_timer: Optional[threading.Timer] = None
        self._demote_lock = threading.Lock()
        self._echo_cooldown_until: float = 0.0
        self._was_wake_busy: bool = False
        self._hud_sm = HudStateMachine(self._broadcast_hud_state)

    async def _broadcast_hud_state(self, payload: dict) -> None:
        self._ws_server._enqueue(json.dumps(payload))

    def initialize(
        self, orchestrator=None, wake_word_daemon=None, tts_engine=None
    ) -> bool:
        """Idempotent two-stage initialization (early UI boot, then late core attachment)."""
        self._initialized = True
        if wake_word_daemon is not None and self._wake_word_daemon is None:
            self._wake_word_daemon = wake_word_daemon
            self._audio_tap.set_wake_word_daemon(wake_word_daemon)
            self._hook_wake_word_callback()
        if tts_engine is not None and self._tts_engine is None:
            self._tts_engine = tts_engine
            self._audio_tap.set_tts_engine(tts_engine)
            self._hook_tts_engine()
        if orchestrator is not None and self._orchestrator is None:
            self._orchestrator = orchestrator
            self._hook_orchestrator()
            if hasattr(self, "_ready_event"):
                self._ready_event.set()
        if not getattr(self, "_ws_wired", False):
            self._ws_wired = True
            self._ws_server.set_input_callback(self._process_text_input)
            self._ws_server.set_mic_callback(self._handle_mic_toggle)
            self._ws_server.set_voice_input_callback(self._handle_voice_input)
            self._ws_server.set_control_callback(self._handle_control)
            if hasattr(self._ws_server, "set_live_status_provider"):
                self._ws_server.set_live_status_provider(self._current_live_status)
            if hasattr(self._ws_server, "set_system_telemetry_provider"):
                self._ws_server.set_system_telemetry_provider(self._collect_system_telemetry)
        if self._live_session is None:
            self._build_live_session()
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
        if payload.get("connected") is False:
            with self._hold_lock:
                self._hold_active = False
                self._hold_started_at = 0.0
            if self._wake_word_daemon:
                resume_fn = getattr(self._wake_word_daemon, "resume", None)
                if callable(resume_fn):
                    try:
                        resume_fn()
                    except Exception:
                        pass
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
                    on_user_transcript=self._on_live_user_transcript,
                    on_subtitle_delta=self._on_live_subtitle_delta,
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

        # Wire shared AudioCapture into wake-word daemon
        if self._wake_word_daemon:
            self._audio_tap.set_wake_word_daemon(self._wake_word_daemon)

        self._monitor_running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="nexus-overlay-monitor",
        )
        self._monitor_thread.start()

        self._start_hold_to_talk_hotkey()
        try:
            from nexus_ui.agent_cursor import get_agent_cursor
            get_agent_cursor().prewarm()
        except Exception:
            pass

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
        try:
            from nexus_overlay.phone_remote import start_if_enabled
            self._phone_remote = start_if_enabled()
        except Exception:
            self._phone_remote = None
        return success

    def stop(self) -> None:
        """Stop all overlay services."""
        if getattr(self, "_phone_remote", None) is not None:
            self._phone_remote.stop()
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
            self.cancel_demote()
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

        def _is_wake_busy() -> bool:
            live = self._live_session
            live_playing = bool(live is not None and live.is_playing())
            tts_playing = bool(self._tts_engine is not None and self._tts_engine.is_speaking())
            if live_playing or tts_playing:
                self._echo_cooldown_until = time.monotonic() + 0.6
                self._was_wake_busy = True
                return True
            if self._current_state != "idle" or self._hold_active or (
                live is not None and (live._state != "idle" or live.activity_active)
            ):
                self._was_wake_busy = True
                return True
            if time.monotonic() < getattr(self, "_echo_cooldown_until", 0.0):
                return True
            if getattr(self, "_was_wake_busy", False):
                self._was_wake_busy = False
                if hasattr(self._wake_word_daemon, "flush_buffer"):
                    self._wake_word_daemon.flush_buffer()
            return False

        if hasattr(self._wake_word_daemon, "set_busy_callback"):
            self._wake_word_daemon.set_busy_callback(_is_wake_busy)

        def combined_callback(event):
            from nexus_audio.wake_word import WakeWordState

            if event.type == "wake":
                self.set_state("listening")
            elif event.type == "transcription":
                text = getattr(event, "text", "").strip()
                if text:
                    logger.info("Wake word transcription: %s", text[:80])
                    live = getattr(self, "_live_session", None)
                    if (
                        live is not None
                        and not getattr(self, "_private_mode", False)
                        and getattr(live, "connected", False)
                    ):
                        import re

                        stripped = re.sub(
                            r"^(?:hey\s+nexus|hey\s+next\s+us|a\s+nexus|hey\s+lexus|nexus|ultron)[\s,!?.:-]*",
                            "",
                            text,
                            flags=re.IGNORECASE,
                        ).strip()
                        if stripped:
                            self._run_coro_threadsafe(live.send_text_turn(stripped))
                        else:
                            self._run_coro_threadsafe(live.hold_activity("down", auto_stop=True))
                    else:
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
