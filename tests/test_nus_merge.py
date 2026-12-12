"""Unit tests for features merged from potlakai/nus-desktop."""

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from nexus_brain.proactive_engine import ProactiveEngine
from nexus_brain.walkthrough_store import WalkthroughStore
from nexus_overlay.core_integration import OverlayIntegration
from nexus_tools.registry import ToolRegistry
from nexus_tools.screen_probe import is_sensitive_element
from nexus_tools.tools.t32_screen_probe import screen_probe
from nexus_tools.tools.t33_walkthrough import walkthrough


def test_is_sensitive_element_redacts_secrets_and_allows_normal():
    assert is_sensitive_element({"name": "Password", "control_type": "Edit"}) is True
    assert is_sensitive_element({"name": "Enter CVV", "control_type": "Edit"}) is True
    assert is_sensitive_element({"name": "One-time OTP", "control_type": "Edit"}) is True
    assert is_sensitive_element({"name": "Save", "control_type": "Button"}) is False
    assert is_sensitive_element({"name": "Search files", "control_type": "Edit"}) is False


def test_screen_probe_invalid_action():
    result = json.loads(screen_probe(action="invalid_action"))
    assert "error" in result


def test_walkthrough_store_save_find_delete(tmp_path: Path):
    store = WalkthroughStore(store_path=tmp_path / "walkthroughs.json")
    saved = store.save("notepad.exe", "Save a file", ["Press Ctrl+S", "Type filename", "Press Enter"])
    assert saved.id
    assert saved.app == "notepad.exe"
    assert len(saved.steps) == 3

    found = store.find(app="notepad", query="Save")
    assert len(found) == 1
    assert found[0].id == saved.id

    assert store.delete(saved.id) is True
    assert store.delete(saved.id) is False
    assert store.find(app="notepad") == []


def test_walkthrough_tool_roundtrip(tmp_path: Path, monkeypatch):
    store = WalkthroughStore(store_path=tmp_path / "wt.json")
    monkeypatch.setattr("nexus_brain.walkthrough_store.get_walkthrough_store", lambda: store)

    res_save = json.loads(
        walkthrough(
            action="save",
            app="code.exe",
            goal="Open terminal",
            steps=["Press Ctrl+`"],
        )
    )
    assert res_save["success"] is True
    wt_id = res_save["result"]["id"]

    res_find = json.loads(walkthrough(action="find", app="code.exe"))
    assert res_find["success"] is True
    assert len(res_find["result"]) == 1

    res_del = json.loads(walkthrough(action="delete", walkthrough_id=wt_id))
    assert res_del["success"] is True


def test_proactive_engine_cooldown_and_snooze():
    clock = [1000.0]
    engine = ProactiveEngine(now_fn=lambda: clock[0])

    # Upcoming task triggers a nudge
    nudge1 = engine.tick(
        fg_process="explorer.exe",
        upcoming_task_prompt="Submit report",
        upcoming_task_id="task-1",
    )
    assert nudge1 is not None
    assert "Submit report" in nudge1["text"]

    # Within 20-minute cooldown -> suppressed
    clock[0] += 60.0
    nudge2 = engine.tick(
        fg_process="code.exe",
        upcoming_task_prompt="Submit report",
        upcoming_task_id="task-1",
        has_walkthrough=True,
    )
    assert nudge2 is None

    # After cooldown -> snoozed key is suppressed
    clock[0] += ProactiveEngine.COOLDOWN_SECONDS + 1.0
    from datetime import datetime
    today = datetime.fromtimestamp(clock[0]).strftime("%Y-%m-%d")
    engine.snooze(f"task:task-2:{today}")
    nudge3 = engine.tick(
        fg_process="explorer.exe",
        upcoming_task_prompt="Second task",
        upcoming_task_id="task-2",
    )
    assert nudge3 is None


def test_barge_in_stops_active_tts():
    integration = OverlayIntegration.__new__(OverlayIntegration)
    integration._tts_engine = MagicMock()
    integration._tts_engine.is_speaking.return_value = True
    integration._tts_engine.stop = AsyncMock()
    integration._ws_server = MagicMock()
    integration._audio_tap = MagicMock()
    integration._orchestrator = MagicMock()
    integration._orchestrator.process_input = AsyncMock(return_value="ok")
    integration.set_state = MagicMock()

    asyncio.run(integration._process_text_input("hello", input_type="text"))
    integration._tts_engine.stop.assert_awaited_once()


def test_tool_registry_registers_new_tools():
    registry = ToolRegistry()
    registry.load_builtin_tools()
    names = set(registry.list_tools())
    assert "screen_probe" in names
    assert "walkthrough" in names
