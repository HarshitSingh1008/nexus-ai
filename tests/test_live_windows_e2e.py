"""Automated unmocked Live Windows 11 E2E Gauntlet against real Notepad."""

from __future__ import annotations

import asyncio
import ctypes
import json
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

import pytest

if sys.platform != "win32":
    pytest.skip("Windows-only live E2E gauntlet", allow_module_level=True)

from nexus_tools.win_driver.errors import enable_dpi_awareness  # noqa: E402

enable_dpi_awareness()


def _close_all_notepad_cleanly() -> None:
    """Ensure zero leftover Notepad windows after test teardown."""
    from nexus_tools.screen_probe import find_window_by_app, focus_window_handle
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    for _ in range(5):
        hwnd = find_window_by_app("notepad")
        if not hwnd:
            return
        focus_window_handle(int(hwnd))
        time.sleep(0.1)
        desktop_automation(action="click_control", target="Don't save")
        desktop_automation(action="hotkey", text="ctrl+a")
        desktop_automation(action="key_press", text="delete")
        time.sleep(0.05)
        desktop_automation(action="close", app="notepad")
        time.sleep(0.15)
        desktop_automation(action="click_control", target="Don't save")
        time.sleep(0.25)
    import os
    import subprocess
    from pathlib import Path

    subprocess.run(["taskkill", "/IM", "Notepad.exe", "/F"], capture_output=True, check=False)
    time.sleep(0.4)
    tab_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.WindowsNotepad_8wekyb3d8bbwe" / "LocalState" / "TabState"
    if tab_dir.is_dir():
        for f in tab_dir.glob("*.bin"):
            try:
                f.unlink()
            except Exception:
                pass
    time.sleep(0.3)


def test_live_windows_11_notepad_e2e_gauntlet():
    from nexus_tools.screen_probe import find_window_by_app
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t23_open_application import open_application
    from nexus_tools.win_driver.uia_actions import _verify_foreground_window

    _close_all_notepad_cleanly()
    try:
        # 1. Launch & Auto-Focus Real Notepad
        open_res = json.loads(open_application("notepad"))
        assert open_res["success"] is True, f"open_application failed: {open_res}"
        assert open_res["verified"] is True
        fg = _verify_foreground_window()
        fg_info = fg.get("foreground") or {}
        assert "notepad" in str(fg_info.get("title", "")).lower() or "notepad" in str(
            fg_info.get("process", "")
        ).lower(), f"Expected Notepad foreground after launch, got: {fg}"

        # Clear any previously restored Windows 11 Notepad tab content before typing (allow WinUI 3 XAML mount on cold start)
        time.sleep(1.2)
        hwnd_np = find_window_by_app("notepad")
        if hwnd_np:
            from nexus_tools.screen_probe import focus_window_handle

            focus_window_handle(int(hwnd_np))
            time.sleep(0.15)
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        desktop_automation(action="key_press", app="notepad", text="backspace")
        time.sleep(0.15)

        # 2. Focus-Steal Recovery + Exact 52-char Text Verification
        shell_hwnd = ctypes.windll.user32.GetShellWindow()
        if shell_hwnd:
            ctypes.windll.user32.SetForegroundWindow(shell_hwnd)
            time.sleep(0.25)

        sentence = "It was the best of times, it was the worst of times."
        assert len(sentence) == 52
        type_res = json.loads(desktop_automation(action="type", app="notepad", text=sentence))
        assert type_res["success"] is True, f"type failed: {type_res}"
        assert type_res["verified"] is True
        assert "foreground_title" in type_res.get("post_state", {})

        time.sleep(0.15)
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        time.sleep(0.05)
        copy_res = json.loads(desktop_automation(action="copy", app="notepad"))
        assert copy_res["success"] is True
        assert copy_res["result"] == sentence, (
            f"Expected exact 52-char readback {sentence!r}, got {copy_res['result']!r} | type_res={type_res} | copy_res={copy_res}"
        )

        # 3. Long Multiline Paste Verification
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        desktop_automation(action="key_press", app="notepad", text="delete")
        time.sleep(0.05)

        multiline = "Line 1: Nexus AI\nLine 2: 100% Atomic & Exact!\nLine 3: Ready for production."
        paste_res = json.loads(desktop_automation(action="type", app="notepad", text=multiline))
        assert paste_res["success"] is True, f"multiline type failed: {paste_res}"

        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        copy_multi = json.loads(desktop_automation(action="copy", app="notepad"))
        assert copy_multi["success"] is True
        normalized = str(copy_multi["result"]).replace("\r\n", "\n")
        assert normalized == multiline, f"Multiline mismatch: {normalized!r} != {multiline!r}"

        # 4. Windows 11 Wildcard Title Matching ('*Untitled - Notepad')
        max_res = json.loads(
            desktop_automation(
                action="maximize",
                window_title="*Untitled - Notepad",
                app="notepad",
            )
        )
        assert max_res["success"] is True, f"maximize failed: {max_res}"

        # 5. Clean Teardown
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        desktop_automation(action="key_press", app="notepad", text="delete")
        time.sleep(0.05)
        close_res = json.loads(desktop_automation(action="close", app="notepad"))
        assert close_res["success"] is True, f"close failed: {close_res}"
        time.sleep(0.2)
        assert find_window_by_app("notepad") is None, "Notepad window still open after close"
    finally:
        _close_all_notepad_cleanly()


