"""100% mocked, zero-GUI production hardening tests for Stage 4."""

from __future__ import annotations

import asyncio
import ctypes
import json
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def test_enable_dpi_awareness_and_physical_bounds_in_system_prompt():
    from nexus_brain.live_config import build_system_instruction
    from nexus_tools.win_driver.errors import enable_dpi_awareness

    fake_user32 = MagicMock()
    fake_user32.SetProcessDpiAwarenessContext.return_value = 1
    with patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True):
        assert enable_dpi_awareness() is True
        fake_user32.SetProcessDpiAwarenessContext.assert_called_once()

    with patch("nexus_tools.win_driver.errors.get_virtual_screen_bounds", return_value=(0, 0, 2560, 1440)):
        prompt = build_system_instruction()
    assert "2560x1440" in prompt
    assert "0..2559" in prompt
    assert "set_of_mark" in prompt


@pytest.mark.asyncio
async def test_tool_registry_timeout_and_ui_lock_release():
    from nexus_tools.registry import get_tool_registry

    reg = get_tool_registry()

    async def hanging_tool(action: str = "click"):
        await asyncio.sleep(5)
        return json.dumps({"success": True})

    def fast_tool(action: str = "click"):
        return json.dumps({"success": True, "result": "ok"})

    old_tool = reg._tools.get("desktop_automation")
    old_timeout = reg._settings.SANDBOX_TIMEOUT_SECONDS
    try:
        reg._tools["desktop_automation"] = hanging_tool
        reg._settings.SANDBOX_TIMEOUT_SECONDS = 0.05
        out = json.loads(await reg.execute("desktop_automation", {"action": "click"}))
        assert out["success"] is False
        assert out.get("timed_out") is True
        assert "timed out" in out["error"].lower()
        assert reg._ui_lock.locked() is False

        # Subsequent UI call must acquire _ui_lock immediately without deadlock
        reg._tools["desktop_automation"] = fast_tool
        reg._settings.SANDBOX_TIMEOUT_SECONDS = 5.0
        out2 = json.loads(await reg.execute("desktop_automation", {"action": "click"}))
        assert out2["success"] is True
    finally:
        if old_tool is not None:
            reg._tools["desktop_automation"] = old_tool
        reg._settings.SANDBOX_TIMEOUT_SECONDS = old_timeout


def test_window_manager_win32_hwnd_fallback_and_honest_close():
    from nexus_tools.tools.t10_window_manager import _windows_window_manager

    fake_user32 = MagicMock()
    fake_user32.IsWindow.return_value = 0  # closed cleanly

    with (
        patch("nexus_tools.tools.t10_window_manager._find_window", return_value=None),
        patch("nexus_tools.screen_probe.find_window_by_app", return_value=12345),
        patch("nexus_tools.tools.t10_window_manager._verify_window_state", return_value={"verified": True, "post_state": {}}),
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch("time.sleep"),
    ):
        max_res = json.loads(_windows_window_manager("maximize", "Notepad", None, None, None, None))
        assert max_res["success"] is True
        fake_user32.ShowWindow.assert_called_with(12345, 3)

        close_ok = json.loads(_windows_window_manager("close", "Notepad", None, None, None, None))
        assert close_ok["success"] is True
        fake_user32.PostMessageW.assert_called_with(12345, 0x0010, 0, 0)

        # If IsWindow remains True (e.g. unsaved changes modal), close must return success=False
        fake_user32.IsWindow.return_value = 1
        close_fail = json.loads(_windows_window_manager("close", "Notepad", None, None, None, None))
        assert close_fail["success"] is False
        assert "did not close" in close_fail["error"].lower()


def test_single_instance_mutex_already_exists_and_release_gate_cli():
    import main as nexus_main
    from scripts import release_gate

    fake_kernel32 = MagicMock()
    fake_kernel32.CreateMutexW.return_value = 999
    fake_kernel32.GetLastError.return_value = 183  # ERROR_ALREADY_EXISTS

    if sys.platform == "win32":
        with patch.object(ctypes, "windll", SimpleNamespace(kernel32=fake_kernel32), create=True):
            acquired, handle = nexus_main.acquire_single_instance_mutex("Local\\TestMutex")
        assert acquired is False
        assert handle is None
        fake_kernel32.CloseHandle.assert_called_once_with(999)

    args = release_gate.parse_args([])
    assert "--ignore=tests/test_e2e_windows_gauntlet.py" in release_gate.build_pytest_suite_args(
        include_gui_e2e=args.include_gui_e2e
    )


def test_webview_user32_does_not_pollute_global_setwindowpos_argtypes():
    from nexus_ui.webview_app import _get_user32

    if hasattr(ctypes, "windll"):
        ctypes.windll.user32.SetWindowPos.argtypes = None
        priv = _get_user32()
        assert priv is not ctypes.windll.user32
        assert ctypes.windll.user32.SetWindowPos.argtypes is None


