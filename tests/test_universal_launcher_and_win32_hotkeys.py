"""Headless regression tests for click UnboundLocalError, Win32 hotkeys, scroll, query alias, and universal app discovery."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


def test_desktop_automation_click_double_right_no_unbound_local_error():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with (
        patch("nexus_tools.screen_probe.win32_click_at") as mock_click,
        patch("nexus_tools.automation_guard.get_cursor_pos", return_value=(100, 200)),
        patch("nexus_tools.automation_guard.guard_check_yield", return_value=False),
    ):
        r1 = json.loads(desktop_automation(action="click", x=100, y=200))
        r2 = json.loads(desktop_automation(action="double_click", x=100, y=200))
        r3 = json.loads(desktop_automation(action="right_click", x=100, y=200))

    assert r1["success"] is True
    assert r2["success"] is True
    assert r3["success"] is True
    assert mock_click.call_count == 3


def test_desktop_automation_scroll_down_and_up_moves_cursor_and_scales():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with (
        patch("pyautogui.moveTo") as mock_move,
        patch("pyautogui.scroll") as mock_scroll,
    ):
        r_down = json.loads(desktop_automation(action="scroll_down", x=500, y=400, scroll_amount=3))
        r_up = json.loads(desktop_automation(action="scroll_up", x=500, y=400, scroll_amount=3))

    assert r_down["success"] is True
    assert r_up["success"] is True
    assert mock_move.call_count == 2
    assert mock_scroll.call_args_list[0].args[0] == -360
    assert mock_scroll.call_args_list[1].args[0] == 360


def test_desktop_automation_win32_hotkey_normalizes_win_keys():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with patch("nexus_tools.screen_probe.win32_hotkey") as mock_hk:
        r1 = json.loads(desktop_automation(action="hotkey", text="win+v"))
        r2 = json.loads(desktop_automation(action="hotkey", text="windows+shift+s"))

    assert r1["success"] is True
    assert r2["success"] is True
    mock_hk.assert_any_call(["win", "v"])
    mock_hk.assert_any_call(["windows", "shift", "s"])

    # Also test win32_hotkey directly with mocked SendInput
    from nexus_tools.screen_probe import win32_hotkey

    mock_user32 = MagicMock()
    mock_user32.SendInput.return_value = 1
    with patch("ctypes.windll", SimpleNamespace(user32=mock_user32), create=True), patch("time.sleep"):
        win32_hotkey(["windows", "shift", "s"])
    assert mock_user32.SendInput.call_count == 6  # 2 mods down + main down/up + 2 mods up


def test_screen_probe_query_routes_to_find_text_or_see():
    from nexus_tools.tools.t32_screen_probe import screen_probe

    with patch("nexus_tools.screen_probe.find_text_on_screen", return_value={"matches": [{"cx": 10, "cy": 20}]}) as mock_find:
        res = json.loads(screen_probe(action="query", query="Submit"))
    assert res["success"] is True
    mock_find.assert_called_once_with(query="Submit", image_path="")

    with patch("nexus_tools.screen_probe.see_screen", return_value={"blocked": False, "controls": []}) as mock_see:
        res_empty = json.loads(screen_probe(action="query", query=""))
    assert res_empty["success"] is True
    mock_see.assert_called_once()


def test_open_application_universal_shortcut_and_startapps_discovery(tmp_path: Path):
    from nexus_tools.tools import t23_open_application

    hogwarts_url = tmp_path / "Hogwarts Legacy.url"
    hogwarts_url.write_text("[InternetShortcut]\nURL=steam://rungameid/990080\n", encoding="utf-8")

    # 1. Shortcut match (.url/.lnk)
    with (
        patch.object(t23_open_application, "_scan_windows_shortcuts", return_value=[("Hogwarts Legacy", hogwarts_url)]),
        patch.object(t23_open_application, "_launch_via_os_startfile", return_value=True) as mock_startfile,
        patch.object(t23_open_application, "_enum_windows", side_effect=[[], [{"hwnd": 777, "title": "Hogwarts Legacy", "pid": 888}]]),
        patch("time.sleep"),
    ):
        res1 = json.loads(t23_open_application.open_application("Hogwarts Legacy"))
    assert res1["success"] is True
    assert res1.get("launch_mode") == "shortcut_launched"
    mock_startfile.assert_called_once_with(str(hogwarts_url))

    # 2. Get-StartApps / shell:AppsFolder fallback (e.g., HoYoVerse -> HoYoPlay)
    with (
        patch.object(t23_open_application, "_scan_windows_shortcuts", return_value=[]),
        patch.object(t23_open_application, "_query_start_apps", return_value=[{"Name": "HoYoPlay", "AppID": "HoYo.HoYoPlay_123"}]),
        patch("shutil.which", return_value=None),
        patch("pathlib.Path.exists", return_value=False),
        patch.object(t23_open_application, "_launch_via_os_startfile", return_value=True) as mock_appsfolder,
        patch.object(t23_open_application, "_enum_windows", side_effect=[[], [{"hwnd": 999, "title": "HoYoPlay", "pid": 444}]]),
        patch("time.sleep"),
    ):
        res2 = json.loads(t23_open_application.open_application("HoYoVerse"))
    assert res2["success"] is True
    assert res2.get("launch_mode") == "shortcut_launched"
    mock_appsfolder.assert_called_once_with("shell:AppsFolder\\HoYo.HoYoPlay_123")


def test_wake_word_frozen_dependencies_importable():
    import faster_whisper  # noqa: F401
    import huggingface_hub  # noqa: F401
    import requests  # noqa: F401
