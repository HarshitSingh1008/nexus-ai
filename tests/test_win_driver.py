"""Standalone unit tests for nexus_tools/win_driver (100% mocked, zero GUI windows)."""

from __future__ import annotations

import ctypes
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def test_errors_virtual_screen_coordinate_mapping():
    from nexus_tools.win_driver.errors import get_virtual_screen_bounds, to_absolute_mouse_coords

    fake_user32 = MagicMock()
    fake_user32.GetSystemMetrics.side_effect = lambda idx: {76: -1920, 77: 0, 78: 3840, 79: 1080}[idx]
    with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
        bounds = get_virtual_screen_bounds()
    assert bounds == (-1920, 0, 3840, 1080)
    assert to_absolute_mouse_coords(-1920, 0, bounds=bounds) == (0, 0)
    assert to_absolute_mouse_coords(0, 540, bounds=bounds) == (32767, 32767)
    assert to_absolute_mouse_coords(5000, 5000, bounds=bounds) == (65535, 65535)


def test_mouse_click_uipi_drag_and_scroll():
    from nexus_tools.win_driver.errors import UIPIBlockedError
    from nexus_tools.win_driver.mouse import win32_click_at, win32_drag, win32_scroll

    fake_user32 = MagicMock()
    fake_user32.GetSystemMetrics.side_effect = lambda idx: {76: 0, 77: 0, 78: 1920, 79: 1080}[idx]
    fake_user32.GetCursorPos.return_value = 1
    fake_user32.SendInput.return_value = 0  # simulate UIPI drop

    with (
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch("time.sleep"),
    ):
        with pytest.raises(UIPIBlockedError):
            win32_click_at(100, 200)

        fake_user32.SendInput.reset_mock()
        fake_user32.SendInput.return_value = 1
        win32_drag(10, 20, 300, 400, duration_ms=100)
        # 1 move + 1 down + 20 interpolated moves + 1 up = 23 SendInput calls
        assert fake_user32.SendInput.call_count == 23

        fake_user32.SendInput.return_value = 0
        with pytest.raises(UIPIBlockedError):
            win32_drag(10, 20, 300, 400, duration_ms=100)

    fake_pg = MagicMock()
    with patch.dict("sys.modules", {"pyautogui": fake_pg}):
        amt = win32_scroll(-3, x=250, y=350)
    assert amt == -360
    fake_pg.moveTo.assert_called_once_with(250, 350, duration=0.05)
    fake_pg.scroll.assert_called_once_with(-360)


def test_keyboard_unicode_hotkey_and_type_text():
    from nexus_tools.win_driver.errors import UIPIBlockedError
    from nexus_tools.win_driver.keyboard import type_text, win32_hotkey, win32_type_unicode

    sent_vks = []

    def fake_send_input(count, ptr, _size):
        if count == 1:
            inp = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_byte * 40)).contents
            # wVk is first 2 bytes of KEYBDINPUT inside union at offset 8 on 64-bit, or inspect via structure
            _ = inp
            sent_vks.append(count)
        return count

    fake_user32 = MagicMock()
    fake_user32.SendInput.side_effect = fake_send_input

    with (
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch("time.sleep"),
    ):
        win32_type_unicode("hi")
        assert fake_user32.SendInput.call_count == 2

        fake_user32.SendInput.side_effect = lambda *_a: 0
        with pytest.raises(UIPIBlockedError):
            win32_type_unicode("x")

    # Test win32_hotkey VK mapping (windows+v -> VK_LWIN=0x5B, V=0x56, release LWIN)
    recorded_events = []

    class FakeINPUT:
        def __init__(self, type=0, u=None):
            self.type = type
            self.u = u

    fake_user32_hk = MagicMock()

    def capture_hk(count, ptr, _size):
        # Extract from ctypes structure passed byref
        obj = ptr._obj
        recorded_events.append((obj.u.ki.wVk, obj.u.ki.dwFlags))
        return count

    fake_user32_hk.SendInput.side_effect = capture_hk
    with (
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32_hk), create=True),
        patch("time.sleep"),
    ):
        win32_hotkey(["windows", "v"])
    # Expected: LWIN down (0x5B, extended=1), V down (0x56, 0), V up (0x56, 2), LWIN up (0x5B, 3)
    assert recorded_events[0] == (0x5B, 0x0001)
    assert recorded_events[1] == (ord("V"), 0x0000)
    assert recorded_events[2] == (ord("V"), 0x0002)
    assert recorded_events[3] == (0x5B, 0x0003)

    # type_text routing: short -> win32_type_unicode, multiline/>60 -> clipboard_paste
    with (
        patch("nexus_tools.win_driver.keyboard.win32_type_unicode") as mock_uni,
        patch("nexus_tools.win_driver.clipboard.clipboard_paste") as mock_paste,
    ):
        out_short = type_text("hello")
        mock_uni.assert_called_once_with("hello")
        assert out_short == "Typed: hello"

        out_long = type_text("line1\nline2")
        mock_paste.assert_called_once_with("line1\nline2", restore_previous=True, snapshot_undo=True)
        assert out_long.startswith("Pasted:")


def test_clipboard_non_text_safety_and_paste_restore_delay():
    from nexus_tools.win_driver.clipboard import clipboard_paste, clipboard_read

    fake_user32 = MagicMock()
    fake_user32.IsClipboardFormatAvailable.return_value = 0  # non-text (image/files)
    fake_pyperclip = MagicMock()

    with (
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch.dict("sys.modules", {"pyperclip": fake_pyperclip}),
    ):
        assert clipboard_read() == ""
        fake_pyperclip.paste.assert_not_called()

    # Plain-text restore + >= 0.15s delay + UndoJournal snapshot
    fake_user32.IsClipboardFormatAvailable.return_value = 1
    fake_pyperclip.paste.return_value = "old-clip"
    sleeps = []

    with (
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch.dict("sys.modules", {"pyperclip": fake_pyperclip}),
        patch("nexus_tools.win_driver.clipboard._send_ctrl_combo") as mock_combo,
        patch("nexus_brain.action_policy.journal_snapshot_clipboard") as mock_snap,
        patch("time.sleep", side_effect=lambda s: sleeps.append(s)),
    ):
        res = clipboard_paste("new-clip", restore_previous=True, snapshot_undo=True)

    assert res == {"chars_pasted": len("new-clip")}
    mock_snap.assert_called_once_with("old-clip")
    mock_combo.assert_called_once_with("v")
    assert any(s >= 0.15 for s in sleeps)
    assert fake_pyperclip.copy.call_args_list[-1].args == ("old-clip",)


def test_backward_compatible_reexports_and_line_count():
    from nexus_tools import screen_probe, win_driver
    from nexus_tools.win_driver import vision

    assert screen_probe.win32_click_at is win_driver.win32_click_at
    assert screen_probe.win32_drag is win_driver.win32_drag
    assert screen_probe.win32_hotkey is win_driver.win32_hotkey
    assert screen_probe.win32_type_unicode is win_driver.win32_type_unicode
    assert screen_probe.UIPIBlockedError is win_driver.UIPIBlockedError
    assert screen_probe.MarkCache is vision.MarkCache
    assert screen_probe.build_set_of_mark is vision.build_set_of_mark
    assert screen_probe.apply_privacy_masks is vision.apply_privacy_masks

    t06_path = Path("nexus_tools/tools/t06_desktop_automation.py")
    assert len(t06_path.read_text(encoding="utf-8").splitlines()) <= 320
