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
