"""Unit & real isolated Chromium CDP end-to-end tests for browser_cdp.py."""

from __future__ import annotations

import ctypes
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import psutil
import pytest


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


def test_cdp_fallback_under_50ms_when_no_port_open(monkeypatch):
    from nexus_tools.browser_cdp import cdp_available_for_foreground

    free = _free_port()
    monkeypatch.setenv("NEXUS_CDP_PORT", str(free))
    t0 = time.perf_counter()
    with patch("nexus_tools.browser_cdp.is_foreground_chromium", return_value=(False, 0, "notepad.exe")):
        res = cdp_available_for_foreground(require_fg=True)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert res is None
    assert elapsed_ms < 50.0


@pytest.mark.asyncio
async def test_cdp_video_telemetry_and_auto_advance_state_machine():
    from nexus_brain.watchers import _probe_media_progress, watch_and_advance_media

    # Paused video must return None (never advance)
    with patch("nexus_tools.browser_cdp.cdp_get_video_telemetry", return_value={"found": True, "duration": 20.0, "currentTime": 19.8, "paused": True, "ended": False}):
        assert _probe_media_progress() is None

    # Playing 50% -> 0.5, 97% -> 0.97, ended -> 1.0
    with patch("nexus_tools.browser_cdp.cdp_get_video_telemetry", return_value={"found": True, "duration": 20.0, "currentTime": 10.0, "paused": False, "ended": False}):
        assert _probe_media_progress() == pytest.approx(0.5)
    with patch("nexus_tools.browser_cdp.cdp_get_video_telemetry", return_value={"found": True, "duration": 20.0, "currentTime": 19.5, "paused": False, "ended": False}):
        assert _probe_media_progress() == pytest.approx(0.975)

    # Loop wrap: 85% -> 5% triggers once; 50% alone never triggers
    seq = iter([0.50, 0.50, 0.85, 0.05, 0.50, 0.50, 0.97])
    advances = []
    done = await watch_and_advance_media(
        max_items=2,
        poll_s=0.03,
        cooldown_s=0.05,
        min_elapsed_s=0.05,
        timeout_s=1.5,
        progress_fn=lambda _r: next(seq, None),
        advance_fn=lambda: advances.append(1),
        fg_check_fn=lambda: True,
    )
    assert done == 2
    assert len(advances) == 2


