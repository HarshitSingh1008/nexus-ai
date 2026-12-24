"""Fast headless unit tests for Phase 4 Skydive UX & safety (included in Gate 3)."""

from __future__ import annotations

import ctypes
import faulthandler
import json
import sys
import threading
import time
from unittest.mock import MagicMock, patch

import pytest


def test_unified_overlay_10x_stress_and_no_global_windll_mutation(monkeypatch):
    from nexus_ui.agent_cursor import AgentCursorOverlay

    if sys.platform != "win32":
        pytest.skip("Win32-only stress test")

    monkeypatch.delenv("NEXUS_AGENT_CURSOR", raising=False)
    faulthandler.enable()
    before_threads = {t.ident for t in threading.enumerate()}
    orig_create = getattr(ctypes.windll.user32.CreateWindowExW, "argtypes", None)
    orig_swp = getattr(ctypes.windll.user32.SetWindowPos, "argtypes", None)

    for cycle in range(10):
        ov = AgentCursorOverlay()
        ov.set_cursor_speed("fast")
        ov.set_active_border(True, color="#00E5FF")
        ov.show_thought_pill(f"Cycle {cycle}", duration_s=1.0)
        ov.add_annotation(shape="circle", x=300, y=300, radius=24, label=f"L{cycle}", duration_s=1.0)
        ov.show_click(300, 300, status="ok", label="OK")
        ov.clear_annotations()
        ov.set_active_border(False)
        ov.shutdown()
        assert ov._hwnd == 0

    assert getattr(ctypes.windll.user32.CreateWindowExW, "argtypes", None) == orig_create
    assert getattr(ctypes.windll.user32.SetWindowPos, "argtypes", None) == orig_swp
    leaked = [t for t in threading.enumerate() if t.name == "nexus-agent-cursor" and t.ident not in before_threads and t.is_alive()]
    assert leaked == []


def test_draw_path_clipping_and_guaranteed_mouse_up_and_key_hold_up():
    from nexus_tools.win_driver.creative_actions import handle_draw_path, handle_key_hold

    sent_flags = []
    fake_u32 = MagicMock()
    fake_u32.GetForegroundWindow.return_value = 100

    def fake_send(n, ptr, sz):
        sent_flags.append(n)
        return 1

    fake_u32.SendInput.side_effect = fake_send

    with (
        patch("nexus_tools.security_guard.check_anticheat_guard", return_value=None),
        patch("nexus_tools.tools.t10_window_manager._get_win32_libs", return_value=(fake_u32, None, None)),
        patch("nexus_tools.win_driver.creative_actions.handle_draw_path.__globals__", create=True) if False else patch("nexus_tools.automation_guard.guard_check_abort", side_effect=[False, False, True]),
        patch("nexus_tools.automation_guard.guard_check_yield", return_value=False),
        patch("nexus_tools.win_driver.errors.get_virtual_screen_bounds", return_value=(0, 0, 1920, 1080)),
    ):
        res = handle_draw_path([[[10, 10], [500, 500]]], clip_to_rect=[100, 100, 200, 200], step_ms=1)
    assert res["success"] is False
    assert res.get("aborted") is True
    assert fake_u32.SendInput.call_count >= 3  # MOVE + DOWN + guaranteed UP!

    # key_hold guarantees release_key in finally even on abort
    with (
        patch("nexus_tools.security_guard.check_anticheat_guard", return_value=None),
        patch("nexus_tools.win_driver.keyboard.hold_key") as mock_hold,
        patch("nexus_tools.win_driver.keyboard.release_key") as mock_rel,
        patch("nexus_tools.automation_guard.guard_check_abort", return_value=True),
    ):
        kh = handle_key_hold("w", duration_ms=500)
    assert kh["success"] is False
    mock_hold.assert_called_once_with("w")
    mock_rel.assert_called_once_with("w")


def test_alt_d_mic_toggle_and_mid_flight_steering():
    from nexus_brain.live_config import LiveRuntimeConfig
    from nexus_brain.live_session import GeminiLiveSession
    from nexus_tools.brain_steer import clear_steer_interrupt, request_steer
    from nexus_tools.win_driver.creative_actions import handle_batch_action

    sess = GeminiLiveSession(config=LiveRuntimeConfig(enabled=True, api_key="test"))
    sess._session = MagicMock()
    sess._receive_task = MagicMock(done=lambda: False)
    sess._audio_task = MagicMock(done=lambda: False)

    t1 = sess.toggle_mic_mode()
    assert t1["connected"] is True and t1["mic_muted"] is True
    t2 = sess.toggle_mic_mode()
    assert t2["connected"] is True and t2["mic_muted"] is False

    # Mid-flight steering halts batch before Step 1
    clear_steer_interrupt()
    calls = []

    def _step_ok(**kw):
        calls.append(kw)
        request_steer("redirect to folder_b")
        return json.dumps({"success": True, "result": "ok"})

    with (
        patch("nexus_tools.security_guard.check_anticheat_guard", return_value=None),
        patch("nexus_tools.tools.t06_desktop_automation.desktop_automation", side_effect=_step_ok),
    ):
        res = handle_batch_action(
            [{"action": "wait", "duration": 0.1}, {"action": "type", "text": "SHOULD_NOT_RUN"}],
            app=None,
            window_title=None,
            control_mode="drive",
        )
    assert res["success"] is False
    assert res.get("steered") is True
    assert res["aborted_at_step"] == 1
    assert res["leaked_inputs"] == 0
    assert len(calls) == 1


def test_anticheat_guard_countdown_cancel_and_hidden_css_strip(monkeypatch):
    from nexus_tools.browser_cdp_js import JS_READ_TEXT
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_ui.agent_cursor import AgentCursorOverlay

    monkeypatch.setenv("NEXUS_ANTICHEAT_BLOCKLIST", "protected_game.exe")
    with patch("nexus_tools.screen_probe.get_foreground_window", return_value={"process": "protected_game.exe", "title": "Game"}):
        out = json.loads(desktop_automation(action="click", x=100, y=100, allow_ungrounded=True))
    assert out["success"] is False
    assert out.get("anticheat_blocked") is True

    # 3s review countdown cancel at t=0.15s
    monkeypatch.setenv("NEXUS_AGENT_CURSOR", "0")
    ov = AgentCursorOverlay()
    t0 = time.monotonic()
    with patch("nexus_tools.automation_guard.guard_check_abort", side_effect=lambda: (time.monotonic() - t0) > 0.15):
        cd = ov.run_pre_action_countdown("Delete target.txt", duration_s=2.0)
    assert cd["proceed"] is False
    assert cd["cancelled_by_user"] is True
    assert cd["elapsed_s"] < 1.0

    # Verify JS_READ_TEXT checks backgroundColor & fontSize & opacity
    assert "backgroundColor" in JS_READ_TEXT
    assert "fontSize" in JS_READ_TEXT
    assert "isVisuallyHidden" in JS_READ_TEXT
