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
from typing import Optional, Dict, Any, List
from functools import lru_cache

from nexus_overlay.control_handlers import OverlayControlMixin
from nexus_overlay.cockpit_mixin import OverlayCockpitMixin
from nexus_overlay.voice_input import OverlayVoiceMixin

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


class OverlayIntegration(OverlayCockpitMixin, OverlayControlMixin, OverlayVoiceMixin):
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
                self._maybe_publish_system_telemetry(ticks)
            except Exception as e:
                logger.debug("Monitor state push error: %s", e)
            ticks += 1
            time.sleep(0.5)

    async def _process_text_input(self, text: str, input_type: str = "text") -> str:
        """Route transcribed or typed text through Gemini Live (when online) or orchestrator."""
        self.on_user_turn_start()
        if not isinstance(text, str) or not text.strip():
            self.set_state("idle")
            return ""
        from nexus_brain.fast_path_router import maybe_handle_fast_path
        fp_reply = await maybe_handle_fast_path(text, ws_server=self._ws_server, state_cb=self.set_state, subtitle_cb=self._send_final_subtitle)
        if fp_reply is not None:
            return fp_reply
        live = getattr(self, "_live_session", None)
        if input_type == "text" and live is not None and not live.private_mode and live.connected and self._live_enabled():
            try:
                ok = await self._call_on_live_loop(lambda: live.send_text_turn(text))
                if ok:
                    return ""
            except Exception as exc:
                logger.debug("Live text turn failed, falling back to orchestrator: %s", exc)
        if not self._orchestrator:
            ready_ev = getattr(self, "_ready_event", None)
            if ready_ev is not None:
                await asyncio.to_thread(ready_ev.wait, 15.0)
        if not self._orchestrator:
            self._ws_server.send_message("system", "NEXUS core is still initializing or failed to start; please retry.")
            self.set_state("error")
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
                self._send_final_subtitle(final_resp)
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
        self._send_final_subtitle(cleaned)

    async def _on_user_message(self, event: UserMessage) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        source = getattr(event, "source", "text")
        self._ws_server.send_message("user", text, source=source)
    async def _on_tool_call(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            arguments = getattr(event, "arguments", {}) or {}
            action = str(arguments.get("action") or "") if isinstance(arguments, dict) else ""
            self._ws_server.send_tool_event(
                tool_name, "running", action=action, is_ui=bool(getattr(event, "is_ui", False))
            )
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