def test_normalized_1000_coord_mapping_and_multimonitor_offsets():
    from nexus_tools.win_driver.errors import resolve_screen_coords

    bounds = (-1920, 100, 3840, 1080)
    assert resolve_screen_coords(0, 0, "normalized_1000", bounds=bounds) == (-1920, 100)
    assert resolve_screen_coords(999, 999, "normalized_1000", bounds=bounds) == (1919, 1179)
    mid_x, mid_y = resolve_screen_coords(500, 500, "normalized_1000", bounds=bounds)
    assert -5 <= mid_x <= 5
    assert 635 <= mid_y <= 645
    assert resolve_screen_coords(250, 350, "pixels", bounds=bounds) == (250, 350)


def test_click_control_json_parsing_mark_id_routing_and_invoke_fallback():
    from nexus_tools.win_driver.uia_actions import _parse_control_target, handle_click_control

    parsed = _parse_control_target('{"AutomationId": "view_20", "Name": "YouTube Mock", "Role": "TabItem"}')
    assert parsed == {"automation_id": "view_20", "name": "YouTube Mock", "role": "TabItem"}

    parsed_client = _parse_control_target('{"Name": "Send", "Role": "client"}')
    assert parsed_client["role"] == ""

    with patch("nexus_tools.win_driver.uia_actions.handle_click_mark", return_value={"success": True, "routed": True}) as mock_mark:
        res = handle_click_control(None, None, "drive", 1, "left", mark_id=7)
    assert res["routed"] is True
    mock_mark.assert_called_once_with(7, "drive", 1, "left", app=None)

    fake_ctrl = {"name": "Send", "type": "Button", "automationId": "send_btn", "cx": 300, "cy": 400}
    with (
        patch("nexus_tools.win_driver.uia_actions._find_control_smart", return_value=fake_ctrl),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 1, "title": "App"}),
        patch("nexus_tools.screen_probe.uia_invoke_element", return_value={"success": False, "error": "unsupported"}),
        patch("nexus_tools.win_driver.uia_actions._drive_click_guarded", return_value=None) as mock_drive,
        patch("nexus_tools.win_driver.uia_actions.collect_post_action_state", return_value={"foreground": {"hwnd": 1}, "active_controls": []}),
    ):
        out = handle_click_control("Send", None, "drive", 1, "left")
    assert out["success"] is True
    mock_drive.assert_called_once_with(300, 400, clicks=1, button="left")


def test_stale_target_refusal_and_non_editable_pre_type_honesty():
    from nexus_tools.win_driver.uia_actions import check_editable_focus, handle_click_mark

    cached_mark = {"id": 4, "name": "Close Gemini", "control_type": "Button", "cx": 500, "cy": 40}
    live_other = {"name": "Close YouTube", "role": "Button"}
    with (
        patch("nexus_tools.screen_probe.find_mark_by_id", return_value=cached_mark),
        patch("nexus_tools.screen_probe.uia_element_from_point", return_value=live_other),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 1, "title": "Chrome"}),
        patch("nexus_tools.win_driver.uia_actions._compact_active_controls", return_value=[{"mark_id": 1, "name": "YouTube"}]),
    ):
        res = handle_click_mark(4, "drive", 1, "left")
    assert res["success"] is False
    assert res["stale_target"] is True
    assert res["verified"] is False
    assert "Close YouTube" in res["error"]

    with (
        patch("nexus_tools.screen_probe.uia_get_focused_element", return_value={"name": "YouTube", "role": "TabItem"}),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 1, "process": "chrome.exe"}),
    ):
        ok, focused, warn = check_editable_focus()
    assert ok is False
    assert focused["role"] == "TabItem"
    assert "not an editable" in (warn or "").lower()


def test_mouse_takeover_detection_and_browser_reflexes():
    from nexus_brain.reflex_router import ReflexRouter
    from nexus_tools.automation_guard import AutomationGuard
    from nexus_tools.win_driver.errors import clear_input_cancel, clear_last_synthetic_cursor, is_input_cancelled, set_last_synthetic_cursor

    guard = AutomationGuard()
    clear_input_cancel()
    guard.arm()
    try:
        set_last_synthetic_cursor(200, 200)
        with patch.object(guard, "get_cursor_pos", return_value=(210, 210)):
            assert guard.check_user_takeover() is False
        with patch.object(guard, "get_cursor_pos", return_value=(300, 300)):
            assert guard.check_user_takeover() is True
            assert is_input_cancelled() is True
    finally:
        clear_input_cancel()
        clear_last_synthetic_cursor()
        guard.disarm()

    router = ReflexRouter()
    with patch("nexus_brain.reflex_router._is_browser_foreground", return_value=True):
        assert router.match_clause("next tab").tool_args["text"] == "ctrl+tab"
        assert router.match_clause("previous tab").tool_args["text"] == "ctrl+shift+tab"
        assert router.match_clause("reopen closed tab").tool_args["text"] == "ctrl+shift+t"
        assert router.match_clause("scroll down").tool_name == "desktop_automation"
        assert router.match_clause("scroll up").tool_name == "desktop_automation"
        assert router.match_clause("close gemini tab") is None
