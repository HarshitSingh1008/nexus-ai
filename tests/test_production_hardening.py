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


def test_agent_cursor_isolation_noop_and_show_click(monkeypatch):
    from nexus_ui.agent_cursor import AgentCursor
    from nexus_tools.win_driver.uia_actions import handle_click_control

    if hasattr(ctypes, "windll"):
        ctypes.windll.user32.DefWindowProcW.argtypes = None
        ctypes.windll.user32.DefWindowProcW.restype = ctypes.c_long

    monkeypatch.setenv("NEXUS_AGENT_CURSOR", "0")
    cur = AgentCursor()
    cur.show_move(10, 20)
    cur.show_click(300, 400, status="ok")
    assert cur.last_click_px == (300, 400)
    assert cur._thread is None  # no-op thread when NEXUS_AGENT_CURSOR=0
    if hasattr(ctypes, "windll"):
        assert ctypes.windll.user32.DefWindowProcW.argtypes is None

    fake_ctrl = {"name": "OK", "type": "Button", "automationId": "ok_btn", "cx": 420, "cy": 520}
    with (
        patch("nexus_tools.win_driver.uia_actions._find_control_smart", return_value=fake_ctrl),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 1, "title": "App"}),
        patch("nexus_tools.screen_probe.uia_invoke_element", return_value={"success": True}),
        patch("nexus_tools.win_driver.uia_actions.collect_post_action_state", return_value={"foreground": {"hwnd": 1}, "active_controls": []}),
        patch("nexus_tools.win_driver.uia_actions._cursor_click") as mock_cur,
    ):
        out = handle_click_control("OK", None, "drive", 1, "left")
    assert out["success"] is True
    mock_cur.assert_called_once_with(420, 520, status="ok")


def test_dev_whitelist_and_contenteditable_vs_rootwebarea():
    from nexus_brain.action_policy import ActionRiskClassifier
    from nexus_tools.tools.t01_system_command import run_system_command
    from nexus_tools.win_driver.uia_actions import check_editable_focus

    # Safe python & git allowed; destructive git/shell blocked
    py_ok = json.loads(run_system_command("python", ["-c", "print(21 * 2)"]))
    assert py_ok["success"] is True
    assert "42" in py_ok["result"]

    git_bad = json.loads(run_system_command("git", ["push", "--force", "origin", "main"]))
    assert git_bad["success"] is False
    assert ActionRiskClassifier.requires_approval("run_system_command", "run", tool_input={"command": "git push --force"}, approval_mode="delete_only") is True

    # RootWebArea Document rejected; contenteditable Document accepted
    with (
        patch("nexus_tools.screen_probe.uia_get_focused_element", return_value={"name": "Draft Editor", "role": "Document", "editable": False, "automationId": "RootWebArea"}),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 1, "process": "chrome.exe"}),
    ):
        ok_root, _, _ = check_editable_focus()
    assert ok_root is False

    with (
        patch("nexus_tools.screen_probe.uia_get_focused_element", return_value={"name": "Message Box", "role": "Document", "ariaRole": "textbox", "editable": True, "automationId": ""}),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 1, "process": "chrome.exe"}),
    ):
        ok_ce, _, _ = check_editable_focus()
    assert ok_ce is True


