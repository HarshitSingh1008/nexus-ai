"""
NEXUS AI v4.0 - Ring Overlay WebSocket Server
Hardware: Intel i3 7th Gen - 12GB RAM - Ollama + Groq API

WebSocket server running in the NEXUS core process. The overlay (separate
pywebview process) connects as a client.

Message schema (core -> overlay) - intentionally minimal:
  {"type": "state", "value": "idle"|"listening"|"thinking"|"speaking"|"error"}
  {"type": "audio", "source": "mic"|"tts", "level": 0.0-1.0, "bins": [0.0-1.0, ...]}

The overlay is a passive visual surface: it only receives state + audio and
never sends control frames back, so the schema stays tiny and the core ReAct
loop is never touched by inbound traffic.

Threading model:
  * The server (bind + dispatch) runs on a dedicated daemon thread with its own
    asyncio event loop.
  * Sends from the core / ReAct thread are enqueued with
    loop.call_soon_threadsafe(...) and drained by a dispatch task on the
    server loop. This is the only safe way to touch an asyncio.Queue from a
    thread that is not its owner; a bare put_nowait from the ReAct thread can
    set a Future's result on the wrong thread ("Future attached to a different
    loop").
  * If no overlay is connected yet the frame is buffered/dropped - the core
    never blocks or crashes. On (re)connect the server re-pushes current state.
"""

import asyncio
import json
import logging
import threading
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, Optional, Set
from functools import lru_cache

from websockets.asyncio.server import serve as ws_serve
from websockets.exceptions import ConnectionClosed

from nexus_overlay.config import get_overlay_config
from nexus_tools.security_guard import redact_secrets

logger = logging.getLogger("nexus.overlay.ws")

# Single source of truth for the core->overlay "state" value. No other states
# are ever sent, keeping the wire schema minimal.
VALID_STATES = ("idle", "listening", "thinking", "speaking", "error")


@dataclass
class OverlayMessage:
    """A frame sent to the overlay. Schema: state|audio|message."""

    type: str  # "state" | "audio" | "message"
    value: Optional[str] = None  # state: idle|listening|thinking|speaking|error
    source: Optional[str] = None  # audio: mic|tts
    level: Optional[float] = None  # audio: 0.0-1.0
    bins: Optional[list] = None  # audio: list of 0.0-1.0 floats
    role: Optional[str] = None  # message: user|assistant
    text: Optional[str] = None  # message: clean final text

    def to_json(self) -> str:
        if self.type == "state":
            return json.dumps({"type": "state", "value": self.value})
        if self.type == "audio":
            return json.dumps(
                {
                    "type": "audio",
                    "source": self.source,
                    "level": self.level,
                    "bins": self.bins,
                }
            )
        if self.type == "message":
            payload = {
                "type": "message",
                "role": self.role,
                "text": self.text,
            }
            if self.source:
                payload["source"] = self.source
            return json.dumps(payload)
        return json.dumps({"type": self.type})


