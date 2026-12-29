"""Headless TDD regression tests for NEXUS AI v5.5.6."""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


def test_live_audio_output_fallback_ladder_and_retry_throttle():
    from nexus_brain.live_audio_output import LiveAudioOutput

    out = LiveAudioOutput()
    fake_devs = [
        {"index": 1, "name": "Speakers (Realtek)", "hostapi": "Windows WASAPI", "channels": 2, "default_samplerate": 48000, "is_default": True},
        {"index": 2, "name": "Speakers (Realtek)", "hostapi": "Windows DirectSound", "channels": 2, "default_samplerate": 44100, "is_default": True},
        {"index": 3, "name": "Speakers (Realtek)", "hostapi": "MME", "channels": 2, "default_samplerate": 44100, "is_default": True},
    ]

    class _FailStream:
        def __init__(self, **_kw):
            raise RuntimeError("PortAudio host error")

    with (
        patch("nexus_brain.live_audio_output.list_output_devices", return_value=fake_devs),
        patch.dict(sys.modules, {"sounddevice": SimpleNamespace(OutputStream=_FailStream)}),
    ):
        assert out.ensure_started() is False
        retry_at = out._next_start_retry_at
        assert retry_at > 0.0
        # Subsequent call within 5s cooldown must short-circuit without retrying PortAudio
        assert out.ensure_started() is False
        assert out._next_start_retry_at == retry_at


def test_open_application_chrome_prefers_real_window_not_debug_profile():
    from nexus_tools.tools.t23_open_application import open_application

    fake_win = SimpleNamespace(title="New Tab - Google Chrome", visible=True, isMinimized=False, restore=MagicMock(), activate=MagicMock())
    with patch("pygetwindow.getAllWindows", return_value=[fake_win]):
        res = json.loads(open_application("chrome"))
    assert res["success"] is True
    assert res["launch_method"] == "focus_existing"
    fake_win.activate.assert_called_once()


def test_agent_cursor_subtitle_accumulates_deltas_and_wraps_up_to_6_lines():
    from PIL import Image, ImageDraw
    from nexus_ui.agent_cursor import AgentCursor
    from nexus_ui.overlay_renderer import _wrap_subtitle_lines, render_fullscreen_overlay_bgra

    cur = AgentCursor()
    cur._ensure_thread = lambda: False
    cur.set_subtitle("nexus", "Hello ", reset=True)
    cur.set_subtitle("nexus", "world from ", reset=False)
    cur.set_subtitle("nexus", "Nexus AI.", reset=False, is_final=True)
    assert cur._subtitle["text"] == "Hello world from Nexus AI."
    assert cur._subtitle["is_final"] is True

    img = Image.new("RGBA", (900, 300), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    long_txt = " ".join(["word"] * 80)
    lines = _wrap_subtitle_lines(draw, long_txt, draw.getfont(), 220)
    assert 3 <= len(lines) <= 6

    raw = render_fullscreen_overlay_bgra(1280, 720, subtitle=cur._subtitle)
    assert len(raw) == 1280 * 720 * 4


def test_universal_cursor_wiring_across_desktop_actions():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with (
        patch("nexus_tools.tools.t06_desktop_automation.guard_check_abort", return_value=False),
        patch("nexus_tools.tools.t06_desktop_automation.guard_arm"),
        patch("nexus_tools.tools.t06_desktop_automation.guard_disarm"),
        patch("nexus_tools.security_guard.check_anticheat_guard", return_value=None),
        patch("nexus_tools.tools.t06_desktop_automation.check_target_uipi_elevated", return_value=None),
        patch("nexus_tools.tools.t06_desktop_automation.resolve_screen_coords", side_effect=lambda x, y, **_kw: (int(x), int(y))),
        patch("nexus_tools.tools.t06_desktop_automation.win32_move"),
        patch("nexus_tools.tools.t06_desktop_automation.handle_scroll_action", return_value={"result": "scrolled", "verified": True, "post_state": {}}),
        patch("nexus_ui.agent_cursor.get_agent_cursor") as mock_get_cur,
    ):
        cur = MagicMock()
        mock_get_cur.return_value = cur
        r_move = json.loads(desktop_automation(action="move", x=250, y=300, mode="drive"))
        r_scroll = json.loads(desktop_automation(action="scroll", x=400, y=500, scroll_amount=-3, mode="drive"))

    assert r_move["success"] is True
    assert r_scroll["success"] is True
    cur.show_move.assert_called_once_with(250, 300)
    cur.show_scroll.assert_called_once_with(400, 500, "down")