def test_focus_window_verified_short_circuit_hard_abort_and_snap():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t10_window_manager import focus_window_verified, snap_window, window_manager

    # Hard-abort input on focus mismatch: zero SendInput / handle_type_action calls
    with (
        patch("nexus_tools.tools.t10_window_manager.focus_window_verified", return_value={
            "success": False, "focus_failed": True, "verified": False,
            "unverified_claim_guard": True, "actual_title": "VS Code", "error": "focus failed",
        }),
        patch("nexus_tools.win_driver.uia_actions.handle_type_action") as mock_type,
        patch("nexus_tools.tools.t06_desktop_automation.check_target_uipi_elevated", return_value=None),
    ):
        out = json.loads(desktop_automation(action="type", app="notepad.exe", text="do not leak"))
    assert out["success"] is False
    assert out["focus_failed"] is True
    assert out["unverified_claim_guard"] is True
    mock_type.assert_not_called()

    # already_focused short-circuit + focus_failed when foreground never switches
    fake_u32 = MagicMock()
    fake_u32.GetForegroundWindow.return_value = 555
    with (
        patch("nexus_tools.tools.t10_window_manager.find_window", return_value={"win": None, "hwnd": 555, "title": "Notepad"}),
        patch("nexus_tools.tools.t10_window_manager._get_win32_libs", return_value=(fake_u32, None, None)),
    ):
        res = focus_window_verified("notepad.exe")
    assert res["success"] is True
    assert res["already_focused"] is True
    assert res["evidence"]["foreground_verified"] is True

    fake_win = MagicMock(_hWnd=777, title="Mock Notepad")
    fake_u32_other = MagicMock()
    fake_u32_other.GetForegroundWindow.return_value = 999
    fake_u32_other.GetWindowThreadProcessId.side_effect = lambda h, p: 0
    with (
        patch("nexus_tools.tools.t10_window_manager._find_window", return_value=fake_win),
        patch("nexus_tools.tools.t10_window_manager.focus_window_verified", return_value={
            "success": False, "focus_failed": True, "verified": False, "actual_title": "Other", "error": "fail",
        }),
        patch("nexus_tools.tools.t10_window_manager._verify_window_state", return_value={"verified": False, "post_state": {}}),
        patch("ctypes.windll.user32", fake_u32_other),
    ):
        res_fail = json.loads(window_manager("focus", window_title="Mock Notepad"))
    assert res_fail["success"] is False and res_fail.get("focus_failed") is True

    # Direct-rect snap verification
    fake_snap_u32 = MagicMock()
    fake_snap_u32.IsIconic.return_value = 0
    fake_snap_u32.IsZoomed.return_value = 0
    fake_snap_u32.MonitorFromWindow.return_value = 1

    def _fill_mon(_hm, ptr):
        mi = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_long * 10)).contents
        mi[5], mi[6], mi[7], mi[8] = 0, 0, 1920, 1040
        return 1

    def _fill_rect(_hw, ptr):
        r = ctypes.cast(ptr, ctypes.POINTER(ctypes.wintypes.RECT)).contents
        r.left, r.top, r.right, r.bottom = 960, 0, 1920, 1040
        return 1

    fake_snap_u32.GetMonitorInfoW.side_effect = _fill_mon
    fake_snap_u32.GetWindowRect.side_effect = _fill_rect
    with patch("nexus_tools.tools.t10_window_manager._get_win32_libs", return_value=(fake_snap_u32, None, None)):
        snap_res = snap_window(777, "snap_right", title="Notepad")
    assert snap_res["success"] is True
    assert snap_res["verified"] is True
    assert snap_res["evidence"]["rect_moved"] is True
    assert snap_res["post_state"]["left"] == 960


def test_agent_cursor_10x_win32_stress_and_no_global_windll_mutation(monkeypatch):
    import faulthandler
    import threading
    from nexus_ui.agent_cursor import AgentCursorOverlay

    if sys.platform != "win32":
        pytest.skip("Win32-only stress test")

    monkeypatch.delenv("NEXUS_AGENT_CURSOR", raising=False)
    faulthandler.enable()
    before_threads = {t.ident for t in threading.enumerate()}
    orig_create = getattr(ctypes.windll.user32.CreateWindowExW, "argtypes", None)
    orig_rect = getattr(ctypes.windll.user32.GetWindowRect, "argtypes", None)

    for cycle in range(10):
        cursor = AgentCursorOverlay()
        for i in range(20):
            if i % 2 == 0:
                cursor.show_move(100 + cycle * 5 + i * 3, 120 + i * 2)
            else:
                cursor.show_click(100 + cycle * 5 + i * 3, 120 + i * 2, status="ok", label=f"C{cycle}")
        cursor.shutdown()
        assert cursor._hwnd == 0

    assert getattr(ctypes.windll.user32.CreateWindowExW, "argtypes", None) == orig_create
    assert getattr(ctypes.windll.user32.GetWindowRect, "argtypes", None) == orig_rect
    leaked = [
        t for t in threading.enumerate()
        if t.ident not in before_threads and t.name == "nexus-agent-cursor" and t.is_alive()
    ]
    assert leaked == []


