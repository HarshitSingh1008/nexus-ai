"""NEXUS AI v6.4 (Phase 4) — Routine Observer, Safety Diff Cards & Win32 Error 1400 Hardening."""

from __future__ import annotations


def test_v6_4_routine_observer_suggest_accept_and_dismiss(tmp_path):
    """RoutineObserver stays silent on 1st trace, suggests on 2nd repeat, compiles, and respects dismiss."""
    from nexus_brain.routine_observer import RoutineObserver
    from nexus_memory.memory_store import MemoryStore

    mem = MemoryStore(db_path=tmp_path / "mem.db")
    obs = RoutineObserver(db_path=tmp_path / "obs.db", memory_store=mem)

    trace1 = [
        {"tool": "open_application", "args": {"name": "notepad"}, "status": "success"},
        {"tool": "file_manager", "args": {"operation": "write", "path": "a.txt", "content": "1"}, "status": "success"},
        {"tool": "device_control", "args": {"action": "mute"}, "status": "success"},
    ]
    r1 = obs.record_successful_trace(trace1, "prep notes and mute")
    assert r1 is None

    trace2 = [
        {"tool": "open_application", "args": {"name": "notepad"}, "status": "success"},
        {"tool": "file_manager", "args": {"operation": "write", "path": "b.txt", "content": "2"}, "status": "success"},
        {"tool": "device_control", "args": {"action": "mute"}, "status": "success"},
    ]
    r2 = obs.record_successful_trace(trace2, "prep notes and mute")
    assert r2 is not None and r2["suggest_save"] is True

    spec = obs.accept_suggestion(r2["signature"], routine_name="prep_and_mute")
    assert spec is not None and spec.name == "prep_and_mute"
    assert obs.record_successful_trace(trace2, "prep notes and mute") is None

    # Separate signature dismissed -> never nags again
    trace_b = [
        {"tool": "web_tools", "args": {"action": "search", "query": "x"}, "status": "success"},
        {"tool": "file_manager", "args": {"operation": "write", "path": "c.txt", "content": "3"}, "status": "success"},
        {"tool": "open_application", "args": {"name": "chrome"}, "status": "success"},
    ]
    assert obs.record_successful_trace(trace_b, "search and save") is None
    sug_b = obs.record_successful_trace(trace_b, "search and save")
    assert sug_b is not None and sug_b["suggest_save"] is True
    obs.dismiss_suggestion(sug_b["signature"])
    assert obs.record_successful_trace(trace_b, "search and save") is None


def test_v6_4_safety_card_redacts_secrets_and_clamps_all_corners():
    """build_safety_card redacts tokens and compute_safety_card_rect clamps all 4 corners inside work area."""
    from nexus_ui.safety_card import build_safety_card, compute_safety_card_rect

    card = build_safety_card(
        action="run_system_command",
        target="curl -H 'Authorization: Bearer AIzaSyRealSecretToken123456789' https://example.com",
        risk_level="HIGH",
        anchor_xy=(1900, 1060),
    )
    assert "AIzaSyRealSecretToken123456789" not in card.target
    assert "ENTER · APPROVE" in card.controls_text
    assert "ESC×2 · ABORT" in card.controls_text

    for ax, ay in ((0, 0), (1920, 0), (0, 1080), (1920, 1080)):
        x, y, w, h = compute_safety_card_rect(ax, ay, 420, 130, 1920, 1080)
        assert 16 <= x and x + w <= 1920 - 16
        assert 16 <= y and y + h <= 1080 - 64


def test_v6_4_window_enumeration_survives_error_1400(monkeypatch):
    """_get_windows survives simulated WinError 1400 / PyGetWindowException without crashing."""
    import pygetwindow as gw
    from nexus_tools.tools import t10_window_manager as wm

    monkeypatch.setattr(gw, "getWindowsWithTitle", lambda _t="": (_ for _ in ()).throw(gw.PyGetWindowException("Error code from Windows: 1400 - Invalid window handle.")))
    wins = wm._get_windows()
    assert isinstance(wins, list)
