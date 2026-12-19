"""Headless regression tests for the post-Stage-4 full-codebase audit fixes."""

from __future__ import annotations

import ctypes
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def test_registry_schemas_expose_args_and_validate_cleanly():
    from nexus_tools.registry import get_tool_registry

    reg = get_tool_registry()
    reg.load_builtin_tools()

    open_schema = reg.get_tool_schema("open_application")
    cmd_schema = reg.get_tool_schema("run_system_command")
    assert "args" in open_schema.get("properties", {})
    assert "args" in cmd_schema.get("properties", {})

    assert reg._validate_tool_input(
        "open_application",
        reg.get_tool("open_application"),
        {"name": "chrome", "args": ["--incognito"]},
    ) is None
    assert reg._validate_tool_input(
        "run_system_command",
        reg.get_tool("run_system_command"),
        {"command": "powershell", "args": ["-Command", "Get-Date"]},
    ) is None


def test_normalize_tool_input_drag_aliases_and_int_coercion():
    from nexus_tools.registry import get_tool_registry

    reg = get_tool_registry()
    reg.load_builtin_tools()
    desktop_fn = reg.get_tool("desktop_automation")

    norm1 = reg._normalize_tool_input(
        desktop_fn,
        {"action": "drag", "from_x": "10.0", "from_y": 20.5, "to_x": "300", "to_y": 400.9},
    )
    assert norm1["start_x"] == 10 and isinstance(norm1["start_x"], int)
    assert norm1["start_y"] == 20 and isinstance(norm1["start_y"], int)
    assert norm1["end_x"] == 300 and isinstance(norm1["end_x"], int)
    assert norm1["end_y"] == 400 and isinstance(norm1["end_y"], int)

    norm2 = reg._normalize_tool_input(
        desktop_fn,
        {"action": "drag", "start_x_value": "50", "start_y_value": "60", "end_x_value": "150", "end_y_value": "160"},
    )
    assert (norm2["start_x"], norm2["start_y"], norm2["end_x"], norm2["end_y"]) == (50, 60, 150, 160)


def test_win32_hotkey_releases_modifiers_on_uipi_and_clipboard_reraises():
    from nexus_tools.win_driver.clipboard import _send_ctrl_combo
    from nexus_tools.win_driver.errors import UIPIBlockedError
    from nexus_tools.win_driver.keyboard import win32_hotkey

    recorded = []
    call_idx = {"n": 0}

    def fake_send_input(count, ptr, _size):
        call_idx["n"] += 1
        obj = ptr._obj
        recorded.append((obj.u.ki.wVk, obj.u.ki.dwFlags))
        # Fail on main key ('V' keydown = 3rd call) to trigger UIPIBlockedError
        if call_idx["n"] == 3:
            return 0
        return count

    fake_user32 = MagicMock()
    fake_user32.SendInput.side_effect = fake_send_input

    with (
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch("time.sleep"),
    ):
        with pytest.raises(UIPIBlockedError):
            win32_hotkey(["ctrl", "shift", "v"])

    # Verify shift (0x10) and ctrl (0x11) were released (dwFlags & 0x0002) in reverse order
    releases = [(vk, flags) for vk, flags in recorded if flags & 0x0002]
    assert releases == [(0x10, 0x0002), (0x11, 0x0002)]

    with patch("nexus_tools.win_driver.clipboard.win32_hotkey", side_effect=UIPIBlockedError("blocked")):
        with pytest.raises(UIPIBlockedError):
            _send_ctrl_combo("c")


def test_desktop_automation_move_window_list_exists_and_cursorless_click():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    ok_wm = json.dumps({"success": True, "result": "ok", "verified": True, "post_state": {}})
    fake_pg = MagicMock()
    fake_user32 = MagicMock()

    def fake_cursor_pos(pt_ref):
        pt_ref._obj.x = 321
        pt_ref._obj.y = 654
        return 1

    fake_user32.GetCursorPos.side_effect = fake_cursor_pos

    with (
        patch("nexus_tools.tools.t10_window_manager.window_manager", return_value=ok_wm) as mock_wm,
        patch.dict("sys.modules", {"pyautogui": fake_pg}),
        patch.object(ctypes, "windll", SimpleNamespace(user32=fake_user32), create=True),
        patch("nexus_tools.tools.t06_desktop_automation._get_desktop_control_mode", return_value="drive"),
        patch("nexus_tools.screen_probe.win32_click_at") as mock_click,
        patch("nexus_tools.tools.t06_desktop_automation._verify_foreground_window", return_value={"verified": True}),
        patch("nexus_tools.tools.t06_desktop_automation.guard_check_yield", return_value=False),
    ):
        res_mv = json.loads(desktop_automation(action="move_window", window_title="Notepad", x=10, y=20))
        assert res_mv["success"] is True
        mock_wm.assert_called_with("move", window_title="Notepad", x=10, y=20, width=None, height=None)

        res_ls = json.loads(desktop_automation(action="list"))
        assert res_ls["success"] is True
        mock_wm.assert_called_with("list", window_title=None, x=None, y=None, width=None, height=None)

        res_ex = json.loads(desktop_automation(action="window_exists", window_title="Notepad"))
        assert res_ex["success"] is True
        mock_wm.assert_called_with("exists", window_title="Notepad", x=None, y=None, width=None, height=None)

        res_ck = json.loads(desktop_automation(action="click"))
        assert res_ck["success"] is True
        mock_click.assert_called_once_with(321, 654, double=False, right=False, restore_cursor=True)


def test_cli_imports_and_ws_parity():
    import importlib

    cli_mod = importlib.import_module("nexus_cli.cli")
    assert callable(cli_mod._cmd_serve)

    ws_ts = Path("frontend/src/bridge/ws.ts").read_text(encoding="utf-8")
    ws_py = Path("nexus_overlay/websocket_server.py").read_text(encoding="utf-8")
    emitted_types = set(re.findall(r"type:\s*'([^']+)'", ws_ts))
    for msg_type in emitted_types:
        assert msg_type in ws_py, f"UI->Core WS message type '{msg_type}' missing in websocket_server.py"
