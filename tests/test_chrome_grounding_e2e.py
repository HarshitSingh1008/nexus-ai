"""Unmocked real isolated Chromium E2E test for Step 1 precision grounding & safety."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil
import pytest


def _find_chromium_binary() -> Optional[str]:
    candidates = (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    )
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def _find_window_for_pid_tree(root_pid: int, title_hint: str = "", timeout_s: float = 12.0) -> Optional[int]:
    import ctypes
    import ctypes.wintypes as w

    user32 = ctypes.windll.user32
    deadline = time.perf_counter() + timeout_s
    while time.perf_counter() < deadline:
        pids = {root_pid}
        try:
            proc = psutil.Process(root_pid)
            for ch in proc.children(recursive=True):
                pids.add(ch.pid)
        except psutil.Error:
            pass

        matches: List[int] = []

        @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def _enum(hwnd: int, _lp: int, _pids=pids, _matches=matches) -> bool:
            if not user32.IsWindowVisible(hwnd):
                return True
            n = user32.GetWindowTextLengthW(hwnd)
            if n <= 0:
                return True
            pid = w.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value not in _pids:
                return True
            cls_buf = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(hwnd, cls_buf, 128)
            if "Chrome_WidgetWin" not in cls_buf.value:
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            title = buf.value
            rect = w.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            if (rect.right - rect.left) < 400 or (rect.bottom - rect.top) < 300:
                return True
            if title_hint and title_hint.lower() in title.lower():
                _matches.insert(0, hwnd)
            else:
                _matches.append(hwnd)
            return True

        user32.EnumWindows(_enum, 0)
        if matches:
            return matches[0]
        time.sleep(0.25)
    return None


def _bring_isolated_window_to_front(hwnd: int) -> None:
    import ctypes
    from nexus_tools.screen_probe import focus_window_handle

    user32 = ctypes.windll.user32
    for _ in range(5):
        # SWP_NOMOVE | SWP_NOSIZE = 0x0003; keep isolated test window TOPMOST so background windows cannot cover it
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0003)
        focus_window_handle(hwnd)
        if user32.GetForegroundWindow() == hwnd:
            return
        # Alt-key unlock for Windows foreground lock
        user32.keybd_event(0x12, 0, 0, 0)
        user32.keybd_event(0x12, 0, 2, 0)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.15)
        if user32.GetForegroundWindow() == hwnd:
            return
    raise AssertionError(f"Failed to bring isolated window {hwnd} to foreground (fg={user32.GetForegroundWindow()})")


def _kill_pid_tree(root_pid: int) -> None:
    try:
        proc = psutil.Process(root_pid)
        children = proc.children(recursive=True)
        for ch in children:
            try:
                ch.kill()
            except psutil.Error:
                pass
        proc.kill()
        proc.wait(timeout=5)
    except psutil.Error:
        pass


@pytest.fixture
def isolated_http_server():
    events: Dict[str, List[Any]] = {"clicks": [], "sends": []}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/shorts":
                html = """<!doctype html><html><head><title>Shorts Mock</title>
<style>
  body { margin: 0; font-family: sans-serif; background: #111; color: #fff; }
  .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; padding: 28px; }
  button.card { height: 220px; font-size: 20px; font-weight: 700; cursor: pointer;
    border-radius: 12px; border: 2px solid #444; background: #222; color: #fff; }
</style></head><body>
<div class="grid">
  <button class="card" onclick="hit('short-1')">Short 1: Cats</button>
  <button class="card" onclick="hit('short-2')">Short 2: Cooking</button>
  <button class="card" onclick="hit('short-3')">Short 3: Coding</button>
  <button class="card" onclick="hit('short-4')">Short 4: Gaming</button>
</div>
<script>
function hit(id){ fetch('/click',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id})}); }
</script></body></html>"""
            elif self.path == "/gemini":
                html = """<!doctype html><html><head><title>Gemini Mock</title>
