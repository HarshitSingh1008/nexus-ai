"""NEXUS AI v6.0-M2 — GUI Grounding, <150ms Post-Action Diff & Helium Latency Tuning Tests."""

from __future__ import annotations

import numpy as np

from nexus_brain.thinking_executor import select_thinking_level, select_thinking_timeout_ms


def test_m2_thinking_level_and_timeout_tiers():
    """select_thinking_level maps fast->minimal, standard->low, complex->medium, retry->high, deep->xhigh."""
    assert select_thinking_level(mode="search") == "minimal"
    assert select_thinking_level(mode="fast") == "minimal"
    assert select_thinking_level(mode="standard", retry_count=0) == "low"
    assert select_thinking_level(mode="complex", retry_count=0) == "medium"
    assert select_thinking_level(mode="standard", retry_count=1) == "high"
    assert select_thinking_level(mode="deep") == "xhigh"

    assert 15000 <= select_thinking_timeout_ms("minimal") <= 25000
    assert 15000 <= select_thinking_timeout_ms("low") <= 25000
    assert select_thinking_timeout_ms("medium") >= 35000
    assert select_thinking_timeout_ms("high") >= 35000
    assert select_thinking_timeout_ms("xhigh") >= 35000


def test_m2_compute_action_diff_pixel_window_and_no_change():
    """compute_action_diff detects pixel changes, window changes, and emits hint when unchanged."""
    from nexus_tools.win_driver.action_verifier import compute_action_diff

    patch_a = np.zeros((128, 128), dtype=np.uint8)
    patch_b = np.full((128, 128), 40, dtype=np.uint8)

    before = {"hwnd": 100, "title": "Notepad", "patch": patch_a}
    after_px = {"hwnd": 100, "title": "Notepad", "patch": patch_b}
    d_px = compute_action_diff(before, after_px)
    assert d_px["verified_change"] is True
    assert d_px["window_changed"] is False
    assert d_px["patch_delta_pct"] >= 1.2
    assert d_px["elapsed_ms"] < 150.0

    after_win = {"hwnd": 200, "title": "Save As", "patch": patch_a}
    d_win = compute_action_diff(before, after_win)
    assert d_win["verified_change"] is True
    assert d_win["window_changed"] is True

    after_same = {"hwnd": 100, "title": "Notepad", "patch": patch_a.copy()}
    d_none = compute_action_diff(before, after_same)
    assert d_none["verified_change"] is False
    assert d_none["window_changed"] is False
    assert "set_of_mark" in d_none["hint"]


def test_m2_wait_for_editable_focus_recovers_after_dialog_transition(monkeypatch):
    """wait_for_editable_focus polls briefly when Desktop pane transitions to an editable dialog control."""
    from nexus_tools.win_driver import action_verifier

    states = iter([
        {"title": "Program Manager", "control_type": "Pane", "name": "Desktop 1"},
        {"title": "Save As", "control_type": "Edit", "name": "File name:"},
    ])

    res = action_verifier.wait_for_editable_focus(
        probe_fn=lambda: next(states, {"title": "Save As", "control_type": "Edit", "name": "File name:"}),
        timeout_s=0.45,
        step_s=0.02,
    )
    assert res["editable"] is True
    assert res["waited"] is True