@pytest.mark.asyncio
async def test_live_20_cycle_accelerated_rollover_sanity():
    from nexus_brain.live_config import LiveRuntimeConfig, LiveSessionCallbacks
    from nexus_brain.live_session import GeminiLiveSession

    statuses: list[dict] = []

    class FakeSession:
        def __init__(self):
            self.closed = False

        async def send_realtime_input(self, **kw):
            await asyncio.sleep(0)

        async def send_client_content(self, **kw):
            await asyncio.sleep(0)

        async def send_tool_response(self, **kw):
            await asyncio.sleep(0)

        async def receive(self):
            while not self.closed:
                await asyncio.sleep(0.005)
                if False:
                    yield None

        async def close(self):
            self.closed = True

    class FakeCM:
        async def __aenter__(self):
            return FakeSession()

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class FakeClient:
        def __init__(self, **kw):
            self.aio = SimpleNamespace(live=SimpleNamespace(connect=lambda **c_kw: FakeCM()))

    cfg = LiveRuntimeConfig(api_key="test-key", enabled=True)
    cbs = LiveSessionCallbacks(on_status=lambda p: statuses.append(dict(p)))

    with (
        patch("nexus_brain.live_session.genai", SimpleNamespace(Client=FakeClient)),
        patch("nexus_brain.live_session.build_live_connect_config", return_value={}),
        patch.object(GeminiLiveSession, "_ensure_output_stream", return_value=None),
        patch.object(GeminiLiveSession, "_stop_output_stream", return_value=None),
        patch("nexus_audio.capture.get_audio_capture", side_effect=RuntimeError("headless")),
    ):
        sess = GeminiLiveSession(config=cfg, callbacks=cbs)
        sess._setup_ready.set()
        for cycle in range(20):
            assert await sess.start() is True
            assert sess.connected is True
            await sess.hold_activity("down")
            await sess.hold_activity("up")
            await sess._handle_disconnect(RuntimeError(f"rollover-{cycle}"))
            assert sess.connected is False
        assert await sess.start() is True
        await sess.hold_activity("down")
        await sess.hold_activity("up")
        await sess.stop()
        assert len(statuses) >= 20


def _close_calculator_cleanly() -> None:
    from nexus_tools.screen_probe import find_window_by_app
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    for _ in range(4):
        if not find_window_by_app("calculator"):
            return
        desktop_automation(action="close", app="calculator")
        time.sleep(0.25)


