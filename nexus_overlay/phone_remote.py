"""Opt-in PIN-protected LAN Phone Remote for NEXUS AI v5.0 (default OFF)."""

from __future__ import annotations

import hmac
import json
import logging
import os
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("nexus.phone_remote")

_MOBILE_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NEXUS Remote</title>
<style>body{margin:0;padding:16px;background:#0b1018;color:#e6edf3;font-family:system-ui,sans-serif;}
.card{max-width:420px;margin:0 auto;display:flex;flex-direction:column;gap:12px;}
input,select,button{padding:12px;border-radius:10px;border:1px solid #263244;background:#131b27;color:#fff;font-size:15px;}
button{cursor:pointer;font-weight:600;} .primary{background:#0097a7;border-color:#00e5ff;}
.stop{background:#c62828;border-color:#ff5252;font-size:17px;} .row{display:flex;gap:8px;}
#msg{font-size:13px;color:#00e5ff;min-height:18px;}</style></head><body>
<div class="card"><h3>NEXUS AI v5.0 Remote</h3>
<input id="pin" type="password" inputmode="numeric" placeholder="6-digit PIN">
<div class="row"><input id="cmd" style="flex:1" placeholder="Steer or command...">
<button class="primary" onclick="act('steer',{text:cmd.value})">Send</button></div>
<div class="row"><button style="flex:1" onclick="act('toggle_mic',{})">Mic Mute / Unmute</button>
<select id="spd" onchange="act('cursor_speed',{speed:this.value})">
<option value="normal">Normal</option><option value="slow">Slow</option>
<option value="fast">Fast</option><option value="instant">Instant</option></select></div>
<button class="stop" onclick="act('emergency_stop',{})">EMERGENCY STOP</button>
<div id="msg"></div></div>
<script>async function act(a,p){const r=await fetch('/api/action',{method:'POST',
headers:{'Content-Type':'application/json','X-Nexus-Pin':pin.value},
body:JSON.stringify({action:a,...p})}); const d=await r.json();
msg.textContent=r.ok?(d.result||'OK'):(d.error||'Denied');}</script></body></html>"""


def is_phone_remote_enabled() -> bool:
    """Strictly opt-in: disabled unless NEXUS_PHONE_REMOTE=1 or overlay_config phone_remote_enabled=true."""
    env = os.environ.get("NEXUS_PHONE_REMOTE", "").strip().lower()
    if env in ("1", "true", "yes"):
        return True
    if env in ("0", "false", "no"):
        return False
    try:
        from nexus_overlay.config import get_overlay_config

        cfg = get_overlay_config()
        return bool(cfg.get("phone_remote_enabled", False) if isinstance(cfg, dict) else getattr(cfg, "phone_remote_enabled", False))
    except Exception:
        return False


class PhoneRemoteServer:
    """Lightweight PIN-gated LAN HTTP controller for NEXUS AI."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8766,
        pin: Optional[str] = None,
        on_steer: Optional[Callable[[str], Any]] = None,
        on_toggle_mic: Optional[Callable[[], Any]] = None,
        on_cursor_speed: Optional[Callable[[str], Any]] = None,
        on_emergency_stop: Optional[Callable[[], Any]] = None,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.pin = str(pin or os.environ.get("NEXUS_PHONE_REMOTE_PIN") or f"{secrets.randbelow(1_000_000):06d}")
        self._on_steer = on_steer
        self._on_toggle_mic = on_toggle_mic
        self._on_cursor_speed = on_cursor_speed
        self._on_emergency_stop = on_emergency_stop
        self._srv: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def _dispatch(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        action = str(payload.get("action") or "").strip().lower()
        if action == "steer":
            text = str(payload.get("text") or "").strip()
            if not text:
                return {"success": False, "error": "text required"}
            from nexus_tools.brain_steer import request_steer

            request_steer(text)
            if self._on_steer:
                self._on_steer(text)
            return {"success": True, "result": f"Steered: {text[:40]}"}
        if action == "toggle_mic":
            if self._on_toggle_mic:
                res = self._on_toggle_mic()
            else:
                from nexus_brain.live_audio import toggle_mic_mode

                res = toggle_mic_mode()
            return {"success": True, "result": f"mic_muted={res}"}
        if action == "cursor_speed":
            speed = str(payload.get("speed") or "normal").strip().lower()
            if self._on_cursor_speed:
                self._on_cursor_speed(speed)
            else:
                from nexus_ui.agent_cursor import get_agent_cursor

                get_agent_cursor().set_cursor_speed(speed)
            return {"success": True, "result": f"speed={speed}"}
        if action == "emergency_stop":
            from nexus_tools.automation_guard import get_automation_guard
            from nexus_tools.win_driver.errors import cancel_active_input

            cancel_active_input()
            get_automation_guard()._state.abort_event.set()
            if self._on_emergency_stop:
                self._on_emergency_stop()
            return {"success": True, "result": "Emergency stop triggered"}
        return {"success": False, "error": f"Unknown action: {action}"}

    def start(self) -> int:
        if self._srv is not None:
            return int(self._srv.server_address[1])
        parent = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *_a: Any) -> None:
                return

            def _send_json(self, code: int, obj: Dict[str, Any]) -> None:
                raw = json.dumps(obj).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:  # noqa: N802
                raw = _MOBILE_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/api/action":
                    self._send_json(404, {"error": "Not found"})
                    return
                n = int(self.headers.get("Content-Length") or "0")
                raw = self.rfile.read(min(n, 16384)) if n > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    self._send_json(400, {"error": "Invalid JSON"})
                    return
                supplied = str(self.headers.get("X-Nexus-Pin") or data.get("pin") or "")
                if not supplied or not hmac.compare_digest(supplied, parent.pin):
                    self._send_json(401, {"error": "Invalid or missing PIN"})
                    return
                res = parent._dispatch(data)
                self._send_json(200 if res.get("success") else 400, res)

        self._srv = ThreadingHTTPServer((self.host, self.port), _Handler)
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True, name="nexus-phone-remote")
        self._thread.start()
        actual_port = int(self._srv.server_address[1])
        logger.info("PhoneRemoteServer listening on %s:%d", self.host, actual_port)
        return actual_port

    def stop(self) -> None:
        if self._srv is not None:
            try:
                self._srv.shutdown()
                self._srv.server_close()
            except Exception:
                pass
            self._srv = None
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None


def start_if_enabled() -> Optional[PhoneRemoteServer]:
    """Start PhoneRemoteServer only when opt-in enabled; returns None otherwise."""
    if not is_phone_remote_enabled():
        return None
    srv = PhoneRemoteServer()
    srv.start()
    return srv
