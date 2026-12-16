"""
NEXUS AI v4.0 — Upgrade #4 Tests: Desktop Automation, Undo, Grounding, Guard, EYE, CDP
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
"""

import json
import sys
import tempfile
from pathlib import Path

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


# ─── Test UIA Worker ────────────────────────────────────────────────────────

def test_uia_worker_imports():
    """Test that UIA worker can be imported."""
    from nexus_tools.uia_worker import UIAWorker, get_uia_worker
    worker = get_uia_worker()
    assert worker is not None
    assert isinstance(worker, UIAWorker)


def test_uia_worker_singleton():
    """Test UIAWorker is a singleton."""
    from nexus_tools.uia_worker import get_uia_worker
    w1 = get_uia_worker()
    w2 = get_uia_worker()
    assert w1 is w2


# ─── Test Automation Guard ──────────────────────────────────────────────────

def test_automation_guard_imports():
    """Test that AutomationGuard can be imported."""
    from nexus_tools.automation_guard import AutomationGuard, get_automation_guard
    guard = get_automation_guard()
    assert guard is not None
    assert isinstance(guard, AutomationGuard)


def test_automation_guard_singleton():
    """Test AutomationGuard is a singleton."""
    from nexus_tools.automation_guard import get_automation_guard
    g1 = get_automation_guard()
    g2 = get_automation_guard()
    assert g1 is g2


def test_automation_guard_arm_disarm():
    """Test arm/disarm cycle."""
    from nexus_tools.automation_guard import get_automation_guard
    guard = get_automation_guard()
    guard.disarm()  # Ensure clean state
    guard.arm()
    status = guard.get_status()
    assert status["armed"] is True
    guard.disarm()
    status = guard.get_status()
    assert status["armed"] is False


def test_automation_guard_reset_abort():
    """Test abort event reset."""
    from nexus_tools.automation_guard import get_automation_guard
    guard = get_automation_guard()
    guard.disarm()
    guard.arm()
    guard._state.abort_event.set()  # Simulate abort
    assert guard.check_abort() is True
    guard.reset_abort()
    assert guard.check_abort() is False


# ─── Test Action Risk Classifier ─────────────────────────────────────────────

def test_action_risk_classifier():
    """Test ActionRiskClassifier classifications."""
    from nexus_brain.action_policy import ActionRiskClassifier, RiskLevel
    
    # READ_ONLY
    assert ActionRiskClassifier.classify("file_manager", "read") == RiskLevel.READ_ONLY
    assert ActionRiskClassifier.classify("screen_probe", "see") == RiskLevel.READ_ONLY
    assert ActionRiskClassifier.classify("web_tools", "search") == RiskLevel.READ_ONLY
    assert ActionRiskClassifier.classify("knowledge_memory", "recall") == RiskLevel.READ_ONLY
    assert ActionRiskClassifier.classify("personal_ops", "approval") == RiskLevel.READ_ONLY
    
    # REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("file_manager", "write") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("file_manager", "delete") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("file_manager", "move") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("window_manager", "move") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("desktop_automation", "click") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("knowledge_memory", "clipboard_write") == RiskLevel.REVERSIBLE_WRITE
    assert ActionRiskClassifier.classify("personal_ops", "reminder") == RiskLevel.REVERSIBLE_WRITE
    
    # DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.classify("web_tools", "browser_ghost") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.classify("web_tools", "http_request") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.classify("personal_ops", "email") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.classify("personal_ops", "calendar") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.classify("device_control", "lock_pc") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.classify("run_system_command", "run") == RiskLevel.DESTRUCTIVE_OR_EXTERNAL


def test_action_requires_approval():
    """Test approval requirements per mode."""
    from nexus_brain.action_policy import ActionRiskClassifier
    
    # auto mode: nothing requires approval
    assert ActionRiskClassifier.requires_approval("web_tools", "browser_ghost", "auto") is False
    assert ActionRiskClassifier.requires_approval("personal_ops", "email", "auto") is False
    
    # balanced mode: only DESTRUCTIVE_OR_EXTERNAL
    assert ActionRiskClassifier.requires_approval("web_tools", "browser_ghost", "balanced") is True
    assert ActionRiskClassifier.requires_approval("personal_ops", "email", "balanced") is True
    assert ActionRiskClassifier.requires_approval("file_manager", "write", "balanced") is False
    assert ActionRiskClassifier.requires_approval("file_manager", "read", "balanced") is False
    
    # strict mode: all non-READ_ONLY
    assert ActionRiskClassifier.requires_approval("file_manager", "write", "strict") is True
    assert ActionRiskClassifier.requires_approval("file_manager", "delete", "strict") is True
    assert ActionRiskClassifier.requires_approval("file_manager", "read", "strict") is False


# ─── Test Undo Journal ───────────────────────────────────────────────────────