@pytest.mark.asyncio
async def test_live_windows_11_uwp_calculator_dpi_and_uia():
    from nexus_tools.registry import get_tool_registry
    from nexus_tools.screen_probe import find_window_by_app
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t23_open_application import open_application
    from nexus_tools.win_driver.errors import get_virtual_screen_bounds

    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    _close_calculator_cleanly()
    try:
        open_res = json.loads(open_application("calculator"))
        assert open_res["success"] is True, f"Calculator launch failed: {open_res}"
        time.sleep(0.6)

        vx, vy, vw, vh = get_virtual_screen_bounds()
        som_res = json.loads(await reg.execute("screen_probe", {"action": "set_of_mark"}))
        assert som_res["success"] is True, som_res
        ctrl_res = json.loads(
            await reg.execute("screen_probe", {"action": "controls", "include_text": True, "max_items": 80})
        )
        assert ctrl_res["success"] is True, ctrl_res
        controls = (ctrl_res.get("result") or {}).get("controls") or []
        assert len(controls) > 0, "Expected UIA controls on Calculator"
        for c in controls[:20]:
            if "cx" in c and "cy" in c:
                assert vx <= int(c["cx"]) <= vx + vw
                assert vy <= int(c["cy"]) <= vy + vh

        # Click 7 + 5 = using real Calculator UIA control names
        for btn_name in ("Seven", "Plus", "Five", "Equals"):
            res = json.loads(
                desktop_automation(action="click_control", target=btn_name, app="calculator")
            )
            assert res["success"] is True, f"Failed clicking Calculator button {btn_name}: {res}"
            time.sleep(0.1)

        after_ctrl = json.loads(
            await reg.execute("screen_probe", {"action": "controls", "include_text": True, "max_items": 80})
        )
        assert after_ctrl["success"] is True
        all_text = json.dumps(after_ctrl)
        assert "12" in all_text, f"Expected '12' in Calculator UIA controls, got: {all_text[:500]}"

        close_res = json.loads(desktop_automation(action="close", app="calculator"))
        assert close_res["success"] is True, close_res
        time.sleep(0.3)
        assert find_window_by_app("calculator") is None
    finally:
        _close_calculator_cleanly()


@pytest.mark.asyncio
async def test_live_concurrent_cancelled_notepad_typing():
    from nexus_tools.registry import get_tool_registry
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t23_open_application import open_application

    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    token = "NEXUS_ATOMIC_OK|"
    _close_all_notepad_cleanly()
    try:
        open_res = json.loads(open_application("notepad"))
        assert open_res["success"] is True
        time.sleep(0.6)
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        desktop_automation(action="key_press", app="notepad", text="backspace")
        time.sleep(0.1)

        t1 = asyncio.create_task(
            reg.execute("desktop_automation", {"action": "type", "app": "notepad", "text": token})
        )
        t2 = asyncio.create_task(
            reg.execute("desktop_automation", {"action": "type", "app": "notepad", "text": token})
        )
        t3 = asyncio.create_task(
            reg.execute("desktop_automation", {"action": "type", "app": "notepad", "text": token})
        )
        await asyncio.sleep(0.01)
        t2.cancel()
        await asyncio.gather(t1, t2, t3, return_exceptions=True)

        time.sleep(0.15)
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        time.sleep(0.05)
        copy_res = json.loads(desktop_automation(action="copy", app="notepad"))
        assert copy_res["success"] is True
        content = str(copy_res["result"] or "")
        assert len(content) > 0
        # Every character must belong to clean non-interleaved token segments
        remainder = content.replace(token, "")
        assert token.startswith(remainder) or remainder == "", (
            f"Interleaved/garbled Notepad text detected: {content!r}"
        )
        assert reg._ui_lock.locked() is False
    finally:
        _close_all_notepad_cleanly()


