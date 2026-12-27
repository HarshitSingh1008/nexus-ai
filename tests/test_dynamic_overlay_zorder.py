"""Regression tests for dynamic overlay Z-order, summon/demote IPC, and wake summon."""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


def test_overlay_config_defaults_always_on_top_false():
    from nexus_overlay.config import OverlayConfig

    cfg = OverlayConfig()
    assert cfg.always_on_top is False
    assert cfg.auto_summon_on_wake is True
    assert cfg.idle_demote_delay_sec == 2.0

    # Legacy config migration: always_on_top=True without auto_summon_on_wake migrates to False
    migrated = OverlayConfig.from_dict({"always_on_top": True})
    assert migrated.always_on_top is False


def test_summon_overlay_uses_topmost_and_noactivate():
    from nexus_ui import webview_app

    mock_user32 = MagicMock()
    mock_user32.IsIconic.return_value = 0
    mock_user32.IsWindowVisible.return_value = 1
    mock_user32.SetWindowPos.return_value = 1

    with patch("ctypes.windll", SimpleNamespace(user32=mock_user32), create=True):
        res = webview_app.summon_overlay(hwnd=12345)

    assert res["summoned"] is True
    mock_user32.SetWindowPos.assert_called_once()
    args, _ = mock_user32.SetWindowPos.call_args
    assert args[0] == 12345
    assert args[1] == -1  # HWND_TOPMOST
    assert args[6] & 0x0010  # SWP_NOACTIVATE


def test_demote_overlay_uses_notopmost_then_bottom_and_respects_lock():
    from nexus_ui import webview_app

    mock_user32 = MagicMock()
    mock_user32.SetWindowPos.return_value = 1

    with patch("ctypes.windll", SimpleNamespace(user32=mock_user32), create=True):
        locked = webview_app.demote_overlay(hwnd=12345, always_on_top=True)
        assert locked["demoted"] is False
        assert locked["reason"] == "always_on_top_locked"
        mock_user32.SetWindowPos.assert_not_called()

        res = webview_app.demote_overlay(hwnd=12345, always_on_top=False)
        assert res["demoted"] is True
        assert mock_user32.SetWindowPos.call_count == 2
        first_args, _ = mock_user32.SetWindowPos.call_args_list[0]
        second_args, _ = mock_user32.SetWindowPos.call_args_list[1]
        assert first_args[1] == -2  # HWND_NOTOPMOST
        assert second_args[1] == 1  # HWND_BOTTOM
        assert second_args[6] & 0x0010  # SWP_NOACTIVATE


def test_cross_process_summon_and_demote_ipc_roundtrip():
    from nexus_overlay.config import OverlayConfig
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    ws = OverlayWebSocketServer()
    enqueued = []
    ws._enqueue = lambda raw: enqueued.append(json.loads(raw)) or True

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._ws_server = ws
    integ._config = OverlayConfig(always_on_top=False, auto_summon_on_wake=True, idle_demote_delay_sec=2.0)
    integ._demote_timer = None
    integ._demote_lock = threading.Lock()

    integ.summon_overlay()
    integ.demote_overlay()

    assert [m["type"] for m in enqueued] == ["summon_overlay", "demote_overlay"]


def test_idle_schedules_demote_and_summon_cancels_pending_timer():
    from nexus_overlay.config import OverlayConfig
    from nexus_overlay.core_integration import OverlayIntegration

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._config = OverlayConfig(always_on_top=False, auto_summon_on_wake=True, idle_demote_delay_sec=0.25)
    integ._ws_server = MagicMock()
    integ._state_lock = threading.Lock()
    integ._current_state = "speaking"
    integ._wake_word_daemon = None
    integ._demote_timer = None
    integ._demote_lock = threading.Lock()

    integ.set_state("idle")
    assert integ._demote_timer is None

    # Explicit schedule_demote can still be cancelled by summon_overlay
    integ.schedule_demote()
    assert integ._demote_timer is not None
    integ.summon_overlay()
    assert integ._demote_timer is None
    time.sleep(0.3)
    integ._ws_server.send_demote_command.assert_not_called()
    integ._ws_server.send_summon_command.assert_called()


def test_wake_word_callback_summons_overlay_and_starts_voice_turn():
    from nexus_audio.wake_word import WakeWordEvent, WakeWordState
    from nexus_overlay.config import OverlayConfig
    from nexus_overlay.core_integration import OverlayIntegration

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._config = OverlayConfig(always_on_top=False, auto_summon_on_wake=True)
    integ._ws_server = MagicMock()
    integ._state_lock = threading.Lock()
    integ._current_state = "idle"
    integ._tts_engine = None
    integ._demote_timer = None
    integ._demote_lock = threading.Lock()

    fake_daemon = MagicMock()
    fake_daemon._callback = None
    captured_cb = {}
    fake_daemon.set_callback = lambda cb: captured_cb.setdefault("cb", cb)
    integ._wake_word_daemon = fake_daemon

    scheduled_coros = []
    integ._run_coro_threadsafe = lambda coro: scheduled_coros.append(coro)
    integ._process_text_input = MagicMock(return_value="coro")

    integ._hook_wake_word_callback()
    cb = captured_cb["cb"]

    cb(WakeWordEvent(type="wake", text="hey nexus", state=WakeWordState.WAKE_DETECTED))
    integ._ws_server.send_summon_command.assert_not_called()

    cb(WakeWordEvent(type="transcription", text="hey nexus open notepad", state=WakeWordState.IDLE))
    integ._process_text_input.assert_called_once_with("hey nexus open notepad", input_type="voice")
    assert len(scheduled_coros) == 1
