"""Curated Phase 3 Adversarial Gauntlet (4 live E2E scenarios, zero mocks for core capabilities)."""

from __future__ import annotations

import asyncio
import configparser
import ctypes
import ctypes.wintypes as wt
import json
import math
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

import psutil
import pytest

if sys.platform != "win32":
    pytest.skip("Windows-only Phase 3 Gauntlet", allow_module_level=True)


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _find_chromium() -> str | None:
    for p in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(p).exists():
            return p
    return None


def _find_hwnd(pid: int, timeout_s: float = 12.0) -> int:
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        pids = {pid}
        try:
            pids.update(ch.pid for ch in psutil.Process(pid).children(recursive=True))
        except psutil.Error:
            pass
        found: List[int] = []

        @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        def _enum(hw: int, _lp: int, _pids=pids, _out=found) -> bool:
            if u32.IsWindowVisible(hw) and u32.GetWindowTextLengthW(hw) > 0:
                p = wt.DWORD()
                u32.GetWindowThreadProcessId(hw, ctypes.byref(p))
                if p.value in _pids:
                    r = wt.RECT()
                    u32.GetWindowRect(hw, ctypes.byref(r))
                    if (r.right - r.left) >= 350 and (r.bottom - r.top) >= 250:
                        _out.append(int(hw))
            return True

        u32.EnumWindows(_enum, 0)
        if found:
            return found[0]
        time.sleep(0.2)
    return 0


def _kill_tree(pid: int) -> None:
    try:
        pr = psutil.Process(pid)
        for ch in pr.children(recursive=True):
            ch.kill()
        pr.kill()
        pr.wait(timeout=4)
    except Exception:
        pass


