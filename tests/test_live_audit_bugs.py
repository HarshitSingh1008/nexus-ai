"""Headless regression tests for the live audit bug-fix pass (zero GUI windows)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest


def test_repo_nexus_toml_yields_expected_runtime_spec():
    from nexus_config.runtime_spec import load_runtime_spec

    spec = load_runtime_spec()
    assert spec.agents.approval_mode == "delete_only"
    assert spec.agents.desktop_control_mode == "drive"
    assert spec.tools_and_memory.audio.keyless_wake_word_enabled is False
    assert spec.live.vision_enabled is True


def test_desktop_automation_close_normalizes_case_and_resolves_title():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with patch(
        "nexus_tools.tools.t10_window_manager.window_manager",
        return_value=json.dumps({"success": True, "result": "Window closed"}),
    ) as mock_wm:
        res1 = json.loads(desktop_automation(action="Close", target="Notepad"))
        res2 = json.loads(desktop_automation(action="close", app="Notepad"))

    assert res1["success"] is True
    assert res2["success"] is True
    assert mock_wm.call_count == 2
    for call in mock_wm.call_args_list:
        assert call.args[0] == "close"
        assert call.kwargs["window_title"] == "Notepad"


def test_open_application_incognito_passes_flag_and_rejects_existing_normal_window():
    from nexus_tools.tools.t23_open_application import open_application

    with (
        patch("nexus_tools.tools.t23_open_application._enum_windows", return_value=[{"hwnd": 111, "title": "Chrome", "pid": 42}]),
        patch("nexus_tools.tools.t23_open_application._launch_via_popen_detached", return_value=999) as mock_popen,
        patch("nexus_tools.tools.t23_open_application._find_window_by_title", side_effect=lambda *a, **kw: None if kw.get("exclude_hwnds") else {"hwnd": 111, "title": "Chrome", "pid": 42}),
        patch("nexus_tools.tools.t23_open_application._find_process_by_name", return_value=None),
        patch("nexus_tools.tools.t23_open_application._is_pid_alive", return_value=False),
        patch("time.sleep"),
    ):
        res1 = json.loads(open_application("chrome incognito"))
        res2 = json.loads(open_application("chrome", args=["--incognito"]))

    assert res1["success"] is False
    assert res2["success"] is False
    assert mock_popen.call_count == 2
    for call in mock_popen.call_args_list:
        cmd_list = call.args[0]
        assert "--incognito" in cmd_list


def test_run_system_command_start_and_start_process_routing():
    from nexus_tools.tools.t01_system_command import run_system_command

    with patch("subprocess.run", return_value=SimpleNamespace(returncode=0, stdout="ok", stderr="")) as mock_run:
        res1 = json.loads(run_system_command("start notepad"))
        res2 = json.loads(run_system_command("Start-Process chrome -ArgumentList '--incognito'"))

    assert res1["success"] is True
    assert res2["success"] is True
    cmd1 = mock_run.call_args_list[0].args[0]
    cmd2 = mock_run.call_args_list[1].args[0]
    assert cmd1[:4] == ["cmd", "/c", "start", ""]
    assert cmd2[0] == "powershell"

    # Nested shells & LOLBins remain blocked
    assert json.loads(run_system_command("Start-Process cmd -ArgumentList '/c whoami'"))["success"] is False
    assert json.loads(run_system_command("Start-Process powershell -ArgumentList '-enc abc'"))["success"] is False


def test_delete_only_policy_covers_new_desktop_actions():
    from nexus_brain.action_policy import ActionRiskClassifier

    for act in ("close", "drag", "copy", "paste", "click", "clipboard_read", "clipboard_write", "focus_window"):
        assert ActionRiskClassifier.requires_approval("desktop_automation", act, "delete_only") is False

    assert ActionRiskClassifier.requires_approval("open_application", "open", "delete_only") is False
    assert ActionRiskClassifier.requires_approval("file_manager", "delete", "delete_only") is True
    assert ActionRiskClassifier.requires_approval(
        "run_system_command", "run", "delete_only", tool_input={"command": "del", "args": ["x.txt"]}
    ) is True


@pytest.mark.asyncio
async def test_live_extract_memory_skips_routine_desktop_commands():
    from nexus_brain.live_session import GeminiLiveSession

    session = GeminiLiveSession.__new__(GeminiLiveSession)
    session._last_memory_extract_at = 0.0

    with patch("nexus_memory.fact_extractor.FactExtractor") as mock_extractor:
        await session._extract_memory("close notepad and open chrome incognito", "Done.")
        mock_extractor.assert_not_called()
