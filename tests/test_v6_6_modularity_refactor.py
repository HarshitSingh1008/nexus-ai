"""v6.6 Phase 6 modularity refactor & unified event bridge tests."""

from __future__ import annotations

import importlib
from pathlib import Path
from unittest.mock import MagicMock


def test_facade_reexports_intact():
    """All public symbols remain importable from the 4 slimmed facades."""
    uia = importlib.import_module("nexus_tools.win_driver.uia_actions")
    for sym in (
        "build_da_response",
        "collect_post_action_state",
        "check_editable_focus",
        "handle_type_action",
        "handle_paste_action",
        "handle_elements",
        "handle_click_element",
        "handle_click_mark",
        "handle_click_control",
        "handle_type_element",
        "handle_scroll_action",
        "handle_dry_run",
        "dispatch_window_action",
        "ensure_target_window_focus",
    ):
        assert hasattr(uia, sym), f"Missing {sym} on uia_actions"

    ci = importlib.import_module("nexus_overlay.core_integration")
    for sym in (
        "HudStateMachine",
        "OverlayIntegration",
        "OverlayState",
        "sanitize_for_chat",
        "get_overlay_integration",
    ):
        assert hasattr(ci, sym), f"Missing {sym} on core_integration"

    ls = importlib.import_module("nexus_brain.live_session")
    for sym in ("GeminiLiveSession", "LiveRuntimeConfig", "build_tool_declarations"):
        assert hasattr(ls, sym), f"Missing {sym} on live_session"

    da = importlib.import_module("nexus_tools.tools.t06_desktop_automation")
    assert hasattr(da, "desktop_automation")


def test_extracted_submodules_under_320_lines():
    """Every extracted v6.6 submodule and event_bridge stays concise."""
    expected = {
        "nexus_overlay/event_bridge.py": 160,
        "nexus_tools/win_driver/uia_queries.py": 320,
        "nexus_tools/win_driver/uia_window_ops.py": 320,
        "nexus_overlay/turn_router.py": 320,
        "nexus_brain/live_rollover.py": 320,
        "nexus_tools/win_driver/desktop_dispatch.py": 320,
    }
    for rel, max_lines in expected.items():
        path = Path(rel)
        assert path.exists(), f"Missing extracted submodule: {rel}"
        count = len(path.read_text(encoding="utf-8").splitlines())
        assert count <= max_lines, f"{rel} has {count} lines (max {max_lines})"


def test_event_bridge_dispatches_captions_tools_and_final_reply():
    """Unified event_bridge routes captions, tool events, and final replies."""
    from nexus_overlay.event_bridge import (
        emit_final_reply,
        emit_rolling_caption,
        emit_tool_event,
    )

    ws = MagicMock()
    cursor = MagicMock()

    emit_rolling_caption("NEXUS", "Working on it", cursor=cursor, ws=ws, badge="FAST")
    cursor.set_rolling_caption.assert_called_once()
    ws.send_subtitle_update.assert_called_once()

    emit_tool_event("fast_path", "completed", "Muted audio", ws=ws)
    ws.send_tool_event.assert_called_once_with(
        "fast_path", "completed", duration_ms=0.0, detail="Muted audio"
    )

    emit_final_reply("Volume muted.", ws=ws, cursor=cursor, set_idle=True)
    ws.send_subtitle_update.assert_called()
    ws.send_state.assert_called_with("idle")
