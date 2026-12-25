"""Headless regression tests for hotkey/key_press aliases & non-CDP Chrome typing fallback."""

from __future__ import annotations

import json
from unittest.mock import patch


def test_hotkey_and_key_press_accept_key_keys_combo_and_normalize():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    pressed_hotkeys = []
    pressed_keys = []

    with (
        patch("nexus_tools.tools.t06_desktop_automation.guard_check_abort", return_value=False),
        patch("nexus_tools.tools.t06_desktop_automation.guard_arm"),
        patch("nexus_tools.tools.t06_desktop_automation.guard_disarm"),
        patch("nexus_tools.security_guard.check_anticheat_guard", return_value=None),
        patch("nexus_tools.tools.t06_desktop_automation.check_target_uipi_elevated", return_value=None),
        patch("nexus_tools.tools.t06_desktop_automation.check_browser_hotkey_safety", return_value=None),
        patch("nexus_tools.tools.t06_desktop_automation._sp.win32_hotkey", side_effect=lambda ks: pressed_hotkeys.append(ks)),
        patch("nexus_tools.tools.t06_desktop_automation.press_key", side_effect=lambda k: pressed_keys.append(k)),
    ):
        r1 = json.loads(desktop_automation(action="hotkey", key="ctrl+return", mode="drive"))
        r2 = json.loads(desktop_automation(action="hotkey", keys=["alt", "escape"], mode="drive"))
        r3 = json.loads(desktop_automation(action="hotkey", combo="ctrl+pgdn", mode="drive"))
        r4 = json.loads(desktop_automation(action="key_press", key="Return", mode="drive"))
        r5 = json.loads(desktop_automation(action="key_press", keys=["spacebar"], mode="drive"))

    assert r1["success"] and pressed_hotkeys[0] == ["ctrl", "enter"]
    assert r2["success"] and pressed_hotkeys[1] == ["alt", "esc"]
    assert r3["success"] and pressed_hotkeys[2] == ["ctrl", "pagedown"]
    assert r4["success"] and pressed_keys[0] == "enter"
    assert r5["success"] and pressed_keys[1] == "space"


def test_cdp_type_returns_none_when_no_target_and_no_dom_focus():
    from nexus_tools.browser_cdp import cdp_type

    fake_ctx = {"hwnd": 1234, "active_tab": {"ws_url": "ws://127.0.0.1:9222/tab/1"}}
    with (
        patch("nexus_tools.browser_cdp.cdp_available_for_foreground", return_value=fake_ctx),
        patch("nexus_tools.browser_cdp._eval_tab", return_value={"ok": False, "error": "No editable DOM element focused or matched."}),
    ):
        # Plain type(text=...) without target/mark_id returns None so caller falls back to Win32/UIA SendInput
        assert cdp_type("hello world") is None
        # Targeted type_element with target=... still reports the DOM miss
        res = cdp_type("hello world", target="Search box")
        assert res is not None and res["success"] is False
