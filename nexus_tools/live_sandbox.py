"""Lightweight 127.0.0.1 live-reloading HTML/Three.js visual code sandbox."""

from __future__ import annotations

import http.server
import logging
import socketserver
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.live_sandbox")

_STARTER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>NEXUS Live Sandbox</title>
<style>
  html, body { margin: 0; padding: 0; overflow: hidden; background: #070b14; color: #e2e8f0; font-family: system-ui, sans-serif; }
  canvas { display: block; width: 100vw; height: 100vh; }
</style>
</head>
<body>
<canvas id="c"></canvas>
<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
let t = 0;
function draw() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  ctx.fillStyle = '#070b14';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const cx = canvas.width / 2, cy = canvas.height / 2, r = Math.min(cx, cy) * 0.45;
  ctx.strokeStyle = '#00e5ff';
  ctx.lineWidth = 2;
  for (let i = 0; i < 6; i++) {
    const rx = Math.abs(Math.cos(t + i * 0.5)) * r;
    ctx.beginPath();
    ctx.ellipse(cx, cy, Math.max(8, rx), r, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
  t += 0.02;
  requestAnimationFrame(draw);
}
draw();
</script>
</body>
</html>
"""

_SSE_RELOAD_SCRIPT = """
<script>
(function(){
  try {
    var es = new EventSource('/events');
    es.onmessage = function(ev){ if (ev.data === 'reload') { window.location.reload(); } };
  } catch (e) {}
})();
</script>
"""


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class LiveSandbox:
    """Local 127.0.0.1 HTTP + SSE auto-reload preview server for live visual code edits."""

    def __init__(self) -> None:
        self._server: Optional[_ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._root: Optional[Path] = None
        self._port: int = 0
        self._reload_version: int = 0
        self._reload_cond = threading.Condition()

    @property
    def url(self) -> Optional[str]:
        return f"http://127.0.0.1:{self._port}/index.html" if self._server and self._port else None

    @property
    def root(self) -> Optional[Path]:
        return self._root

    def start(self, name: str = "default") -> Dict[str, Any]:
        safe_name = "".join(ch for ch in (name or "default") if ch.isalnum() or ch in ("-", "_")) or "default"
        root = APP_ROOT / "sandbox" / safe_name
        root.mkdir(parents=True, exist_ok=True)
        index_path = root / "index.html"
        if not index_path.exists():
            index_path.write_text(_STARTER_HTML, encoding="utf-8")

        if self._server is not None:
            self.stop()

        self._root = root
        sandbox_ref = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def do_GET(self) -> None:
                path_only = self.path.split("?", 1)[0]
                if path_only == "/events":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    seen_ver = sandbox_ref._reload_version
                    while sandbox_ref._server is not None:
                        with sandbox_ref._reload_cond:
                            sandbox_ref._reload_cond.wait(timeout=1.0)
                            cur = sandbox_ref._reload_version
                        if cur != seen_ver:
                            seen_ver = cur
                            try:
                                self.wfile.write(b"data: reload\n\n")
                                self.wfile.flush()
                            except OSError:
                                break
                    return

                rel = path_only.lstrip("/") or "index.html"
                target = (root / rel).resolve()
                if not str(target).startswith(str(root.resolve())) or not target.is_file():
                    self.send_error(404)
                    return

                if target.suffix.lower() in (".html", ".htm"):
                    html = target.read_text(encoding="utf-8", errors="replace")
                    if "</body>" in html:
                        html = html.replace("</body>", f"{_SSE_RELOAD_SCRIPT}</body>", 1)
                    else:
                        html += _SSE_RELOAD_SCRIPT
                    body = html.encode("utf-8")
                    ctype = "text/html; charset=utf-8"
                else:
                    body = target.read_bytes()
                    ctype = "application/javascript; charset=utf-8" if target.suffix == ".js" else "application/octet-stream"

                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        srv = _ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server = srv
        self._port = int(srv.server_address[1])
        self._thread = threading.Thread(target=srv.serve_forever, daemon=True, name="nexus-live-sandbox")
        self._thread.start()
        return {"success": True, "url": self.url, "root": str(root), "index_path": str(index_path), "port": self._port}

    def notify_reload(self, changed_path: Optional[str] = None) -> bool:
        if self._server is None:
            return False
        if changed_path and self._root is not None:
            try:
                if not str(Path(changed_path).resolve()).startswith(str(self._root.resolve())):
                    return False
            except Exception:
                pass
        with self._reload_cond:
            self._reload_version += 1
            self._reload_cond.notify_all()
        return True

    def stop(self) -> Dict[str, Any]:
        srv = self._server
        self._server = None
        with self._reload_cond:
            self._reload_cond.notify_all()
        if srv is not None:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass
        self._port = 0
        return {"success": True, "stopped": True}


_SANDBOX: Optional[LiveSandbox] = None


def get_live_sandbox() -> LiveSandbox:
    global _SANDBOX
    if _SANDBOX is None:
        _SANDBOX = LiveSandbox()
    return _SANDBOX