<style>
  body { margin: 0; padding: 24px; font-family: sans-serif; }
  #bg { height: 100px; background: #eef2ff; margin-bottom: 16px; padding: 12px; }
  textarea { width: 520px; height: 80px; font-size: 16px; display: block; margin-bottom: 12px; }
  button { padding: 10px 20px; font-size: 16px; }
</style></head><body>
<div id="bg">Non-editable banner area</div>
<textarea id="prompt" aria-label="Ask Gemini" placeholder="Ask Gemini"></textarea>
<button id="send" onclick="sendMsg()">Send Message</button>
<script>
function sendMsg(){
  const v = document.getElementById('prompt').value;
  fetch('/send',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:v})});
}
</script></body></html>"""
            else:
                html = """<!doctype html><html><head><title>YouTube Mock</title></head>
<body><h1>YouTube Mock</h1><button onclick="void(0)">Subscribe</button></body></html>"""

            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            payload = json.loads(raw)
            if self.path == "/click":
                events["clicks"].append(payload.get("id"))
            elif self.path == "/send":
                events["sends"].append(payload.get("text"))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{port}", events
    finally:
        server.shutdown()
        server.server_close()


def _launch_isolated_browser(browser_exe: str, urls: List[str], user_data_dir: str) -> subprocess.Popen[bytes]:
    cmd = [
        browser_exe,
        f"--user-data-dir={user_data_dir}",
        "--disable-gpu",
        "--disable-gpu-compositing",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-sync",
        "--new-window",
        "--window-size=1280,820",
        "--window-position=80,60",
        *urls,
    ]
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def test_chrome_grounding_e2e_all_scenarios(isolated_http_server):
    browser_exe = _find_chromium_binary()
    if not browser_exe:
        pytest.skip("No Chrome/Edge binary installed on this machine")

    from nexus_tools.automation_guard import guard_arm, guard_check_user_takeover, guard_disarm
    from nexus_tools.screen_probe import get_mark_cache
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t32_screen_probe import screen_probe
    from nexus_tools.win_driver.errors import (
        clear_input_cancel,
        clear_last_synthetic_cursor,
        enable_dpi_awareness,
        get_virtual_screen_bounds,
        is_input_cancelled,
        set_last_synthetic_cursor,
    )

    enable_dpi_awareness()
    base_url, events = isolated_http_server

    # ── Scenario A: 4-Card Shorts Grid (Click #3 & #4, NEVER #2) ───────────────
    tmp_dir_a = tempfile.mkdtemp(prefix="nexus_chrome_e2e_a_")
    proc_a = _launch_isolated_browser(browser_exe, [f"{base_url}/shorts"], tmp_dir_a)
    try:
        hwnd_a = _find_window_for_pid_tree(proc_a.pid, title_hint="Shorts Mock", timeout_s=15.0)
        assert hwnd_a is not None, "Isolated browser window for Scenario A did not appear"
        _bring_isolated_window_to_front(hwnd_a)
        time.sleep(1.0)
        # First UIA touch wakes Chromium's lazy renderer accessibility tree
        _bring_isolated_window_to_front(hwnd_a)
        screen_probe(action="controls", max_items=10)
        time.sleep(0.5)
        _bring_isolated_window_to_front(hwnd_a)

        t0 = time.perf_counter()
        som = json.loads(screen_probe(action="set_of_mark", max_elements=50))
        som_elapsed = time.perf_counter() - t0
        assert som["success"] is True
        assert som_elapsed < 2.5, f"set_of_mark took {som_elapsed:.2f}s (budget < 2.5s)"

        elements = som["result"]["elements"]
        mark_3 = next((e for e in elements if "Short 3: Coding" in e.get("name", "")), None)
        mark_4 = next((e for e in elements if "Short 4: Gaming" in e.get("name", "")), None)
        assert mark_3 is not None, f"Short 3 not indexed in SoM: {[e.get('name') for e in elements]}"
        assert mark_4 is not None, f"Short 4 not indexed in SoM: {[e.get('name') for e in elements]}"

        mark_4_full = get_mark_cache()["mark_map"].get(mark_4["mark_id"]) or next(
            (e for e in get_mark_cache()["mark_map"].values() if "Short 4: Gaming" in e.get("name", "")),
            mark_4,
        )
        res3 = json.loads(desktop_automation(action="click_mark", mark_id=mark_3["mark_id"]))
        assert res3["success"] is True

        vx, vy, vw, vh = get_virtual_screen_bounds()
        norm_x4 = int(round(((mark_4_full["cx"] - vx) / max(1, vw - 1)) * 999))
        norm_y4 = int(round(((mark_4_full["cy"] - vy) / max(1, vh - 1)) * 999))
        res4 = json.loads(
            desktop_automation(
                action="click",
                x=norm_x4,
                y=norm_y4,
                coord_space="normalized_1000",
                allow_ungrounded=True,
            )
        )
        assert res4["success"] is True
        time.sleep(0.5)

        assert "short-3" in events["clicks"], f"Expected short-3 click, got {events['clicks']}; mark3={mark_3} res3={res3} mark4={mark_4} res4={res4}"
        assert "short-4" in events["clicks"], f"Expected short-4 click, got {events['clicks']}"
        assert "short-2" not in events["clicks"], f"Must NEVER hit short-2, got {events['clicks']}"
    finally:
        _kill_pid_tree(proc_a.pid)
        shutil.rmtree(tmp_dir_a, ignore_errors=True)

    # ── Scenario B & C: Gemini Chat + Non-Editable Honesty + Multi-Tab Close + stale_target ──
    tmp_dir_bc = tempfile.mkdtemp(prefix="nexus_chrome_e2e_bc_")
    proc_bc = _launch_isolated_browser(
        browser_exe,
        [f"{base_url}/gemini", f"{base_url}/youtube"],
        tmp_dir_bc,
    )
    try:
        hwnd_bc = _find_window_for_pid_tree(proc_bc.pid, title_hint="Mock", timeout_s=15.0)
        assert hwnd_bc is not None, "Isolated browser window for Scenario B/C did not appear"
        _bring_isolated_window_to_front(hwnd_bc)
        time.sleep(1.2)
        # Wake Chromium's lazy renderer accessibility tree and ensure Gemini Mock tab is active
        _bring_isolated_window_to_front(hwnd_bc)
        screen_probe(action="controls", max_items=10)
        time.sleep(0.5)
        _bring_isolated_window_to_front(hwnd_bc)
        desktop_automation(action="click_control", target='{"Name": "Gemini Mock", "Role": "TabItem"}')
        time.sleep(0.3)

        # Scenario B1: Non-editable background click -> type must report verified=False with warning
        import ctypes
        import ctypes.wintypes as w_types

        win_rect = w_types.RECT()
        ctypes.windll.user32.GetWindowRect(hwnd_bc, ctypes.byref(win_rect))
        desktop_automation(
            action="click",
            x=win_rect.left + 180,
            y=win_rect.top + 160,
            coord_space="pixels",
            allow_ungrounded=True,
        )
        bad_type = json.loads(desktop_automation(action="type", text="MissedPrompt"))
        assert bad_type["success"] is False
        assert bad_type["verified"] is False
        assert "not an editable" in (bad_type.get("error") or "").lower()

        # Scenario B2: Grounded click Ask Gemini -> type -> Send Message
        _bring_isolated_window_to_front(hwnd_bc)
        som_b = json.loads(screen_probe(action="set_of_mark", max_elements=50))
        assert som_b["success"] is True
        ask_mark = next((e for e in som_b["result"]["elements"] if "Ask Gemini" in e.get("name", "")), None)
        assert ask_mark is not None, f"Ask Gemini textarea not found: {som_b['result']['elements']}"
        click_ask = json.loads(desktop_automation(action="click_mark", mark_id=ask_mark["mark_id"]))
        assert click_ask["success"] is True

        typed = json.loads(desktop_automation(action="type", text="Hello Gemini Grounded"))
        assert typed["success"] is True
        assert typed["verified"] is True
        assert typed["post_state"].get("focused_after") is not None
        assert len(typed["post_state"].get("active_controls", [])) > 0

        send_res = json.loads(desktop_automation(action="click_control", target="Send Message"))
        assert send_res["success"] is True
        time.sleep(0.5)
        assert "Hello Gemini Grounded" in events["sends"], f"Expected sent message, got {events['sends']}"

        # Scenario C1: click_control JSON parsing + mark_id auto-routing
        json_tab_res = json.loads(
            desktop_automation(
                action="click_control",
                target='{"Name": "YouTube Mock", "Role": "TabItem"}',
            )
        )
        assert json_tab_res["success"] is True
        time.sleep(0.3)

        som_c = json.loads(screen_probe(action="set_of_mark", max_elements=50))
        yt_tab = next((e for e in som_c["result"]["elements"] if e.get("name") == "YouTube Mock"), None)
        if yt_tab is None:
            time.sleep(0.4)
            som_c = json.loads(screen_probe(action="set_of_mark", max_elements=50))
            yt_tab = next((e for e in som_c["result"]["elements"] if e.get("name") == "YouTube Mock"), None)
        assert yt_tab is not None
        auto_route_res = json.loads(desktop_automation(action="click_control", mark_id=yt_tab["mark_id"]))
        assert auto_route_res["success"] is True

        # Scenario C2: stale_target refusal when cached mark contradicts live ElementFromPoint
        cache = get_mark_cache()
        gemini_close_mark = next(
            (e for e in cache["mark_map"].values() if "Close Gemini Mock" in e.get("name", "")),
            None,
        )
        assert gemini_close_mark is not None, f"Annotated 'Close Gemini Mock' missing: {list(cache['mark_map'].values())}"
        orig_cx, orig_cy = gemini_close_mark["cx"], gemini_close_mark["cy"]
        # Point the cached 'Close Gemini Mock' mark at the 'YouTube Mock' tab coordinates
        yt_tab_full = cache["mark_map"].get(yt_tab["mark_id"]) or next(
            (e for e in cache["mark_map"].values() if e.get("name") == "YouTube Mock"),
            None,
        )
        assert yt_tab_full is not None, f"YouTube Mock missing from mark_map: {list(cache['mark_map'].values())}"
        gemini_close_mark["cx"] = yt_tab_full["cx"]
        gemini_close_mark["cy"] = yt_tab_full["cy"]
        try:
            stale_res = json.loads(desktop_automation(action="click_mark", mark_id=gemini_close_mark["id"]))
        finally:
            gemini_close_mark["cx"] = orig_cx
            gemini_close_mark["cy"] = orig_cy
        assert stale_res["success"] is False
        assert stale_res.get("stale_target") is True
        assert stale_res.get("verified") is False
        assert len(stale_res.get("active_controls", [])) > 0

        # Scenario C3: Exact tab close ("Close Gemini Mock" closes Gemini, keeps YouTube open)
        close_gem = json.loads(desktop_automation(action="click_control", target="Close Gemini Mock"))
        assert close_gem["success"] is True
        time.sleep(0.4)
        after_close = json.loads(screen_probe(action="controls", max_items=40))
        names_after = [c.get("name", "") for c in after_close["result"]["controls"]]
        assert not any("Gemini Mock" in n for n in names_after), f"Gemini Mock should be closed: {names_after}"
        assert any("YouTube Mock" in n for n in names_after), f"YouTube Mock should remain open: {names_after}"
    finally:
        _kill_pid_tree(proc_bc.pid)
        shutil.rmtree(tmp_dir_bc, ignore_errors=True)

    # ── Scenario D: Human Mouse-Takeover Auto-Pause ────────────────────────────
    import ctypes

    clear_input_cancel()
    guard_arm()
    try:
        ctypes.windll.user32.SetCursorPos(120, 120)
        set_last_synthetic_cursor(120, 120)
        assert guard_check_user_takeover() is False

        # Simulate human moving physical mouse >45px away
        ctypes.windll.user32.SetCursorPos(260, 260)
        assert guard_check_user_takeover() is True
        assert is_input_cancelled() is True
    finally:
        clear_input_cancel()
        clear_last_synthetic_cursor()
        guard_disarm()