def test_cdp_real_chromium_e2e(monkeypatch):
    if sys.platform != "win32":
        pytest.skip("Windows-only real Chromium CDP E2E")
    exe = _find_chromium()
    if not exe:
        pytest.skip("Chrome/Edge not installed")

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, *_a):
            return

        def do_GET(self):  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/tab1":
                body = "<!doctype html><html><head><title>Tab One</title></head><body><h1>Tab One</h1></body></html>"
            elif path == "/tab2":
                body = "<!doctype html><html><head><title>Tab Two</title></head><body><h1>Tab Two</h1></body></html>"
            else:
                body = """<!doctype html><html><head><title>CDP Test Page</title>
<style>#modal{position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:99;display:flex;align-items:center;justify-content:center;}
#box{background:#fff;padding:20px;}#ce{width:300px;height:40px;border:1px solid #333;}</style></head>
<body>
<div id="modal"><div id="box"><button id="dismiss" onclick="document.getElementById('modal').style.display='none'">Accept Notice</button></div></div>
<label for="prio">Priority</label>
<select id="prio"><option value="Low">Low</option><option value="High">High</option></select>
<input type="checkbox" id="agree" aria-label="Agree Terms" />
<div id="ce" role="textbox" contenteditable="true" aria-label="Draft Box">old broken draft</div>
<span id="status_badge" class="badge">SYSTEM READY</span>
<div id="alert_box" role="alert" style="display:none">Validation Error: Prefix required</div>
<button id="val_btn" onclick="document.getElementById('alert_box').style.display='block'">Validate</button>
<p>Reference token: ORDER_REF_7841 total $1,490</p>
<div style="height:1800px"></div>
<p id="bottom">Bottom Token: FINAL_999</p>
</body></html>"""
            raw = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
    srv_thread.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    cdp_port = _free_port()
    monkeypatch.setenv("NEXUS_CDP_PORT", str(cdp_port))
    prof_dir = tempfile.mkdtemp(prefix="nexus_cdp_test_")
    proc = subprocess.Popen(
        [
            exe,
            f"--remote-debugging-port={cdp_port}",
            f"--user-data-dir={prof_dir}",
            "--disable-gpu",
            "--disable-gpu-compositing",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-sync",
            "--new-window",
            "--window-size=1100,760",
            "--window-position=80,60",
            f"{base}/tab1",
            f"{base}/tab2",
            f"{base}/main",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        from nexus_tools.browser_cdp import (
            cdp_click,
            cdp_close_tab,
            cdp_find_element_rect,
            cdp_list_tabs,
            cdp_read_text,
            cdp_scroll,
            cdp_select_option,
            cdp_set_of_mark,
            cdp_switch_tab,
            cdp_type,
            list_tabs,
        )

        # Wait for CDP port & all 3 tabs with loaded titles
        deadline = time.perf_counter() + 12.0
        tabs = None
        while time.perf_counter() < deadline:
            tabs = list_tabs(cdp_port)
            if tabs and len(tabs) >= 3 and any("Tab One" in t["title"] for t in tabs) and any("CDP Test Page" in t["title"] for t in tabs):
                break
            time.sleep(0.2)
        assert tabs and len(tabs) >= 3

        # Find browser hwnd
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        hwnd = 0
        for _ in range(20):
            fg = int(u32.GetForegroundWindow() or 0)
            if fg:
                hwnd = fg
                break
            time.sleep(0.1)

        with patch("nexus_tools.browser_cdp.is_foreground_chromium", return_value=(True, hwnd, "chrome.exe")):
            # 1. Exact tab switch & close without touching siblings
            sw = cdp_switch_tab("Tab One")
            assert sw and sw["success"] is True
            cl = cdp_close_tab("Tab Two")
            assert cl and cl["success"] is True
            rem = cdp_list_tabs()["tabs"]
            assert any("Tab One" in t["title"] for t in rem)
            assert all("Tab Two" not in t["title"] for t in rem)

            assert cdp_switch_tab("CDP Test Page")["success"] is True
            time.sleep(0.15)

            # 2. Modal priority in set_of_mark + click dismiss
            som = cdp_set_of_mark(30)
            assert som and som["elements"][0]["in_modal"] is True
            assert "Accept Notice" in som["elements"][0]["name"]
            dis = cdp_click(mark_id=som["elements"][0]["id"])
            assert dis and dis["success"] is True

            # 3. <select> (via target, via mark_id -> click_control option, and SoM label hint) + checkbox toggle
            som_after = cdp_set_of_mark(30)
            sel_mark = next(e for e in som_after["elements"] if e["control_type"] == "combobox")
            assert "[select:" in sel_mark["name"] and "options:" in sel_mark["name"]
            foc_sel = cdp_click(mark_id=sel_mark["id"])
            assert foc_sel and foc_sel["success"] is True
            opt_sel = cdp_click(target="Low")
            assert opt_sel and opt_sel["success"] is True
            assert opt_sel["post_state"]["selected_text"] == "Low"
            sel = cdp_select_option(target="Priority", text="High")
            assert sel and sel["success"] is True
            assert sel["post_state"]["selected_value"] == "High"

            chk = cdp_click(target="Agree Terms")
            assert chk and chk["success"] is True
            assert chk["evidence"].get("toggle_changed") is True

            # 4. contenteditable clear & replace without touching document.body + append warning when clear_first=False
            tp = cdp_type("clean replacement text", target="Draft Box", clear_first=True)
            assert tp and tp["success"] is True
            assert tp["evidence"]["text_entered"] is True
            assert tp["evidence"]["cleared"] is True
            assert tp["evidence"]["text_before"] == "old broken draft"
            assert tp["evidence"]["text_after"] == "clean replacement text"
            tp_app = cdp_type(" + extra", target="Draft Box", clear_first=False)
            assert tp_app and "clear_first=True" in tp_app.get("note", "")

            # 5. Non-interactive badge rect lookup for zero-click annotate + inline alert surfacing on cdp_click
            badge = cdp_find_element_rect("SYSTEM READY")
            assert badge and badge["px"] > 0 and badge["py"] > 0 and badge["tag"] == "span"
            val_clk = cdp_click(target="Validate")
            assert val_clk and "Validation Error: Prefix required" in val_clk.get("validation_error", "")
            assert val_clk["verified"] is False
            assert "Validation Error: Prefix required" in val_clk["post_state"].get("visible_alerts", "")

            # 6. Exact innerText extraction preserving underscores & currency + scroll
            txt = cdp_read_text()
            assert txt and "ORDER_REF_7841" in txt["text"]
            assert "$1,490" in txt["text"]
            sc = cdp_scroll(-20)
            assert sc and sc["success"] is True
            assert sc["post_state"]["scroll_y"] > 0
            assert "FINAL_999" in cdp_read_text()["text"]
    finally:
        try:
            p = psutil.Process(proc.pid)
            for ch in p.children(recursive=True):
                ch.kill()
            p.kill()
            p.wait(timeout=4)
        except Exception:
            pass
        srv.shutdown()
        import shutil

        shutil.rmtree(prof_dir, ignore_errors=True)