def test_dpi_normalized_1000_som_row_sort_checkbox_and_scroll():
    from nexus_tools.win_driver.errors import resolve_screen_coords
    from nexus_tools.win_driver.uia_actions import handle_click_mark, handle_scroll_action
    from nexus_tools.win_driver.vision import build_set_of_mark

    assert resolve_screen_coords(500, 500, "normalized_1000", bounds=(0, 0, 1920, 1080)) == (960, 540)

    # Row-major left-to-right sorting in 40px vertical bands
    unsorted_ctrls = [
        {"type": "Button", "name": "Short 3", "cx": 600, "cy": 310, "width": 100, "height": 150, "x": 550, "y": 235},
        {"type": "Button", "name": "Short 1", "cx": 200, "cy": 300, "width": 100, "height": 150, "x": 150, "y": 225},
        {"type": "Button", "name": "Short 2", "cx": 400, "cy": 315, "width": 100, "height": 150, "x": 350, "y": 240},
        {"type": "Button", "name": "Short 4", "cx": 800, "cy": 305, "width": 100, "height": 150, "x": 750, "y": 230},
        {"type": "Button", "name": "Footer", "cx": 300, "cy": 500, "width": 100, "height": 40, "x": 250, "y": 480},
    ]
    with (
        patch("nexus_tools.uia_worker.uia_list_controls", return_value={"controls": unsorted_ctrls}),
        patch("nexus_tools.uia_worker.uia_get_foreground_window", return_value={"hwnd": 1}),
        patch("nexus_tools.screen_probe.ocr_screen_image", return_value={"words": []}),
    ):
        som = build_set_of_mark(20)
    assert [e["name"] for e in som["elements"]] == ["Short 1", "Short 2", "Short 3", "Short 4", "Footer"]

    # CheckBox TogglePattern unchanged -> physical click fallback
    with (
        patch("nexus_tools.screen_probe.find_mark_by_id", return_value={"id": 1, "name": "Agree", "control_type": "CheckBox", "cx": 300, "cy": 400}),
        patch("nexus_tools.screen_probe.uia_element_from_point", return_value=None),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"hwnd": 10, "title": "Form"}),
        patch("nexus_tools.screen_probe.uia_invoke_element", return_value={"success": False, "error": "TogglePattern did not change CheckBox state"}),
        patch("nexus_tools.win_driver.uia_actions._drive_click_guarded", return_value=None) as mock_click,
        patch("nexus_tools.win_driver.uia_actions.collect_post_action_state", return_value={"foreground": {"hwnd": 10, "title": "Form"}}),
    ):
        res = handle_click_mark(1, "drive", 1, "left")
    assert res["success"] is True
    mock_click.assert_called_once_with(300, 400, clicks=1, button="left")

    # Viewport-centered scroll targeting (left + w//2, top + int(h*0.55))
    with (
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"title": "YouTube", "rect": {"left": 100, "top": 50, "right": 1100, "bottom": 1050}}),
        patch("nexus_tools.win_driver.win32_scroll", return_value=-12) as mock_scroll,
        patch("time.sleep"),
    ):
        scr = handle_scroll_action(-1, None, None)
    assert scr["success"] is True
    mock_scroll.assert_called_once_with(-12, x=600, y=600)


@pytest.mark.asyncio
async def test_eye_rollover_timer_resets_on_reconnect_and_setup_complete():
    import time
    from unittest.mock import AsyncMock
    from nexus_brain.live_config import LiveRuntimeConfig
    from nexus_brain.live_session import GeminiLiveSession

    fake_client = type("C", (), {"aio": type("A", (), {"live": type("L", (), {"connect": lambda _s, model, config: _FakeCM()})()})()})()
    cfg = LiveRuntimeConfig(enabled=True, model="gemini-4-live", api_key="test-key")
    sess = GeminiLiveSession(config=cfg, client_factory=lambda **kw: fake_client)
    sess._video_session_started_at = time.monotonic() - 114.0

    class _FakeCM:
        async def __aenter__(self):
            return AsyncMock()

        async def __aexit__(self, *a):
            return False
    with (
        patch("nexus_brain.live_session.build_live_connect_config", return_value={}),
        patch.object(sess, "_ensure_output_stream", return_value=None),
        patch.object(sess, "_receive_loop", new=AsyncMock()),
        patch.object(sess, "_audio_pump_loop", new=AsyncMock()),
        patch.object(sess, "set_vision_watch", new=AsyncMock()),
    ):
        ok = await sess.start()
    assert ok is True
    assert sess._video_session_started_at is not None
    assert (time.monotonic() - sess._video_session_started_at) < 2.0

    sess._video_session_started_at = time.monotonic() - 200.0
    msg = SimpleNamespace(setup_complete=True, tool_call=None, tool_call_cancellation=None, session_resumption_update=None, server_content=None)
    with patch.object(sess, "_set_state"):
        await sess._handle_message(msg)
    assert (time.monotonic() - sess._video_session_started_at) < 2.0
    await sess.stop()


