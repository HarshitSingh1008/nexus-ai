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
        desktop_automation(action="hotkey", text="ctrl+a")
        desktop_automation(action="key_press", text="delete")
        time.sleep(0.05)
        res = json.loads(desktop_automation(action="close", app="notepad"))
        if res.get("success"):
            return
        desktop_automation(action="hotkey", text="alt+n")
        time.sleep(0.2)


def test_live_windows_11_notepad_e2e_gauntlet():
    from nexus_tools.screen_probe import find_window_by_app, get_foreground_window_info
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t23_open_application import open_application

    try:
        # 1. Launch & Auto-Focus Real Notepad
        open_res = json.loads(open_application("notepad"))
        assert open_res["success"] is True, f"open_application failed: {open_res}"
        assert open_res["verified"] is True
        fg = get_foreground_window_info()
        assert "notepad" in str(fg.get("title", "")).lower() or "notepad" in str(
            fg.get("process_name", "")
        ).lower(), f"Expected Notepad foreground after launch, got: {fg}"

        # 2. Focus-Steal Recovery + Exact 52-char Text Verification
        shell_hwnd = ctypes.windll.user32.GetShellWindow()
        if shell_hwnd:
            ctypes.windll.user32.SetForegroundWindow(shell_hwnd)
            time.sleep(0.15)

        sentence = "It was the best of times, it was the worst of times."
        assert len(sentence) == 52
        type_res = json.loads(desktop_automation(action="type", app="notepad", text=sentence))
        assert type_res["success"] is True, f"type failed: {type_res}"
        assert type_res["verified"] is True
        assert "foreground_title" in type_res.get("post_state", {})

        desktop_automation(action="hotkey", app="notepad", text="ctrl+a")
        copy_res = json.loads(desktop_automation(action="copy", app="notepad"))
        assert copy_res["success"] is True
        assert copy_res["result"] == sentence, (
            f"Expected exact 52-char readback {sentence!r}, got {copy_res['result']!r}"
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
