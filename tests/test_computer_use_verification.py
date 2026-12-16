import json
import os
import sys
import tempfile

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="Real COM UIA verification requires Windows")
def test_real_uia_worker_foreground_controls_and_resolution():
    from nexus_tools.uia_worker import get_uia_worker

    worker = get_uia_worker()
    assert worker.start()
    fg = worker.get_foreground_window()
    assert fg.get("hwnd", 0) > 0
    assert fg.get("rect")

    result = worker.list_controls(max_items=40, include_text=True)
    controls = result.get("controls", [])
    assert isinstance(controls, list)
    for control in controls:
        assert control["width"] > 0
        assert control["height"] > 0
        assert not control.get("isPassword", False)

    assert hasattr(worker, "_do_find_control")
    worker.stop()


def test_observation_differ_fields_and_no_op():
    from nexus_tools.observation_diff import ObservationDiffer

    differ = ObservationDiffer()
    first = [{"automationId": "save", "type": "Button", "name": "Save", "value": ""}]
    initial = differ.diff("test", first)
    assert initial["changed"] is True
    assert initial["no_op"] is False
    unchanged = differ.diff("test", first)
    assert unchanged["changed"] is False
    assert unchanged["no_op"] is True

    changed = differ.diff("test", [{"automationId": "save", "type": "Button", "name": "Save", "value": "edited"}])
    assert changed["changed"] is True
    assert changed["no_op"] is False


def test_automation_guard_cursor_and_escapedge(monkeypatch):
    from nexus_tools.automation_guard import AutomationGuard

    guard = AutomationGuard()
    assert hasattr(guard, "get_cursor_pos")
    guard.begin_action(100, 100)
    monkeypatch.setattr(guard, "get_cursor_pos", lambda: (130, 100))
    assert guard.check_yield((100, 100)) is True
    guard.end_action()


def test_desktop_background_refuses_mouse_fallback(monkeypatch):
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    monkeypatch.setattr(
        "nexus_tools.screen_probe.find_control_by_name",
        lambda *args, **kwargs: {"name": "Submit", "cx": 100, "cy": 100},
    )
    monkeypatch.setattr(
        "nexus_tools.screen_probe.uia_invoke_control",
        lambda *args, **kwargs: {"success": False, "error": "failed"},
    )
    result = json.loads(desktop_automation("click_element", target="Submit", mode="background"))
    assert result["success"] is False
    assert result["verified"] is False
    assert "requires mode='drive'" in result["error"]


def test_desktop_abort_persists_across_steps(monkeypatch):
    from nexus_tools.automation_guard import guard_arm, guard_disarm
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    guard_arm()
    guard = __import__("nexus_tools.automation_guard", fromlist=["get_automation_guard"]).get_automation_guard()
    guard._state.abort_event.set()
    try:
        result = json.loads(desktop_automation("click_element", target="Submit", mode="background"))
        assert result["aborted"] is True
    finally:
        guard._state.abort_event.clear()
        guard_disarm()


@pytest.mark.asyncio
async def test_task_runner_validation_and_file_undo_json():
    from nexus_tools.registry import ToolRegistry

    registry = ToolRegistry()
    result = json.loads(await registry.execute("task_runner", {"action": "list_routines"}))
    assert result.get("success") is not False or "validation" not in str(result)

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "undo.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("before")

        from nexus_tools.tools.t02_file_manager import file_manager
        write_result = json.loads(file_manager("write", path, content="after"))
        assert write_result["success"] is True

        from nexus_tools.tools.t41_core_spine import personal_ops
        undo_result = json.loads(await personal_ops(action="undo"))
        assert undo_result.get("success") is True