@pytest.mark.asyncio
async def test_watch_and_advance_media_state_machine_and_risk():
    from nexus_brain.action_policy import ActionRiskClassifier, RiskLevel
    from nexus_brain.watchers import watch_and_advance_media

    assert ActionRiskClassifier.classify("task_runner", "auto_advance_media") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("task_runner", "watch_screen") == RiskLevel.READ_ONLY

    # Sequence: 0.2 -> 0.5 (MUST NOT trigger) -> 0.97 (trigger #1) -> 0.82 -> 0.08 wrap (trigger #2)
    seq = iter([0.20, 0.50, 0.50, 0.97, 0.40, 0.82, 0.08])
    advances = []

    def _prog(_r):
        return next(seq, None)

    done = await watch_and_advance_media(
        max_items=2,
        poll_s=0.05,
        cooldown_s=0.06,
        min_elapsed_s=0.06,
        timeout_s=2.0,
        progress_fn=_prog,
        advance_fn=lambda: advances.append(1),
        fg_check_fn=lambda: True,
    )
    assert done == 2
    assert len(advances) == 2

    # Ensure mid-video (50%) alone NEVER triggers
    adv_mid = []
    done_mid = await watch_and_advance_media(
        max_items=1,
        poll_s=0.02,
        cooldown_s=0.02,
        min_elapsed_s=0.02,
        timeout_s=0.15,
        progress_fn=lambda _r: 0.50,
        advance_fn=lambda: adv_mid.append(1),
        fg_check_fn=lambda: True,
    )
    assert done_mid == 0
    assert adv_mid == []


@pytest.mark.asyncio
async def test_duplicate_failure_loop_breaker_blocks_and_resets():
    from nexus_tools.loop_guard import get_loop_guard
    from nexus_tools.registry import get_tool_registry

    guard = get_loop_guard()
    guard.reset_turn()
    reg = get_tool_registry()
    calls = []

    def flaky_tool(**kwargs):
        calls.append(kwargs)
        return json.dumps({"success": False, "verified": False, "error": "miss"})

    old_tool = reg._tools.get("desktop_automation")
    try:
        reg._tools["desktop_automation"] = flaky_tool
        r1 = json.loads(await reg.execute("desktop_automation", {"action": "click", "x": 200, "y": 300, "allow_ungrounded": True}))
        assert r1["success"] is False
        assert r1.get("loop_blocked") is not True
        assert len(calls) == 1

        # 2nd identical failed click (even within 24px bucket) must be blocked before calling driver
        r2 = json.loads(await reg.execute("desktop_automation", {"action": "click", "x": 205, "y": 305, "allow_ungrounded": True}))
        assert r2["success"] is False
        assert r2["loop_blocked"] is True
        assert len(calls) == 1

        # Resets cleanly on a new turn
        guard.reset_turn()
        r3 = json.loads(await reg.execute("desktop_automation", {"action": "click", "x": 200, "y": 300, "allow_ungrounded": True}))
        assert r3.get("loop_blocked") is not True
        assert len(calls) == 2
    finally:
        guard.reset_turn()
        if old_tool is not None:
            reg._tools["desktop_automation"] = old_tool


def test_loop_guard_blocks_repeated_validation_error_and_annotate_missing_args():
    from nexus_tools.loop_guard import DuplicateFailureLoopGuard
    from nexus_tools.win_driver.creative_actions import handle_annotate

    lg = DuplicateFailureLoopGuard()
    inp = {"action": "click_control", "target": "Submit Portal"}
    lg.record_result("desktop_automation", inp, {"success": True, "verified": False, "validation_error": "Prefix NX- required"})
    blk = lg.check_before_execute("desktop_automation", inp)
    assert blk is not None and blk["loop_blocked"] is True
    assert "Prefix NX- required" in blk["error"]

    ann_err = handle_annotate(shape="circle", color="green")
    assert ann_err["success"] is False and ann_err["unverified_claim_guard"] is True
    assert "target=" in ann_err["error"] and "(x, y)" in ann_err["error"]