def test_live_multi_window_snapping_and_honest_close():
    from nexus_tools.screen_probe import find_window_by_app
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t23_open_application import open_application

    _close_all_notepad_cleanly()
    try:
        open_res = json.loads(open_application("notepad"))
        assert open_res["success"] is True
        time.sleep(0.6)
        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        desktop_automation(action="key_press", app="notepad", text="backspace")
        time.sleep(0.1)

        for act in ("snap_left", "maximize", "minimize", "restore"):
            kwargs = {"action": act, "app": "notepad"}
            if act == "maximize":
                kwargs["window_title"] = "*Untitled - Notepad"
            res = json.loads(desktop_automation(**kwargs))
            assert res["success"] is True, f"{act} failed: {res}"
            time.sleep(0.15)

        # Type unsaved text -> close should honestly reject when Save dialog blocks
        desktop_automation(action="type", app="notepad", text="unsaved_prompt_check")
        close_blocked = json.loads(desktop_automation(action="close", app="notepad"))
        if not close_blocked.get("success"):
            assert "did not close" in str(close_blocked.get("error", "")).lower()
            desktop_automation(action="click_control", target="Don't save", app="notepad")
            time.sleep(0.3)
            if find_window_by_app("notepad"):
                desktop_automation(action="hotkey", text="alt+n")
                time.sleep(0.25)
            if find_window_by_app("notepad"):
                desktop_automation(action="key_press", text="escape")
                desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
                desktop_automation(action="key_press", app="notepad", text="backspace")
                desktop_automation(action="close", app="notepad")
                time.sleep(0.25)
        assert find_window_by_app("notepad") is None
    finally:
        _close_all_notepad_cleanly()


@pytest.mark.asyncio
async def test_live_frozen_exe_ws_controls_and_leak_check():
    import pathlib
    import subprocess
    import psutil
    import websockets

    exe_path = pathlib.Path(r"E:\Codes\nexus-ai\dist\NexusAI\NexusAI.exe")
    if not exe_path.exists():
        pytest.skip("Frozen NexusAI.exe not built")

    # Ensure clean slate before launching frozen exe
    for p in psutil.process_iter(["name"]):
        if (p.info.get("name") or "").lower() == "nexusai.exe":
            try:
                p.terminate()
                p.wait(timeout=3)
            except Exception:
                pass

    stderr_log = pathlib.Path.home() / ".nexus_ai" / "logs" / "webview_stderr.log"
    baseline_len = len(stderr_log.read_text(encoding="utf-8", errors="replace")) if stderr_log.exists() else 0

    proc = subprocess.Popen([str(exe_path)])
    try:
        # Wait up to 25s for WS server to accept connection
        ws = None
        deadline = time.monotonic() + 25.0
        while time.monotonic() < deadline:
            try:
                ws = await websockets.connect("ws://127.0.0.1:8765/nexus/overlay", open_timeout=2)
                break
            except Exception:
                await asyncio.sleep(0.5)
        assert ws is not None, "Frozen NexusAI.exe WS server did not come up within 25s"

        async def _recv_type(expected_type: str, timeout_s: float = 8.0, require_timestamp: bool = False) -> dict:
            end_t = time.monotonic() + timeout_s
            while time.monotonic() < end_t:
                raw = await asyncio.wait_for(ws.recv(), timeout=max(0.5, end_t - time.monotonic()))
                data = json.loads(raw)
                if data.get("type") == expected_type:
                    if require_timestamp and "timestamp" not in data:
                        continue
                    return data
            raise AssertionError(f"Did not receive {expected_type} within {timeout_s}s")

        try:
            await ws.send(json.dumps({"type": "ping"}))
            await _recv_type("pong")

            await ws.send(json.dumps({"type": "get_live_status"}))
            ls = await _recv_type("live_status")
            assert "connected" in ls
            # Wait briefly for Live session to finish connecting if still booting
            for _ in range(12):
                if ls.get("connected"):
                    break
                await asyncio.sleep(0.5)
                await ws.send(json.dumps({"type": "get_live_status"}))
                ls = await _recv_type("live_status")

            await ws.send(json.dumps({"type": "get_models"}))
            await _recv_type("models")

            await ws.send(json.dumps({"type": "get_layers"}))
            await _recv_type("layers_snapshot")

            await ws.send(json.dumps({"type": "control", "action": "screen_vision:toggle"}))
            vs1 = await _recv_type("vision_status", require_timestamp=True)
            await ws.send(json.dumps({"type": "ping"}))
            await _recv_type("pong")
            await ws.send(json.dumps({"type": "control", "action": "screen_vision:toggle"}))
            vs2 = await _recv_type("vision_status", require_timestamp=True)
            assert vs1.get("enabled") != vs2.get("enabled")

            await ws.send(json.dumps({"type": "toggle_private_mode"}))
            pm1 = await _recv_type("live_status")
            await asyncio.sleep(0.2)
            await ws.send(json.dumps({"type": "ping"}))
            await _recv_type("pong")
            await ws.send(json.dumps({"type": "toggle_private_mode"}))
            pm2 = await _recv_type("live_status")
            assert pm1.get("private_mode") is True and pm1.get("connected") is False
            assert pm2.get("private_mode") is False

            await ws.send(json.dumps({"type": "get_knowledge_graph"}))
            await _recv_type("knowledge_graph")

            await ws.send(json.dumps({"type": "get_approvals"}))
            await _recv_type("approval_requests")

            # Single-instance check: second NexusAI.exe exits cleanly with rc=0
            dup = subprocess.run([str(exe_path)], capture_output=True, text=True, timeout=15)
            assert dup.returncode == 0
            assert "already running" in (dup.stdout or "").lower()

            # Resource leak check across 20 rapid WS roundtrips
            p_info = psutil.Process(proc.pid)
            rss_start = p_info.memory_info().rss / (1024 * 1024)
            handles_start = p_info.num_handles()
            for _ in range(20):
                await ws.send(json.dumps({"type": "ping"}))
                await _recv_type("pong")
                await ws.send(json.dumps({"type": "get_live_status"}))
                await _recv_type("live_status")
            rss_end = p_info.memory_info().rss / (1024 * 1024)
            handles_end = p_info.num_handles()
            threads_end = p_info.num_threads()
            print(
                f"\n[TELEMETRY] NexusAI.exe RSS={rss_end:.1f}MB (delta={rss_end - rss_start:+.1f}MB), "
                f"threads={threads_end}, handles={handles_end} (delta={handles_end - handles_start:+d})"
            )
            assert (handles_end - handles_start) < 200
            assert (rss_end - rss_start) < 150.0
        finally:
            await ws.close()

        if stderr_log.exists():
            new_stderr = stderr_log.read_text(encoding="utf-8", errors="replace")[baseline_len:]
            assert "Traceback" not in new_stderr, f"New traceback in webview_stderr.log:\n{new_stderr}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        for p in psutil.process_iter(["name"]):
            if (p.info.get("name") or "").lower() == "nexusai.exe":
                try:
                    p.kill()
                except Exception:
                    pass