def test_undo_journal_imports():
    """Test UndoJournal imports."""
    from nexus_brain.action_policy import UndoJournal, get_undo_journal
    journal = get_undo_journal()
    assert journal is not None
    assert isinstance(journal, UndoJournal)


def test_undo_journal_snapshot_and_undo(tmp_path):
    """Test file snapshot and undo."""
    from nexus_brain.action_policy import get_undo_journal
    
    journal = get_undo_journal()
    
    # Create a test file
    test_file = tmp_path / "test.txt"
    test_file.write_text("original content")
    
    # Snapshot before write
    snapshot_id = journal.snapshot_file(
        test_file, "file_manager", "write", "Write test", created=False
    )
    assert snapshot_id is not None
    
    # Modify file
    test_file.write_text("modified content")
    
    # Undo
    result = journal.undo_last(steps=1)
    assert result["success"] is True
    assert result["undone_count"] == 1
    assert test_file.read_text() == "original content"


def test_undo_journal_created_file_undo(tmp_path):
    """Test undo of newly created file (should delete it)."""
    from nexus_brain.action_policy import get_undo_journal
    
    journal = get_undo_journal()
    
    # Snapshot for new file (created=True)
    new_file = tmp_path / "new.txt"
    snapshot_id = journal.snapshot_file(
        new_file, "file_manager", "write", "Create new", created=True
    )
    assert snapshot_id is not None
    
    # Create the file
    new_file.write_text("new content")
    assert new_file.exists()
    
    # Undo should delete it
    result = journal.undo_last(steps=1)
    assert result["success"] is True
    assert not new_file.exists()


def test_undo_journal_history():
    """Test undo history listing."""
    from nexus_brain.action_policy import get_undo_journal
    
    journal = get_undo_journal()
    history = journal.list_history(limit=10)
    assert isinstance(history, list)
    for entry in history:
        assert "id" in entry
        assert "tool_name" in entry
        assert "action" in entry
        assert "timestamp" in entry
        assert "description" in entry


# ─── Test Screen Probe Set-of-Mark ──────────────────────────────────────────

def test_build_set_of_mark():
    """Test build_set_of_mark function exists and returns correct structure."""
    from nexus_tools.screen_probe import build_set_of_mark
    
    if sys.platform != "win32":
        pytest.skip("Windows only")
    
    result = build_set_of_mark(max_elements=5)
    assert "elements" in result
    assert "count" in result
    assert "timestamp" in result
    assert "foreground_hwnd" in result
    assert isinstance(result["elements"], list)
    for elem in result["elements"]:
        assert "id" in elem
        assert "name" in elem
        assert "control_type" in elem
        assert "source" in elem
        assert elem["source"] in ("uia", "ocr")


def test_mark_cache_thread_safety():
    """Test mark cache thread-safe access."""
    from nexus_tools.screen_probe import get_mark_cache
    
    if sys.platform != "win32":
        pytest.skip("Windows only")
    
    cache = get_mark_cache()
    assert "mark_map" in cache
    assert "timestamp" in cache
    assert "foreground_hwnd" in cache
    assert "uia_controls" in cache
    assert "ocr_boxes" in cache


# ─── Test Desktop Automation Modes ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_desktop_automation_dry_run():
    """Test desktop_automation dry_run mode."""
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    
    if sys.platform != "win32":
        pytest.skip("Windows only")
    
    # Test dry_run click
    result = json.loads(desktop_automation("click", x=100, y=100, mode="dry_run"))
    assert result["success"] is True
    assert result["dry_run"] is True
    assert "planned" in result
    assert result["planned"]["action"] == "click"
    assert result["planned"]["x"] == 100
    assert result["planned"]["y"] == 100


@pytest.mark.asyncio
async def test_desktop_automation_grounding_lock():
    """Test grounding lock rejects ungrounded clicks."""
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    
    if sys.platform != "win32":
        pytest.skip("Windows only")
    
    # Click at random coordinates without grounding should fail
    result = json.loads(desktop_automation("click", x=9999, y=9999, allow_ungrounded=False))
    assert result["success"] is False
    assert "ungrounded" in result["error"].lower() or "ground" in result["error"].lower()
    assert "hint" in result


# ─── Test Browser Ghost CDP ──────────────────────────────────────────────────

def test_browser_ghost_cdp_status():
    """Test browser_ghost cdp_status action."""
    from nexus_tools.tools.t05_browser_ghost import browser_ghost
    
    result = json.loads(browser_ghost("cdp_status"))
    assert result["success"] is True
    assert "result" in result
    assert "cdp_url" in result["result"]
    assert "reachable" in result["result"]


# ─── Test Runtime Spec Desktop Control Mode ─────────────────────────────────

def test_runtime_spec_desktop_control_mode():
    """Test AgentsSpec includes desktop_control_mode."""
    from nexus_config.runtime_spec import AgentsSpec
    
    spec = AgentsSpec()
    assert hasattr(spec, "desktop_control_mode")
    assert spec.desktop_control_mode in ("dry_run", "background", "drive")
    assert spec.desktop_control_mode == "background"  # Default


