"""Headless unit tests for Skydive-exact cursor state machine, speed tiers, parked-mouse & hover-dismiss."""

from __future__ import annotations

from nexus_ui.cursor_controller import (
    CursorController,
    cubic_bezier_arc,
    hit_test_annotation_close,
    hit_test_annotation_hover,
)
from nexus_ui.overlay_renderer import render_fullscreen_overlay_bgra


def test_cursor_lifecycle_idle_hidden_fade_in_typing_and_autofade():
    ctrl = CursorController(screen_w=1920, screen_h=1080)
    # 1. Completely hidden at boot / idle
    snap0 = ctrl.tick(now=100.0)
    assert snap0.state == "idle"
    assert snap0.visible is False
    assert snap0.alpha == 0.0

    # 2. First action of turn spawns near top-center Command Island and fades in
    sx, sy = ctrl.begin_action(600, 400, label="Clicking", now=101.0)
    assert (sx, sy) == (960, 48)
    assert ctrl.state == "fade_in" and ctrl.alpha == 1.0

    # 3. Typing anchor shifts beside box without covering typed text
    ax, ay = ctrl.enter_typing_anchor(500, 300, now=101.5)
    assert ax < 500 and ctrl.state == "typing" and ctrl.label == "Typing…"

    # 4. Turn complete -> 1.8s dwell -> 250ms smooth fade-out -> idle (alpha=0)
    ctrl.complete_turn(now=102.0)
    assert ctrl.tick(now=103.5).visible is True
    assert ctrl.tick(now=103.9).state == "fade_out"
    snap_end = ctrl.tick(now=104.2)
    assert snap_end.state == "idle"
    assert snap_end.visible is False
    assert snap_end.alpha == 0.0


def test_speed_tiers_modes_and_parked_mouse_restoration():
    ctrl = CursorController()
    ctrl.configure(pointer_mode="agent_cursor", speed_tier="deliberate", accent_preset="skydive_cobalt")
    assert ctrl.pointer_mode == "agent_cursor"
    assert ctrl.speed_timings_ms() == (380, 110)
    assert ctrl.accent_hex() == "#2563EB"

    ctrl.configure(pointer_mode="system_cursor", speed_tier="balanced", accent_preset="sovereign_crimson")
    assert ctrl.pointer_mode == "system_cursor"
    assert ctrl.speed_timings_ms() == (190, 35)
    assert ctrl.accent_hex() == "#E11D48"

    ctrl.configure(speed_tier="fast")
    assert ctrl.speed_timings_ms() == (75, 0)

    # Parked-mouse restoration: restore if cursor is still at target, skip if user moved > 35px away
    assert CursorController.should_restore_parked_pos(500, 400, 502, 401) is True
    assert CursorController.should_restore_parked_pos(700, 400, 500, 400) is False

    # Cubic bezier arc starts at p0, ends at p3, and curves slightly in between
    assert cubic_bezier_arc((100, 100), (500, 500), 0.0) == (100, 100)
    assert cubic_bezier_arc((100, 100), (500, 500), 1.0) == (500, 500)


def test_mouse_yield_handover_and_annotation_hover_dismiss():
    ctrl = CursorController()
    ctrl.begin_action(400, 300, now=10.0)
    ctrl.move_to(400, 300, now=10.1)
    # Physical mouse moves > 35px -> immediate yield ("Paused — Your Control") -> fades to idle
    assert ctrl.on_user_mouse_move(200, 200, 100, 100, now=10.2) is True
    assert ctrl.state == "paused_yield" and ctrl.alpha == 0.45 and "Paused" in ctrl.label
    assert ctrl.tick(now=11.5).state == "idle"

    anns = [{"shape": "circle", "x": 300, "y": 250, "radius": 32, "label": "Click here", "color": "#10B981"}]
    assert hit_test_annotation_hover(305, 255, anns) == 0
    assert hit_test_annotation_close(300 - 32, 250 - 32, anns) == 0
    assert hit_test_annotation_close(800, 800, anns) is None

    # Smoke test fullscreen renderer with hover-× and action-anchored review card
    raw = render_fullscreen_overlay_bgra(
        800, 600,
        cursor_pos=(300, 250), cursor_label="Review", cursor_status="review",
        annotations=anns, hovered_ann_idx=0, active_border=True, border_color="#10B981",
        banner={"label": "Delete file?", "remaining_s": 2.4, "fraction": 0.8, "anchor_pos": (300, 250)},
    )
    assert len(raw) == 800 * 600 * 4