def test_live_portaudio_streams_and_barge_in(caplog):
    import logging
    from nexus_audio.capture import get_audio_capture
    from nexus_brain.live_config import LiveRuntimeConfig
    from nexus_brain.live_session import GeminiLiveSession

    cap = get_audio_capture()
    cap.ensure_started()
    sess = GeminiLiveSession(config=LiveRuntimeConfig(api_key="test-key", enabled=True))
    with caplog.at_level(logging.WARNING, logger="nexus.live"):
        sess._ensure_output_stream()
        # Enqueue 0.5s of quiet 24kHz PCM16 mono
        sess.enqueue_audio(b"\x00\x00" * 12000)
        time.sleep(0.2)
        t0 = time.perf_counter()
        sess.flush_playback()
        barge_ms = (time.perf_counter() - t0) * 1000.0
        print(f"\n[TELEMETRY] PortAudio flush_playback={barge_ms:.2f}ms")
        assert barge_ms < 150.0
        # 2.5s of idle silence must emit ZERO output underflow WARNING logs
        time.sleep(2.5)
        sess._stop_output_stream()
    underflow_warnings = [r for r in caplog.records if "output callback status" in r.getMessage().lower()]
    assert len(underflow_warnings) == 0, f"Unexpected idle underflow warnings: {underflow_warnings}"