# ─── Test Registry Valid Actions ────────────────────────────────────────────

def test_registry_valid_actions_updated():
    """Test registry _VALID_TOOL_ACTIONS includes new actions."""
    from nexus_tools.registry import _VALID_TOOL_ACTIONS
    
    assert "undo" in _VALID_TOOL_ACTIONS["file_manager"]
    assert "undo_history" in _VALID_TOOL_ACTIONS["file_manager"]
    assert "undo" in _VALID_TOOL_ACTIONS["personal_ops"]
    assert "undo_history" in _VALID_TOOL_ACTIONS["personal_ops"]
    assert "cdp_status" in _VALID_TOOL_ACTIONS["web_tools"]
    assert "launch_debug_browser" in _VALID_TOOL_ACTIONS["web_tools"]


# ─── Test File Manager Verified/Post_State ──────────────────────────────────

@pytest.mark.asyncio
async def test_file_manager_verified_post_state():
    """Test file_manager operations return verified/post_state."""
    from nexus_tools.tools.t02_file_manager import file_manager
    
    with tempfile.TemporaryDirectory() as tmpdir:
        test_file = Path(tmpdir) / "test.txt"
        
        # Write
        result = json.loads(file_manager("write", str(test_file), content="hello"))
        assert result["success"] is True
        assert result["verified"] is True
        assert "post_state" in result
        assert result["post_state"]["exists"] is True
        assert result["post_state"]["size_bytes"] == 5
        
        # Read
        result = json.loads(file_manager("read", str(test_file)))
        assert result["success"] is True
        assert result["verified"] is True
        assert result["post_state"]["exists"] is True
        
        # Delete
        result = json.loads(file_manager("delete", str(test_file)))
        assert result["success"] is True
        assert result["verified"] is True
        assert result["post_state"]["exists"] is False


# ─── Test Window Manager Verified/Post_State ────────────────────────────────

@pytest.mark.asyncio
async def test_window_manager_verified_post_state():
    """Test window_manager operations return verified/post_state."""
    from nexus_tools.tools.t10_window_manager import window_manager
    
    if sys.platform != "win32":
        pytest.skip("Windows only")
    
    # List should have verified
    result = json.loads(window_manager("list"))
    assert result["success"] is True
    assert result["verified"] is True
    assert "post_state" in result


# ─── Test Open Application Post_State ───────────────────────────────────────

@pytest.mark.asyncio
async def test_open_application_post_state():
    """Test open_application returns post_state."""
    from nexus_tools.tools.t23_open_application import open_application
    
    if sys.platform != "win32":
        pytest.skip("Windows only")
    
    # Test with a simple app that should exist
    result = json.loads(open_application("notepad"))
    assert "success" in result
    assert "post_state" in result
    if result["success"]:
        assert result["post_state"]["pid"] is not None
        assert "launch_method" in result["post_state"]


# ─── Test Reflex Router Undo ────────────────────────────────────────────────

def test_reflex_router_undo():
    """Test reflex router matches undo phrases."""
    from nexus_brain.reflex_router import ReflexRouter
    
    router = ReflexRouter()
    
    # Test various undo phrases
    for phrase in ["undo that", "undo last action", "revert last change", "ctrl z", "control z"]:
        decisions = router.route(phrase)
        assert len(decisions) == 1
        assert decisions[0].intent == "undo"
        assert decisions[0].tool_name == "personal_ops"
        assert decisions[0].tool_args["action"] == "undo"
        assert decisions[0].confidence == 0.99


# ─── Test Live Session Vision Watch ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_live_session_vision_watch_flags():
    """Test live session has new vision watch flags."""
    from nexus_brain.live_session import GeminiLiveSession, LiveRuntimeConfig
    
    config = LiveRuntimeConfig(api_key="test-key", vision_enabled=True)
    session = GeminiLiveSession(config)
    
    assert hasattr(session, "_vision_watch_enabled")
    assert hasattr(session, "_video_session_started_at")
    assert hasattr(session, "_last_sent_thumbnail")
    assert session._vision_watch_enabled is False
    assert session._video_session_started_at is None
    assert session._last_sent_thumbnail is None


# ─── Test Approval Store Integration ────────────────────────────────────────

def test_approval_store_queue_action():
    """Test approval store queues DESTRUCTIVE_OR_EXTERNAL actions."""
    from nexus_brain.approval_store import get_approval_store, TIER_HIGH, STATUS_PENDING
    
    store = get_approval_store()
    
    act = store.queue_action(
        action_type="web_tools:browser_ghost",
        description="Open browser",
        payload={"url": "https://example.com"},
        permission_key="web_tools:browser_ghost",
        tier=TIER_HIGH,
    )
    
    assert act.status == STATUS_PENDING
    assert act.tier == TIER_HIGH
    assert act.action_type == "web_tools:browser_ghost"


# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    pytest.main([__file__, "-v"])