class OverlayWebSocketServer:
    """WebSocket server for overlay communication (runs inside the NEXUS core)."""

    # Max pending frames buffered ahead of a slow/disconnected overlay. Bounded so
    # a stuck overlay can't grow RAM unbounded on an i3.
    _QUEUE_MAXSIZE = 256

    def __init__(self):
        self._config = get_overlay_config()
        self._server = None
        self._clients: Set = set()
        self._clients_lock = threading.Lock()
        self._running = False
        self._stopped = False
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._startup_event = threading.Event()
        self._startup_error: Optional[BaseException] = None
        # Created inside the server's own event loop (see _run_server) so the
        # asyncio.Queue is always owned by the loop that drains it.
        self._send_queue: Optional[asyncio.Queue] = None
        # State debouncing (anti-flapping - never flicker < ~150ms in a state)
        self._last_state: Optional[str] = None
        self._last_state_time: float = 0.0
        # Audio frame rate limiting
        self._last_audio_send: float = 0.0
        self._audio_send_interval: float = 1.0 / 30.0  # Max 30 fps for audio frames
        self._telemetry_lock = threading.Lock()
        self._recent_tool_events: list[Dict[str, Any]] = []
        self._tools_run_count = 0
        self._mcp_calls_count = 0
        self._audio_levels = {"mic": 0.0, "speaker": 0.0}
        self._audio_levels_updated_at = 0.0
        self._subtitles_enabled = True
        # Last known state - re-pushed to a (re)connecting overlay so it never
        # lands on a stale frame.
        self._current_state: str = "idle"
        # Diagnostics callbacks (optional, for logging/debugging only)
        self._state_change_callback: Optional[Callable[[str], None]] = None
        self._audio_frame_callback: Optional[Callable[[str, float, list], None]] = None
        self._input_callback: Optional[Callable[[str], Awaitable[str]]] = None
        self._mic_callback: Optional[Callable[[str], Awaitable[None]]] = None
        self._voice_input_callback: Optional[Callable[[str, str], Awaitable[str]]] = None
        self._control_callback: Optional[Callable[[str], Awaitable[None]]] = None
        # Live status provider used to re-sync a (re)connecting HUD immediately.
        self._live_status_provider: Optional[Callable[[], Optional[Dict[str, Any]]]] = None
        self._system_telemetry_provider: Optional[Callable[[], Dict[str, Any]]] = None

    def set_live_status_provider(
        self, provider: Callable[[], Optional[Dict[str, Any]]]
    ) -> None:
        """Register a callback returning the current live_status payload."""
        self._live_status_provider = provider

    def set_system_telemetry_provider(
        self, provider: Callable[[], Dict[str, Any]]
    ) -> None:
        """Register a callback returning the current cockpit telemetry snapshot."""
        self._system_telemetry_provider = provider

    def telemetry_snapshot(self) -> Dict[str, Any]:
        """Return recent tool and audio metrics without exposing input arguments."""
        with self._telemetry_lock:
            age = time.time() - self._audio_levels_updated_at
            audio = dict(self._audio_levels) if age <= 2.0 else {"mic": 0.0, "speaker": 0.0}
            return {
                "tools_run_count": self._tools_run_count,
                "mcp_calls_count": self._mcp_calls_count,
                "recent_tools": [dict(event) for event in self._recent_tool_events[-12:]],
                "audio_rms": audio,
            }

    def set_state_callback(self, callback: Callable[[str], None]) -> None:
        self._state_change_callback = callback

    def set_audio_callback(self, callback: Callable[[str, float, list], None]) -> None:
        """Set callback for audio frames (for logging/debugging only)."""
        self._audio_frame_callback = callback

    # - Enqueue (called from the core / ReAct thread) ----------------------------

    def _enqueue(self, message: str) -> bool:
        """
        Enqueue a frame for broadcast to all connected overlays.

        Non-blocking and safe to call from any thread (including the ReAct loop
        thread). Uses call_soon_threadsafe to touch the asyncio.Queue only from
        its owning loop. Returns False if there is nowhere to enqueue yet
        (server not up / loop not running) - the message is dropped, never
        blocking the caller.
        """
        loop = self._loop
        if loop is None or not loop.is_running() or self._send_queue is None:
            return False
        queue_ref = self._send_queue

        def _put() -> None:
            try:
                queue_ref.put_nowait(message)
            except asyncio.QueueFull:
                pass  # backpressure: drop the tail frame (audio is rate-limited)

        try:
            loop.call_soon_threadsafe(_put)
            return True
        except RuntimeError:
            return False  # loop closed while scheduling

    def _normalize_state(self, state: str) -> str:
        """Validate/normalize a state value; returns '' if invalid."""
        if state not in VALID_STATES:
            logger.warning(
                "Ignoring invalid state '%s' (expected %s)", state, VALID_STATES
            )
            return ""
        return state

    def send_state(self, state: str) -> None:
        """
        Push a state change to the overlay (non-blocking, debounced).

        Debouncing: the same state is not sent twice, and a transition lasting
        less than state_debounce_ms (default 150ms) is suppressed so the ring
        never flickers between modes.
        """
        state = self._normalize_state(state)
        if not state:
            return

        now = time.time()
        # Never send the same state twice in a row.
        if state == self._last_state:
            return
        # Suppress rapid flapping below the debounce window (never drop terminal idle/error).
        if (
            state not in ("idle", "error")
            and now - self._last_state_time < self._config.state_debounce_ms / 1000.0
        ):
            return

        self._last_state = state
        self._last_state_time = now
        self._current_state = state
        self._enqueue(OverlayMessage(type="state", value=state).to_json())

        if self._state_change_callback:
            try:
                self._state_change_callback(state)
            except Exception:
                pass

    def send_message(self, role: str, text: str, source: Optional[str] = None) -> None:
        """Push a clean final message event to the overlay (enforcing bridge-level leak sanitization)."""
        role = (role or "").strip().lower()
        if role not in ("user", "assistant", "system"):
            logger.warning("Ignoring message with invalid role '%s'", role)
            return
        text = (text or "").strip()
        if role == "assistant" and text:
            try:
                from nexus_overlay.core_integration import sanitize_for_chat

                text = sanitize_for_chat(text)
            except Exception:
                pass
        if not text:
            return
        self._enqueue(
            OverlayMessage(
                type="message",
                role=role,
                text=text,
                source=source,
            ).to_json()
        )

    def send_subtitle_update(
        self,
        speaker: str,
        text: str,
        *,
        action_badge: str = "",
        is_final: bool = False,
        reset: bool = False,
    ) -> None:
        """Broadcast redacted speech text to the cockpit and native overlay."""
        if not self._subtitles_enabled:
            return
        chunk = str(text or "")
        speaker = "user" if str(speaker or "").lower() == "user" else "nexus"
        if not chunk:
            return
        try:
            from nexus_tools.security_guard import redact_secrets

            if speaker == "nexus":
                from nexus_brain.orchestrator import contains_tool_leak

                if contains_tool_leak(chunk):
                    return
            chunk = redact_secrets(chunk)
        except Exception as exc:
            logger.warning("Subtitle redaction unavailable; dropping subtitle: %s", exc)
            return
        payload = {
            "type": "subtitle_update",
            "speaker": speaker,
            "text": chunk[:1000],
            "action_badge": str(action_badge or "")[:20],
            "is_final": bool(is_final),
            "reset": bool(reset),
            "timestamp": time.time(),
        }
        self._enqueue(json.dumps(payload, ensure_ascii=False))
        try:
            from nexus_ui.agent_cursor import get_agent_cursor

            get_agent_cursor().set_subtitle(
                speaker,
                chunk,
                action_badge=action_badge,
                is_final=is_final,
                reset=reset,
            )
        except Exception as exc:
            logger.warning("Native subtitle overlay update failed: %s", exc)

    def set_subtitles_enabled(self, enabled: bool) -> None:
        self._subtitles_enabled = bool(enabled)
        if not self._subtitles_enabled:
            try:
                from nexus_ui.agent_cursor import get_agent_cursor

                get_agent_cursor().clear_subtitle()
            except Exception as exc:
                logger.warning("Native subtitle overlay clear failed: %s", exc)

    def send_subtitle_delta(self, text: str, *, reset: bool = False) -> None:
        """Compatibility wrapper for incremental assistant speech callbacks."""
        self.send_subtitle_update("nexus", text, reset=reset)

    def send_approval_request(self, action: Dict[str, Any]) -> None:
        """Emit an interactive approval card request over the WebSocket bridge."""
        if not action:
            return
        self._enqueue(
            json.dumps(
                {
                    "type": "approval_request",
                    "action": action,
                    "timestamp": time.time(),
                }
            )
        )

    def send_context_constellation(self, sources: list, query: str = "") -> None:
        """Emit live memory/tool/KG constellation sources currently being consulted."""
        self._enqueue(
            json.dumps(
                {
                    "type": "context_constellation",
                    "sources": list(sources or [])[:12],
                    "query": query,
                    "timestamp": time.time(),
                }
            )
        )

    def send_ui_pointer(
        self,
        x: int,
        y: int,
        label: str = "",
        width: int = 0,
        height: int = 0,
        duration_ms: int = 4000,
    ) -> None:
        """Emit an on-screen visual pointer/highlight ring target."""
        self._enqueue(
            json.dumps(
                {
                    "type": "ui_pointer",
                    "x": int(x),
                    "y": int(y),
                    "label": str(label or ""),
                    "width": int(width),
                    "height": int(height),
                    "duration_ms": int(duration_ms),
                    "timestamp": time.time(),
                }
            )
        )

    def send_stealth_command(self, enabled: bool) -> bool:
        """Broadcast a cross-process stealth command (`set_stealth`) to the pywebview frontend."""
        return self._enqueue(
            json.dumps({"type": "set_stealth", "enabled": bool(enabled), "timestamp": time.time()})
        )

    def send_summon_command(self) -> bool:
        """Broadcast a cross-process summon command (`summon_overlay`) to the pywebview frontend."""
        return self._enqueue(
            json.dumps({"type": "summon_overlay", "timestamp": time.time()})
        )

    def send_demote_command(self) -> bool:
        """Broadcast a cross-process demote command (`demote_overlay`) to the pywebview frontend."""
        return self._enqueue(
            json.dumps({"type": "demote_overlay", "timestamp": time.time()})
        )

    def send_live_status(self, status: Dict[str, Any]) -> None:
        """Push native Live/LOCAL mode status to the HUD (non-blocking)."""
        payload = dict(status or {})
        payload.setdefault("type", "live_status")
        self._enqueue(json.dumps(payload))

    def send_vision_status(self, enabled: bool) -> None:
        """Push EYE screen-vision state so the HUD can glow the indicator."""
        self._enqueue(
            json.dumps(
                {
                    "type": "vision_status",
                    "enabled": bool(enabled),
                    "timestamp": time.time(),
                }
            )
        )

    def send_tool_event(
        self,
        tool: str,
        status: str,
        duration_ms: Optional[float] = None,
        *,
        action: str = "",
        is_ui: bool = False,
    ) -> None:
        """Push a compact tool execution status event to the overlay (non-blocking)."""
        if not tool:
            return
        now = time.time()
        safe_action = redact_secrets(str(action or ""))[:64]
        tool_name = str(tool).lower()
        if status == "running" and (
            is_ui
            or tool_name == "desktop_automation"
            or tool_name == "web_tools"
            and str(action or "").lower() in ("browser_ghost", "launch_debug_browser")
        ):
            self.send_minimize_command()
        event = {
            "name": str(tool)[:80],
            "action": safe_action,
            "duration_ms": round(float(duration_ms), 1) if duration_ms is not None else None,
            "status": str(status)[:24],
            "ts": now,
        }
        with self._telemetry_lock:
            if status == "running":
                self._tools_run_count += 1
                if "mcp" in str(tool).lower():
                    self._mcp_calls_count += 1
                self._recent_tool_events.append(event)
                self._recent_tool_events = self._recent_tool_events[-12:]
            else:
                running_index = next(
                    (
                        index for index in range(len(self._recent_tool_events) - 1, -1, -1)
                        if self._recent_tool_events[index]["name"] == str(tool)
                        and self._recent_tool_events[index]["status"] == "running"
                    ),
                    None,
                )
                if running_index is None:
                    self._recent_tool_events.append(event)
                    self._recent_tool_events = self._recent_tool_events[-12:]
                else:
                    prior = self._recent_tool_events[running_index]
                    self._recent_tool_events[running_index] = {
                        **prior,
                        "duration_ms": event["duration_ms"],
                        "status": event["status"],
                        "ts": now,
                    }
        payload = {"type": "tool_event", "tool": tool, "status": status}
        if safe_action:
            payload["action"] = safe_action
        if duration_ms is not None:
            payload["duration_ms"] = round(float(duration_ms), 1)
        self._enqueue(json.dumps(payload))

    def send_minimize_command(self) -> bool:
        """Ask the webview process to get out of the way before desktop automation."""
        return self._enqueue(json.dumps({"type": "minimize_cockpit", "timestamp": time.time()}))

    def send_json(self, payload: Dict[str, Any]) -> None:
        """Send an arbitrary Mission Control or diagnostics frame."""
        self._enqueue(json.dumps(payload, ensure_ascii=False))

    def send_layers_snapshot(self, layers: list) -> None:
        self.send_json({"type": "layers_snapshot", "layers": layers})

    def send_routines_snapshot(self, routines: list) -> None:
        self.send_json({"type": "routines_snapshot", "routines": routines})

    def send_clocks_snapshot(self, summary: Dict[str, Any], recent: list) -> None:
        self.send_json({"type": "clocks_snapshot", "summary": summary, "recent": recent})

    def send_hydra_status(self, status: Dict[str, Any]) -> None:
        self.send_json({"type": "hydra_status", **status})

    def send_status_alert(self, message: str, level: str = "warning") -> None:
        """Push a status alert to the HUD (non-blocking)."""
        self._enqueue(
            json.dumps(
                {
                    "type": "status_alert",
                    "message": str(message),
                    "level": str(level),  # "info", "warning", "error", "success"
                    "timestamp": time.time(),
                }
            )
        )

    def send_audio(self, source: str, level: float, bins: list) -> None:
        """
        Push an audio frame to the overlay (non-blocking, rate-limited to 30 FPS).

        Args:
            source: "mic" or "tts"
            level:  Overall RMS level 0.0-1.0
            bins:   FFT magnitude bins (already 0.0-1.0), truncated to config.fft_bins
        """
        if source not in ("mic", "tts"):
            logger.warning("Ignoring audio from unknown source '%s'", source)
            return

        now = time.time()
        if now - self._last_audio_send < self._audio_send_interval:
            return  # rate limit; the ring would skip frames anyway
        self._last_audio_send = now

        level = max(0.0, min(1.0, float(level)))
        bins = [max(0.0, min(1.0, float(b))) for b in bins[: self._config.fft_bins]]
        with self._telemetry_lock:
            self._audio_levels["mic" if source == "mic" else "speaker"] = level
            self._audio_levels_updated_at = now

        self._enqueue(
            OverlayMessage(
                type="audio",
                source=source,
                level=level,
                bins=bins,
            ).to_json()
        )

        if self._audio_frame_callback:
            try:
                self._audio_frame_callback(source, level, bins)
            except Exception:
                pass

    @property
    def connected_clients(self) -> int:
        with self._clients_lock:
            return len(self._clients)

    @property
    def is_running(self) -> bool:
        return self._running and not self._stopped

    # - Lifecycle ---------------------------------------------------------------

    def start(self) -> bool:
        """Start the WebSocket server on a background thread. Returns True on success."""
        if self._running:
            return True
        self._stopped = False
        self._running = True
        self._startup_error = None
        self._startup_event.clear()
        self._thread = threading.Thread(
            target=self._run_server, daemon=True, name="nexus-overlay-ws"
        )
        self._thread.start()
        started = self._startup_event.wait(timeout=3.0)
        success = (
            started
            and self._startup_error is None
            and self._server is not None
            and self._thread.is_alive()
        )
        if success:
            logger.info(
                "Overlay WebSocket server on ws://%s:%d%s",
                self._config.ws_host,
                self._config.ws_port,
                self._config.ws_path,
            )
        else:
            self._running = False
            self._stopped = True
            if self._startup_error is not None:
                logger.error("Overlay WebSocket server failed to bind: %s", self._startup_error)
            elif not started:
                logger.error("Overlay WebSocket server startup timed out before binding")
            else:
                logger.error("Overlay WebSocket server thread died during startup")
        return success

    def stop(self) -> None:
        """Stop the WebSocket server and release the socket."""
        if not self._running:
            return
        self._stopped = True
        self._running = False
        loop = self._loop
        if loop is not None and loop.is_running():
            try:
                future = asyncio.run_coroutine_threadsafe(self._do_stop(), loop)
                future.result(timeout=3.0)
            except Exception:
                pass
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        with self._clients_lock:
            self._clients.clear()
        logger.info("Overlay WebSocket server stopped")

    async def _do_stop(self) -> None:
        """Runs on the server loop: close the socket then stop the loop."""
        try:
            if self._server is not None:
                self._server.close()
                await self._server.wait_closed()
        except Exception:
            pass
        # Stop the loop that is running _serve(); serve_forever() will exit.
        if self._loop is not None:
            self._loop.stop()

    def _run_server(self) -> None:
        """Background thread: own event loop + bind + serve + dispatch."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        # The queue must be created on the loop that owns/destroys it.
        self._send_queue = asyncio.Queue(maxsize=self._QUEUE_MAXSIZE)
        self._loop = loop
        try:
            loop.run_until_complete(self._serve())
        except asyncio.CancelledError:
            pass
        except Exception as e:  # pragma: no cover - defensive
            self._startup_error = e
            self._startup_event.set()
            self._running = False
            if not self._stopped:
                logger.error("Overlay WS server error: %s", e)
        finally:
            if not self._startup_event.is_set():
                self._startup_error = RuntimeError("server stopped before binding")
                self._startup_event.set()
            self._running = False
            self._server = None
            self._loop = None
            self._send_queue = None
            try:
                loop.close()
            except Exception:
                pass

    async def _serve(self) -> None:
        """Bind the socket and run the connection handler + message dispatcher."""
        self._server = await ws_serve(
            self._handle_connection,
            self._config.ws_host,
            self._config.ws_port,
            # The overlay is a thin passive client; we don't need the server's
            # keepalive ping/pong chatter consuming CPU on an i3.
            ping_interval=None,
            ping_timeout=None,
        )
        self._startup_event.set()
        if self._stopped:
            self._server.close()
            await self._server.wait_closed()
            return
        dispatch = asyncio.create_task(self._drain_queue())
        try:
            await self._server.serve_forever()
        except asyncio.CancelledError:
            pass
        finally:
            dispatch.cancel()
            try:
                await dispatch
            except (asyncio.CancelledError, Exception):
                pass

    async def _handle_connection(self, websocket) -> None:
        """Accept an overlay client: re-sync state, then handle incoming messages."""
        # Check path (overlay connects to /nexus/overlay)
        path = getattr(websocket.request, "path", "/")
        if path != self._config.ws_path and path != "/":
            logger.debug("Overlay connection rejected: wrong path %s", path)
            await websocket.close()
            return

        with self._clients_lock:
            self._clients.add(websocket)
        logger.info("Overlay connected (%d client(s))", len(self._clients))

        # Re-push the current state so a late/reconnecting overlay never
        # shows a stale frame (e.g. still "thinking" after the agent finished).
        self._enqueue(OverlayMessage(type="state", value=self._current_state).to_json())

        # Re-push real Live connection state so the HUD LIVE/LOCAL button is
        # correct on the very first frame after connect/reconnect.
        provider = self._live_status_provider
        if provider is not None:
            try:
                status = provider()
                if status:
                    payload = dict(status)
                    payload.setdefault("type", "live_status")
                    self._enqueue(json.dumps(payload))
            except Exception as exc:
                logger.debug("Live status re-sync skipped: %s", exc)

        telemetry_provider = self._system_telemetry_provider
        if telemetry_provider is not None:
            try:
                await self._send_to_client(websocket, telemetry_provider())
            except Exception as exc:
                logger.warning("Cockpit telemetry re-sync failed: %s", exc)

        if self._control_callback is not None:
            await self._schedule_callback(
                websocket, self._control_callback, "HUD status", "request_status"
            )

        try:
            async for message in websocket:
                await self._handle_incoming_message(websocket, message)
        except ConnectionClosed:
            pass
        except Exception as e:
            logger.debug("Overlay connection error: %s", e)
        finally:
            with self._clients_lock:
                self._clients.discard(websocket)
            logger.info("Overlay disconnected (%d client(s) left)", len(self._clients))

    async def _schedule_callback(
        self,
        websocket,
        callback: Callable[..., Awaitable[Any]],
        label: str,
        *args,
        send_result: bool = True,
    ) -> None:
        """Run a callback without blocking the receive loop; keep replies client-local."""
        async def _run_callback() -> None:
            try:
                result = await callback(*args)
            except Exception as exc:
                logger.error("%s callback error: %s", label, exc, exc_info=True)
                if websocket is not None:
                    await self._send_to_client(
                        websocket,
                        {"type": "message", "role": "system", "text": f"{label} failed: {exc}"},
                    )
                return
            if send_result and result is not None:
                await self._send_to_client(websocket, result)

        task = asyncio.create_task(_run_callback())
        if websocket is None:
            await task
        else:
            await asyncio.sleep(0)

    async def _handle_incoming_message(self, websocket, message: str) -> None:
        """Handle incoming message from overlay (text input, voice input, etc.)."""
        try:
            data = json.loads(message)
        except json.JSONDecodeError:
            logger.warning("Overlay sent invalid JSON: %s", message[:100])
            return

        msg_type = data.get("type")

        if msg_type == "input" or msg_type == "user_input":
            text = str(data.get("text", "") or "").strip()
            if not text:
                logger.warning("Overlay sent empty '%s' payload", msg_type)
                await self._send_to_client(
                    websocket, {"type": "message", "role": "system", "text": "Please enter a non-empty message."}
                )
                return
            logger.debug("Handoff[ws->core] text input: %s", text[:80])
            if not self._input_callback:
                logger.error("Overlay text input received before input_callback was wired")
                await self._send_to_client(
                    websocket, {"type": "message", "role": "system", "text": "Agent input handler is not ready yet."}
                )
                return

            async def _dispatch_input() -> None:
                try:
                    response = await self._input_callback(text)
                    if response and websocket is not None:
                        await self._send_to_client(
                            websocket, {"type": "response", "text": response}
                        )
                except Exception as e:
                    logger.error("Input callback error: %s", e, exc_info=True)
                    if websocket is not None:
                        await self._send_to_client(
                            websocket, {"type": "message", "role": "system", "text": f"Request failed: {e}"}
                        )

            if websocket is not None:
                asyncio.create_task(_dispatch_input())
            else:
                await _dispatch_input()

        elif msg_type in ("mic_toggle", "mic_start", "mic_stop"):
            if self._mic_callback:
                await self._schedule_callback(
                    websocket, self._mic_callback, "Mic", msg_type, send_result=False
                )
            else:
                await self._send_to_client(
                    websocket,
                    {"type": "message", "role": "system", "text": "Voice input is not initialized."},
                )

        elif msg_type == "get_live_status":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Live status", "get_live_status"
                )

        elif msg_type == "request_status":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "HUD status", "request_status"
                )

        elif msg_type == "stop_speaking":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Control", "stop_speaking",
                    send_result=False,
                )

        elif msg_type == "speak_text":
            text = (data.get("text") or "").strip()
            if text and self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Speak text", f"speak_text:{text}",
                    send_result=False,
                )

        elif msg_type == "get_models":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get models", "get_models"
                )

        elif msg_type == "set_model":
            model = (data.get("model") or "").strip()
            if model and self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Set model", f"set_model:{model}"
                )

        elif msg_type == "voice_input":
            audio_b64 = data.get("audio", "")
            audio_fmt = data.get("format", "webm")
            if audio_b64 and self._voice_input_callback:
                await self._schedule_callback(
                    websocket,
                    self._voice_input_callback,
                    "Voice input",
                    audio_b64,
                    audio_fmt,
                    send_result=False,
                )
            else:
                logger.debug("Overlay voice input received without handler")

        elif msg_type == "get_actions":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get actions", "get_actions"
                )

        elif msg_type == "get_app_usage":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get app usage", "get_app_usage"
                )

        elif msg_type == "get_approvals":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Get approvals", "get_approvals"
                )

        elif msg_type == "approval_decision":
            if self._control_callback:
                payload_json = json.dumps(
                    {
                        "action_id": data.get("action_id", ""),
                        "decision": data.get("decision", ""),
                        "payload": data.get("payload"),
                    }
                )
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Approval decision",
                    f"approval_decision:{payload_json}",
                )

        elif msg_type == "get_knowledge_graph":
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Get knowledge graph",
                    "get_knowledge_graph",
                )

        elif msg_type == "toggle_stealth":
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Toggle stealth",
                    f"toggle_stealth:{bool(data.get('enabled', True))}",
                )

        elif msg_type == "stealth_result":
            if self._control_callback:
                payload_json = json.dumps(
                    {
                        "supported": bool(data.get("supported", False)),
                        "enabled": bool(data.get("enabled", False)),
                        "reason": data.get("reason"),
                    }
                )
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Stealth result",
                    f"stealth_result:{payload_json}",
                )

        elif msg_type in ("set_private_mode", "toggle_private_mode"):
            if self._control_callback:
                if msg_type == "toggle_private_mode":
                    action = "toggle_private_mode"
                else:
                    action = f"set_private_mode:{bool(data.get('enabled', True))}"
                await self._schedule_callback(
                    websocket, self._control_callback, "Private mode", action
                )

        elif msg_type in ("screen_vision", "eye_vision"):
            if self._control_callback:
                mode = str(data.get("mode", "single") or "single")
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Screen vision",
                    f"screen_vision:{mode}",
                )

        elif msg_type in ("toggle_hands_free", "hands_free_status", "enroll_voiceprint"):
            if self._control_callback:
                if msg_type == "toggle_hands_free":
                    action = f"toggle_hands_free:{bool(data.get('enabled', True))}"
                else:
                    action = msg_type
                await self._schedule_callback(
                    websocket, self._control_callback, "Hands-free voice", action
                )

        elif msg_type == "live_toggle":
            if self._control_callback:
                await self._schedule_callback(
                    websocket, self._control_callback, "Live toggle", "toggle_live"
                )

        elif msg_type == "get_config":
            # Client requesting config - already sent on connect via injection
            pass

        elif msg_type in ("get_routines", "get_clocks"):
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    msg_type,
                    msg_type,
                )

        elif msg_type == "run_routine":
            name = str(data.get("name") or "")
            params = data.get("params") or {}
            if self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Run routine",
                    f"run_routine:{json.dumps({'name': name, 'params': params})}",
                )

        elif msg_type == "control":
            action = str(data.get("action") or "")
            if action and self._control_callback:
                await self._schedule_callback(
                    websocket,
                    self._control_callback,
                    "Control",
                    action,
                )

        elif msg_type == "get_layers":
            try:
                from nexus_brain.task_kernel import get_task_kernel
                kernel = get_task_kernel()
                self.send_layers_snapshot(kernel.list_layers(include_finished=True))
                from nexus_brain.llm_router import get_llm_router
                self.send_hydra_status(get_llm_router().get_pool_status())
            except Exception as exc:
                logger.debug("get_layers failed: %s", exc)

        elif msg_type == "layer_control":
            try:
                from nexus_brain.task_kernel import get_task_kernel
                kernel = get_task_kernel()
                task_id = str(data.get("task_id") or "")
                action = str(data.get("action") or "").strip().lower()
                if action == "pause":
                    kernel.pause_layer(task_id)
                elif action == "resume":
                    kernel.resume_layer(task_id)
                elif action == "cancel":
                    kernel.cancel_layer(task_id)
            except Exception as exc:
                logger.debug("layer_control failed: %s", exc)

        elif msg_type == "ping":
            # Heartbeat - respond with pong
            self._enqueue(json.dumps({"type": "pong", "ts": data.get("ts")}))

        else:
            logger.debug("Overlay unknown message type: %s", msg_type)

    async def _send_to_client(self, websocket, message: dict) -> None:
        """Send a message to a specific client."""
        try:
            await websocket.send(json.dumps(message))
        except Exception as e:
            logger.debug("Failed to send to client: %s", e)

    def set_input_callback(self, callback: Callable[[str], Awaitable[str]]) -> None:
        """Set async callback for text input from overlay. Returns response."""
        self._input_callback = callback

    def set_mic_callback(self, callback: Callable[[str], Awaitable[None]]) -> None:
        """Set async callback for mic toggle/start/stop actions from overlay."""
        self._mic_callback = callback

    def set_voice_input_callback(self, callback: Callable[[str, str], Awaitable[str]]) -> None:
        """Set async callback for base64 voice audio from overlay."""
        self._voice_input_callback = callback

    def set_control_callback(self, callback: Callable[[str], Awaitable[None]]) -> None:
        """Set async callback for overlay control actions (e.g. stop_speaking)."""
        self._control_callback = callback

    async def _drain_queue(self) -> None:
        """Background task: pull enqueued frames and broadcast to all clients."""
        while self._running and not self._stopped:
            try:
                message = await asyncio.wait_for(self._send_queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            if message is None:
                break
            await self._broadcast(message)

    async def _broadcast(self, message: str) -> None:
        """Send a frame to every connected overlay; reap dead connections."""
        if not self._clients:
            # No overlay connected - frame is just dropped here (already buffered/
            # dropped on queue overflow). Core never blocks on this.
            return
        dead = []
        for ws in list(self._clients):
            try:
                await ws.send(message)
            except (ConnectionClosed, Exception):
                dead.append(ws)
        if dead:
            with self._clients_lock:
                for ws in dead:
                    self._clients.discard(ws)


@lru_cache(maxsize=1)
def get_ws_server() -> OverlayWebSocketServer:
    """Get the singleton OverlayWebSocketServer instance."""
    return OverlayWebSocketServer()
