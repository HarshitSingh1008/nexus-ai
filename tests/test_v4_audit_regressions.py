"""Regression tests for the 10 Nexus v4 codebase audit findings."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# 1. Approval-gate bypass on run_system_command
def test_run_system_command_not_downgraded_to_read_only():
    from nexus_brain.action_policy import ActionRiskClassifier, RiskLevel

    classifier = ActionRiskClassifier()
    # Empty action (as passed by ToolRegistry when tool has no `action` param)
    risk = classifier.classify("run_system_command", "")
    assert risk == RiskLevel.DESTRUCTIVE_OR_EXTERNAL


# 2. Infinite recursion in device_control(action="system_monitor")
def test_device_control_system_monitor_does_not_recurse():
    from nexus_tools.tools.t39_device_control import device_control

    with patch(
        "nexus_tools.tools.t13_system_monitor.system_monitor",
        return_value={"cpu_percent": 12.5},
    ) as mock_monitor:
        result = device_control(action="system_monitor")

    mock_monitor.assert_called_once()
    assert result == {"cpu_percent": 12.5}


# 3a. knowledge_memory delegates directly instead of failing registry lookup
def test_knowledge_memory_vector_recall_bypasses_missing_registry_tool():
    from nexus_tools.tools.t38_knowledge_graph import knowledge_memory

    with patch(
        "nexus_tools.tools.t12_local_vector_db.local_vector_db",
        return_value={"matches": ["entry-1"]},
    ) as mock_vdb:
        result = knowledge_memory(action="vector_recall", query="nexus")

    mock_vdb.assert_called_once()
    assert "not found" not in str(result).lower()


# 3b. local_vector_db passes doc_id (not document_id) to VectorStore.delete_memory
def test_local_vector_db_delete_uses_doc_id_kwarg():
    from nexus_tools.tools.t12_local_vector_db import local_vector_db

    fake_store = MagicMock()
    with patch("nexus_memory.vector_store.get_vector_store", return_value=fake_store):
        local_vector_db(action="delete", collection="default", document_id="abc-123")

    fake_store.delete_memory.assert_called_once()
    _, kwargs = fake_store.delete_memory.call_args
    assert "doc_id" in kwargs
    assert "document_id" not in kwargs


# 4. nexus init / render_runtime_toml does not crash on missing `learning` field
def test_render_runtime_toml_succeeds_without_learning_field():
    from nexus_config.runtime_spec import NexusRuntimeSpec, render_runtime_toml

    spec = NexusRuntimeSpec()
    toml_output = render_runtime_toml(spec)
    assert isinstance(toml_output, str)
    assert len(toml_output) > 0


# 5. ToolRegistry exception logs Six Clocks failure once (no phantom success=True)
@pytest.mark.asyncio
async def test_registry_exception_records_only_failure_telemetry():
    from nexus_tools.registry import ToolRegistry

    registry = ToolRegistry()

    def boom_tool(**kwargs):
        """Forced failure tool."""
        raise RuntimeError("forced failure")

    registry.register(boom_tool)

    clocks = MagicMock()
    with patch("nexus_brain.six_clocks.get_six_clocks", return_value=clocks):
        await registry.execute("boom_tool", {})

    assert clocks.record.call_count == 1
    (record_arg,), _ = clocks.record.call_args
    assert record_arg.success is False
    assert record_arg.verified is False


# 6a. UndoJournal.snapshot_file handles existing directories without PermissionError
def test_undo_journal_snapshot_directory_no_permission_error(tmp_path: Path):
    from nexus_brain.action_policy import UndoJournal

    target_dir = tmp_path / "heal_dir"
    target_dir.mkdir()

    journal = UndoJournal()
    entry_id = journal.snapshot_file(target_dir, "file_manager", "mkdir", "Snapshot dir", created=True)
    assert entry_id is not None


# 6b. file_manager("apply_patch") snapshots target file before modifying it
def test_file_manager_apply_patch_creates_undo_snapshot(tmp_path: Path):
    from nexus_tools.tools.t02_file_manager import file_manager

    sample = tmp_path / "demo.txt"
    sample.write_text("hello world\n", encoding="utf-8")

    mock_journal = MagicMock()
    with (
        patch("nexus_tools.tools.t02_file_manager.get_undo_journal", return_value=mock_journal),
        patch("nexus_tools.tools.t29_apply_patch.apply_patch", return_value=json.dumps({"success": True})),
    ):
        file_manager(
            operation="apply_patch",
            path=str(sample),
            patch_text="--- a/demo.txt\n+++ b/demo.txt\n@@ -1 +1 @@\n-hello world\n+hi world\n",
        )

    mock_journal.snapshot_file.assert_called_once()


# 7. CLI _cmd_memory calls search_memory instead of missing query_memories
def test_cli_cmd_memory_uses_search_memory():
    from nexus_cli.cli import _cmd_memory

    fake_store = MagicMock()
    fake_store.search_memory.return_value = [{"text": "remembered"}]

    with patch("nexus_memory.vector_store.get_vector_store", return_value=fake_store):
        _cmd_memory(["test"])

    fake_store.search_memory.assert_called_once()


# 8. run_routine WebSocket handler parses both JSON payloads and raw routine names
@pytest.mark.asyncio
async def test_core_integration_run_routine_parses_json_and_plain_names():
    from nexus_overlay.core_integration import OverlayIntegration

    ci = OverlayIntegration.__new__(OverlayIntegration)
    mock_runner = MagicMock()
    mock_runner.run_routine = MagicMock(return_value={"success": True})

    async def _async_run(*args, **kwargs):
        return {"success": True}

    mock_runner.run_routine.side_effect = _async_run

    with patch("nexus_brain.routine_compiler.RoutineRunner", return_value=mock_runner):
        # Structured payload from websocket_server.py
        payload = "run_routine:" + json.dumps({"name": "morning_brief", "params": {"city": "Noida"}})
        await ci._handle_control(payload)
        mock_runner.run_routine.assert_called_with("morning_brief", city="Noida")

        # Plain string payload from ws.ts
        await ci._handle_control("run_routine:quick_clean")
        mock_runner.run_routine.assert_called_with("quick_clean")


# 9. Wake-word model resolver matches epoch/int8 ONNX filenames consistently
def test_wake_word_model_resolver_matches_int8_filenames(tmp_path: Path):
    from nexus_audio.wake_word import _resolve_kws_model_files

    (tmp_path / "encoder-epoch-99-avg-1.int8.onnx").write_bytes(b"0")
    (tmp_path / "decoder-epoch-99-avg-1.int8.onnx").write_bytes(b"0")
    (tmp_path / "joiner-epoch-99-avg-1.int8.onnx").write_bytes(b"0")

    resolved = _resolve_kws_model_files(tmp_path)
    assert resolved is not None
    assert len(resolved) == 3


# 10a. desktop_automation(action="move", x=..., y=...) moves mouse rather than window
def test_desktop_automation_mouse_move_not_shadowed_by_window_move():
    from nexus_tools.tools.t06_desktop_automation import desktop_automation

    with patch("nexus_tools.tools.t10_window_manager.window_manager") as mock_win:
        res = desktop_automation(action="move", x=400, y=300)

    mock_win.assert_not_called()
    assert "drive" in str(res).lower() or "moved" in str(res).lower()


# 10b. CANONICAL_TOOLS includes task_runner and excludes legacy window_manager
def test_canonical_tools_list_is_in_sync():
    from nexus_tools.tools import CANONICAL_TOOLS

    assert "task_runner" in CANONICAL_TOOLS
    assert "window_manager" not in CANONICAL_TOOLS