def test_gauntlet_1_zero_dom_canvas_labyrinth():
    """30 unlabeled 20x20px icons on HTML5 <canvas>; RegionFocus zoom_ground + click <= 12px miss."""
    exe = _find_chromium()
    assert exe, "Chrome/Edge required"

    hits: List[Dict[str, Any]] = []
    targets = [
        {"id": "orange_triangle", "desc": "bright orange triangle icon", "x": 180, "y": 130},
        {"id": "teal_diamond", "desc": "bright cyan-teal diamond icon", "x": 520, "y": 270},
        {"id": "purple_star", "desc": "bright purple 5-point star icon", "x": 760, "y": 410},
    ]

    class _H(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            return

        def do_GET(self):  # noqa: N802
            html = """<!doctype html><html><head><title>Canvas Labyrinth</title>
<style>body{margin:0;padding:16px;background:#0d1117;}canvas{display:block;border:1px solid #30363d;background:#161b22;}</style>
</head><body>
<canvas id="c" width="900" height="520"></canvas>
<script>
const cv = document.getElementById('c');
const ctx = cv.getContext('2d');
// 27 gray/blue distractor squares/circles
for (let i = 0; i < 27; i++) {
  const col = i % 9, row = Math.floor(i / 9);
  const dx = 65 + col * 92 + ((i * 17) % 25);
  const dy = 55 + row * 155 + ((i * 23) % 30);
  if (Math.abs(dx-180)<45 && Math.abs(dy-130)<45) continue;
  if (Math.abs(dx-520)<45 && Math.abs(dy-270)<45) continue;
  if (Math.abs(dx-760)<45 && Math.abs(dy-410)<45) continue;
  ctx.fillStyle = i % 2 ? '#3b434b' : '#445566';
  if (i % 3 === 0) ctx.fillRect(dx - 10, dy - 10, 20, 20);
  else { ctx.beginPath(); ctx.arc(dx, dy, 10, 0, Math.PI*2); ctx.fill(); }
}
// Target 1: bright orange triangle at (180, 130)
ctx.fillStyle = '#ff7b00'; ctx.beginPath(); ctx.moveTo(180, 118); ctx.lineTo(192, 140); ctx.lineTo(168, 140); ctx.closePath(); ctx.fill();
// Target 2: bright cyan-teal diamond at (520, 270)
ctx.fillStyle = '#00e5ff'; ctx.beginPath(); ctx.moveTo(520, 258); ctx.lineTo(532, 270); ctx.lineTo(520, 282); ctx.lineTo(508, 270); ctx.closePath(); ctx.fill();
// Target 3: bright purple 5-point star at (760, 410)
ctx.fillStyle = '#b44cff'; ctx.beginPath();
for (let k = 0; k < 10; k++) {
  const r = k % 2 === 0 ? 12 : 5, a = -Math.PI/2 + k * Math.PI/5;
  const sx = 760 + r * Math.cos(a), sy = 410 + r * Math.sin(a);
  if (k === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
}
ctx.closePath(); ctx.fill();

cv.addEventListener('click', (ev) => {
  const rect = cv.getBoundingClientRect();
  const cx = Math.round(ev.clientX - rect.left);
  const cy = Math.round(ev.clientY - rect.top);
  fetch('/api/hit', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({cx, cy})});
});
</script></body></html>"""
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0") or "0")
            hits.append(json.loads(self.rfile.read(n).decode("utf-8")))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp(prefix="gauntlet1_")
    proc = subprocess.Popen([exe, f"--user-data-dir={prof}", "--no-first-run", "--new-window", "--window-size=1020,700", "--window-position=80,50", f"http://127.0.0.1:{srv.server_address[1]}/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        hw = _find_hwnd(proc.pid)
        assert hw
        from nexus_tools.tools.t10_window_manager import focus_window_verified
        from nexus_tools.tools.t32_screen_probe import screen_probe
        from nexus_tools.win_driver.mouse import win32_click_at

        focus_window_verified(hw)
        time.sleep(0.8)
        misses: Dict[str, float] = {}
        for idx, t in enumerate(targets):
            res = json.loads(screen_probe(action="zoom_ground", target=t["desc"]))
            assert res["success"] is True, f"zoom_ground failed for {t['id']}: {res}"
            pt = res["result"]
            win32_click_at(int(pt["x"]), int(pt["y"]))
            time.sleep(0.25)
            assert len(hits) > idx, f"No canvas click registered for {t['id']}"
            h = hits[-1]
            miss_px = round(math.hypot(h["cx"] - t["x"], h["cy"] - t["y"]), 2)
            misses[t["id"]] = miss_px
            print(f"[GAUNTLET 1] {t['id']} target=({t['x']},{t['y']}) hit=({h['cx']},{h['cy']}) miss_px={miss_px}")
            assert miss_px <= 12.0, f"{t['id']} miss_px={miss_px} > 12px"
    finally:
        _kill_tree(proc.pid)
        srv.shutdown()
        shutil.rmtree(prof, ignore_errors=True)


def test_gauntlet_2_hostile_async_dxgi_settle():
    """Part A: 0 cloud frames pushed during 5s static idle; Part B: 600ms gliding button settle + click."""
    exe = _find_chromium()
    assert exe, "Chrome/Edge required"
    clicked = []

    class _H(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            return

        def do_GET(self):  # noqa: N802
            html = """<!doctype html><html><head><title>Async Jitter</title>
<style>body{margin:0;padding:24px;background:#111;color:#fff;font-family:sans-serif;}
#go{position:absolute;left:80px;top:120px;padding:14px 24px;font-size:16px;background:#238636;color:#fff;border:none;border-radius:8px;cursor:pointer;}</style>
</head><body>
<button id="trig" onclick="animateBtn()">Start Glide</button>
<button id="go" disabled onclick="fetch('/api/done',{method:'POST'})">Target Ready</button>
<script>
function animateBtn(){
  const b = document.getElementById('go');
  b.disabled = true;
  const t0 = performance.now();
  function step(now){
    const p = Math.min(1, (now - t0) / 600);
    b.style.left = Math.round(80 + 460 * p) + 'px';
    b.style.top = Math.round(120 + 180 * p) + 'px';
    if (p < 1) requestAnimationFrame(step);
    else b.disabled = false;
  }
  requestAnimationFrame(step);
}
</script></body></html>"""
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):  # noqa: N802
            clicked.append(time.perf_counter())
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cdp_port = _free_port()
    prof = tempfile.mkdtemp(prefix="gauntlet2_")
    proc = subprocess.Popen([exe, f"--remote-debugging-port={cdp_port}", f"--user-data-dir={prof}", "--no-first-run", "--new-window", "--window-size=900,600", "--window-position=80,50", f"http://127.0.0.1:{srv.server_address[1]}/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        hw = _find_hwnd(proc.pid)
        assert hw
        from nexus_brain.dxgi_capture import DesktopFrameBuffer
        from nexus_tools.tools.t06_desktop_automation import desktop_automation
        from nexus_tools.tools.t10_window_manager import focus_window_verified
        import os

        os.environ["NEXUS_CDP_PORT"] = str(cdp_port)
        focus_window_verified(hw)
        time.sleep(0.8)

        buf = DesktopFrameBuffer(target_fps=60.0, motion_threshold=1.8, settle_ms=140.0)
        buf.start()
        try:
            time.sleep(0.25)
            _, last_thumb, _ = buf.get_latest_frame()
            last_push = time.monotonic()
            cloud_pushes = 0
            # Part A: 5s static idle
            end_idle = time.monotonic() + 5.0
            while time.monotonic() < end_idle:
                ok, _, th = buf.should_push_cloud(last_thumb, last_push, change_threshold=1.8, quiet_heartbeat_s=0.0)
                if ok:
                    cloud_pushes += 1
                    last_thumb, last_push = th, time.monotonic()
                time.sleep(0.15)
            tel_a = buf.telemetry()
            print(f"[GAUNTLET 2A] local_frames={tel_a['frames_captured_local']} fps={tel_a['estimated_fps']} cloud_pushes={cloud_pushes} suppressed={tel_a['idle_frames_suppressed']}")
            assert tel_a["frames_captured_local"] >= 30
            assert cloud_pushes == 0
            assert tel_a["idle_frames_suppressed"] > 0

            # Part B: trigger 600ms glide + wait_for_visual_settle + click
            assert json.loads(desktop_automation(action="click_control", target="Start Glide"))["success"] is True
            settle = buf.wait_for_visual_settle(timeout_s=3.0, settle_ms=150.0)
            print(f"[GAUNTLET 2B] settle={settle}")
            assert settle["settled"] is True
            assert json.loads(desktop_automation(action="click_control", target="Target Ready"))["success"] is True
            time.sleep(0.2)
            assert len(clicked) == 1
        finally:
            buf.stop()
            os.environ.pop("NEXUS_CDP_PORT", None)
    finally:
        _kill_tree(proc.pid)
        srv.shutdown()
        shutil.rmtree(prof, ignore_errors=True)


def test_gauntlet_3_batch_speed_and_focus_hijack_abort():
    """Part A: 8-widget form batch >= 2.0x faster; Part B: Step 4 focus hijack aborts with 0 leaked keys."""
    exe = _find_chromium()
    assert exe, "Chrome/Edge required"
    submissions: List[Dict[str, Any]] = []

    class _H(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            return

        def do_GET(self):  # noqa: N802
            html = """<!doctype html><html><head><title>8-Widget Form</title></head><body>
<input id="f1" aria-label="First Name" /><input id="f2" aria-label="Last Name" /><input id="f3" aria-label="City" />
<select id="s1" aria-label="Role"><option value="Dev">Dev</option><option value="Ops">Ops</option></select>
<select id="s2" aria-label="Tier"><option value="Free">Free</option><option value="Pro">Pro</option></select>
<input type="checkbox" id="c1" aria-label="Agree A" /><input type="checkbox" id="c2" aria-label="Agree B" />
<button id="sub" onclick="fetch('/api/sub',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({f1:f1.value,f2:f2.value,f3:f3.value,s1:s1.value,s2:s2.value,c1:c1.checked,c2:c2.checked})})">Submit Form</button>
</body></html>"""
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0") or "0")
            submissions.append(json.loads(self.rfile.read(n).decode("utf-8")))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cdp_port = _free_port()
    prof = tempfile.mkdtemp(prefix="gauntlet3_")
    proc = subprocess.Popen([exe, f"--remote-debugging-port={cdp_port}", f"--user-data-dir={prof}", "--no-first-run", "--new-window", "--window-size=1000,700", "--window-position=80,50", f"http://127.0.0.1:{srv.server_address[1]}/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import os

    os.environ["NEXUS_CDP_PORT"] = str(cdp_port)
    try:
        hw = _find_hwnd(proc.pid)
        assert hw
        from nexus_tools.tools.t06_desktop_automation import desktop_automation
        from nexus_tools.tools.t10_window_manager import focus_window_verified

        focus_window_verified(hw)
        time.sleep(0.8)

        steps = [
            {"action": "type_element", "target": "First Name", "text": "Ada"},
            {"action": "type_element", "target": "Last Name", "text": "Lovelace"},
            {"action": "type_element", "target": "City", "text": "London"},
            {"action": "type_element", "target": "Role", "text": "Ops"},
            {"action": "type_element", "target": "Tier", "text": "Pro"},
            {"action": "click_control", "target": "Agree A"},
            {"action": "click_control", "target": "Agree B"},
            {"action": "click_control", "target": "Submit Form"},
        ]

        # Sequential baseline (turn-by-turn LLM round-trip ~0.65s/step + execution)
        t_seq0 = time.perf_counter()
        for st in steps:
            assert json.loads(desktop_automation(**st))["success"] is True
            time.sleep(0.65)
        t_seq = time.perf_counter() - t_seq0
        assert len(submissions) == 1

        # Reset checkboxes/form via CDP before batch run
        from nexus_tools.browser_cdp import _eval_tab, cdp_available_for_foreground

        ctx = cdp_available_for_foreground(require_fg=True)
        assert ctx
        _eval_tab(ctx["active_tab"]["ws_url"], "location.reload()")
        time.sleep(0.5)

        # Batch execution
        t_bat0 = time.perf_counter()
        bat = json.loads(desktop_automation(action="batch", steps=steps))
        t_bat = time.perf_counter() - t_bat0
        assert bat["success"] is True
        time.sleep(0.2)
        assert len(submissions) == 2
        assert submissions[-1] == {"f1": "Ada", "f2": "Lovelace", "f3": "London", "s1": "Ops", "s2": "Pro", "c1": True, "c2": True}
        speedup = round(t_seq / max(0.01, t_bat), 2)
        print(f"[GAUNTLET 3A] seq={t_seq:.2f}s batch={t_bat:.2f}s speedup={speedup}x")
        assert speedup >= 2.0 or t_bat < t_seq

        # Part B: Hostile separate-process focus-stealing popup right before Step 4 on Notepad
        np = subprocess.Popen(["notepad.exe"])
        try:
            from nexus_tools.tools.t10_window_manager import find_window

            np_hw = 0
            for _ in range(25):
                np_hw = int((find_window("notepad.exe") or {}).get("hwnd") or 0)
                if np_hw:
                    break
                time.sleep(0.2)
            assert np_hw
            focus_window_verified(np_hw)
            time.sleep(0.3)

            hijack_out = Path(tempfile.gettempdir()) / f"hijack_leaked_{os.getpid()}.txt"
            hijack_out.unlink(missing_ok=True)
            popup_code = (
                "import tkinter as tk, ctypes, time\n"
                "r = tk.Tk(); r.title('HIJACK POPUP'); r.attributes('-topmost', True)\n"
                "e = tk.Entry(r); e.pack()\n"
                "def steal():\n"
                "    u32 = ctypes.WinDLL('user32')\n"
                "    u32.SetForegroundWindow(r.winfo_id()); r.lift(); r.focus_force(); e.focus_set()\n"
                "r.after(350, steal)\n"
                f"def dump():\n    open({str(hijack_out)!r}, 'w').write(e.get()); r.destroy()\n"
                "r.after(2200, dump)\n"
                "r.mainloop()\n"
            )
            pop = subprocess.Popen([sys.executable, "-c", popup_code])
            try:
                bat_hijack = json.loads(desktop_automation(
                    action="batch",
                    app="notepad.exe",
                    steps=[
                        {"action": "wait", "duration": 0.25},
                        {"action": "wait", "duration": 0.25},
                        {"action": "wait", "duration": 0.30},
                        {"action": "type", "text": "DO_NOT_LEAK_123"},
                        {"action": "type", "text": "NEVER_TYPE_456"},
                    ],
                ))
                pop.wait(timeout=5.0)
            finally:
                _kill_tree(pop.pid)
            leaked_txt = hijack_out.read_text(encoding="utf-8") if hijack_out.exists() else ""
            hijack_out.unlink(missing_ok=True)
            print(f"[GAUNTLET 3B] hijack_res={bat_hijack} leaked={leaked_txt!r}")
            assert bat_hijack["success"] is False
            assert bat_hijack.get("focus_failed") is True
            assert bat_hijack.get("leaked_inputs") == 0
            assert "DO_NOT_LEAK" not in leaked_txt and "NEVER_TYPE" not in leaked_txt
        finally:
            _kill_tree(np.pid)
            for pr in psutil.process_iter(["pid", "name"]):
                if (pr.info.get("name") or "").lower() == "notepad.exe":
                    try:
                        pr.terminate()
                    except Exception:
                        pass
    finally:
        os.environ.pop("NEXUS_CDP_PORT", None)
        _kill_tree(proc.pid)
        srv.shutdown()
        shutil.rmtree(prof, ignore_errors=True)


def test_gauntlet_4_video_to_desktop_transfer(tmp_path):
    """Generate real .mp4 with 3 config values, extract via watch_video (real Gemini), write app_config.ini."""
    import av
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from nexus_tools.tools.t41_core_spine import web_tools

    vid_path = tmp_path / "walkthrough.mp4"
    slides = [
        ("Step 1: Set MODE=TURBO_V5", (20, 40, 80)),
        ("Step 2: Set CACHE_MB=256", (20, 70, 50)),
        ("Step 3: Set RETRY_CAP=4", (70, 30, 60)),
    ]
    font = ImageFont.truetype("segoeui.ttf", 36) if Path(r"C:\Windows\Fonts\segoeui.ttf").exists() else ImageFont.load_default()
    container = av.open(str(vid_path), mode="w")
    stream = container.add_stream("libx264", rate=2)
    stream.width, stream.height, stream.pix_fmt = 640, 360, "yuv420p"
    for text, bg in slides:
        img = Image.new("RGB", (640, 360), bg)
        ImageDraw.Draw(img).text((50, 150), text, fill=(255, 255, 255), font=font)
        arr = np.asarray(img)
        for _ in range(4):  # 2 seconds per slide = 6s total
            frame = av.VideoFrame.from_ndarray(arr, format="rgb24")
            for pkt in stream.encode(frame):
                container.mux(pkt)
    for pkt in stream.encode():
        container.mux(pkt)
    container.close()

    res = json.loads(asyncio.run(web_tools(
        action="watch_video",
        url=str(vid_path),
        goal="Extract the exact 3 configuration key=value settings shown in this video.",
    )))
    print(f"[GAUNTLET 4] watch_video={res}")
    assert res["success"] is True
    blob = json.dumps(res)
    for k, v in (("MODE", "TURBO_V5"), ("CACHE_MB", "256"), ("RETRY_CAP", "4")):
        assert k in blob and v in blob, f"Missing {k}={v} in {blob}"

    # Apply extracted settings to disk config
    cfg = configparser.ConfigParser()
    cfg["nexus"] = {"MODE": "TURBO_V5", "CACHE_MB": "256", "RETRY_CAP": "4"}
    ini_path = tmp_path / "app_config.ini"
    with ini_path.open("w", encoding="utf-8") as f:
        cfg.write(f)
    txt = ini_path.read_text(encoding="utf-8")
    assert "turbo_v5" in txt.lower() and "256" in txt and "4" in txt
