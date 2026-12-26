"""Headless unit tests for Borderless Living Corner Companion & DPI rcWork sizing."""

from __future__ import annotations

from nexus_ui.corner_companion import (
    CompanionState,
    CornerCompanion,
    compute_companion_position,
    render_companion_bgra,
)
from nexus_ui.webview_app import compute_work_area_bounds


def test_dpi_work_area_bounds_and_companion_corner_anchor():
    # 125% DPI logical 1536x816 & physical 1920x1032
    assert compute_work_area_bounds((0, 0, 1536, 816), maximized=True) == (0, 0, 1536, 816)
    assert compute_work_area_bounds((0, 0, 1920, 1032), maximized=True) == (0, 0, 1920, 1032)

    rx, ry, rw, rh = compute_work_area_bounds((0, 0, 1920, 1032), maximized=False)
    assert (rw, rh) == (1632, 877) and rx > 0 and ry > 0

    cx, cy = compute_companion_position((0, 0, 1920, 1032), size_px=72)
    assert (cx, cy) == (1920 - 72 - 18, 1032 - 72 - 14)


def test_companion_state_animations_and_per_pixel_alpha_render():
    comp = CompanionState()
    for st in ("STANDBY", "LISTENING", "SPEAKING", "THINKING"):
        comp.brain_state = st
        comp.mic_rms = 0.6
        comp.speaker_rms = 0.8
        a0 = comp.ring_angles
        comp.step(0.033, now=10.0)
        assert comp.ring_angles != a0
        raw = render_companion_bgra(72, comp, now=10.0)
        assert len(raw) == 72 * 72 * 4
        # Corners must remain transparent (borderless, no rectangular box)
        assert raw[3] == 0


def test_companion_left_click_and_right_click_menu_routing(monkeypatch):
    monkeypatch.setenv("NEXUS_HEADLESS_COMPANION", "1")
    events = []
    cc = CornerCompanion(
        on_left_click=lambda: events.append("toggle_listen"),
        on_open_fullscreen=lambda: events.append("open_fullscreen"),
        on_test_voice=lambda: events.append("test_voice"),
        on_close_app=lambda: events.append("close_app"),
    )
    cc.show()
    assert cc.state.visible is True
    cc.handle_left_click()
    assert cc.state.ripple_until > 0
    cc.handle_menu_action(1001)
    cc.handle_menu_action(1002)
    cc.handle_menu_action(1003)
    cc.handle_menu_action(1004)
    cc.hide()
    assert cc.state.visible is False
    assert events == ["toggle_listen", "open_fullscreen", "toggle_listen", "test_voice", "close_app"]
