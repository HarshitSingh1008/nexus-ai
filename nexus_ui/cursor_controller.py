"""Pure headless Skydive-exact cursor physics, lifecycle state machine & hit-testing."""

from __future__ import annotations

import math
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

SPEED_TIERS: Dict[str, Tuple[int, int]] = {
    "deliberate": (380, 110),
    "balanced": (190, 35),
    "fast": (75, 0),
    # Legacy aliases mapped cleanly
    "slow": (380, 110),
    "normal": (190, 35),
    "instant": (0, 0),
}

ACCENT_PRESETS: Dict[str, str] = {
    "skydive_cobalt": "#2563EB",
    "sovereign_crimson": "#E11D48",
}


def cubic_bezier_arc(
    p0: Tuple[float, float],
    p3: Tuple[float, float],
    t: float,
    arc_sign: float = 1.0,
) -> Tuple[int, int]:
    """Evaluate a natural slight-curve cubic-bezier flight path with ease-out deceleration."""
    u = max(0.0, min(1.0, float(t)))
    # Ease-out cubic deceleration
    e = 1.0 - (1.0 - u) ** 3
    dx, dy = p3[0] - p0[0], p3[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 2.0:
        return int(round(p3[0])), int(round(p3[1]))
    # Perpendicular offset proportional to distance (capped at 28px)
    offset = min(28.0, dist * 0.08) * arc_sign
    nx, ny = -dy / dist, dx / dist
    c1 = (p0[0] + dx * 0.28 + nx * offset, p0[1] + dy * 0.28 + ny * offset)
    c2 = (p0[0] + dx * 0.72 + nx * offset * 0.6, p0[1] + dy * 0.72 + ny * offset * 0.6)
    inv = 1.0 - e
    x = (inv ** 3) * p0[0] + 3 * (inv ** 2) * e * c1[0] + 3 * inv * (e ** 2) * c2[0] + (e ** 3) * p3[0]
    y = (inv ** 3) * p0[1] + 3 * (inv ** 2) * e * c1[1] + 3 * inv * (e ** 2) * c2[1] + (e ** 3) * p3[1]
    return int(round(x)), int(round(y))


def annotation_close_hitbox(ann: Dict[str, Any]) -> Tuple[int, int, int, int]:
    """Return (x0, y0, x1, y1) for the upper-left '×' dismiss button of a glass annotation."""
    sh = str(ann.get("shape") or "circle").lower()
    x, y = int(ann.get("x", 0)), int(ann.get("y", 0))
    rad = max(8, int(ann.get("radius") or 32))
    if sh == "circle":
        ax, ay = x - rad, y - rad
    elif sh == "box" and ann.get("x2") is not None and ann.get("y2") is not None:
        ax, ay = min(x, int(ann["x2"])), min(y, int(ann["y2"]))
    else:
        ax, ay = x - 12, y - 12
    return (ax - 10, ay - 10, ax + 10, ay + 10)


def hit_test_annotation_close(mx: int, my: int, annotations: List[Dict[str, Any]]) -> Optional[int]:
    """Return index of annotation whose upper-left '×' hitbox contains (mx, my), else None."""
    for idx, ann in enumerate(annotations):
        x0, y0, x1, y1 = annotation_close_hitbox(ann)
        if x0 <= mx <= x1 and y0 <= my <= y1:
            return idx
    return None


def hit_test_annotation_hover(mx: int, my: int, annotations: List[Dict[str, Any]]) -> Optional[int]:
    """Return index of annotation hovered by (mx, my) so its '×' button can be revealed."""
    for idx, ann in enumerate(annotations):
        x, y = int(ann.get("x", 0)), int(ann.get("y", 0))
        rad = max(24, int(ann.get("radius") or 32) + 14)
        if math.hypot(mx - x, my - y) <= rad:
            return idx
        x0, y0, x1, y1 = annotation_close_hitbox(ann)
        if x0 - 6 <= mx <= x1 + 6 and y0 - 6 <= my <= y1 + 6:
            return idx
    return None


@dataclass
class CursorSnapshot:
    state: str
    visible: bool
    alpha: float
    scale: float
    x: int
    y: int
    label: str
    accent_hex: str


class CursorController:
    """Skydive-exact cursor state machine: idle-hidden -> fade-in -> active/typing -> dwell -> fade-out."""

    def __init__(self, *, screen_w: int = 1920, screen_h: int = 1080) -> None:
        self.screen_w = max(320, int(screen_w))
        self.screen_h = max(240, int(screen_h))
        self.pointer_mode: str = "agent_cursor"  # "agent_cursor" | "system_cursor"
        self.speed_tier: str = "balanced"
        self.accent_preset: str = "sovereign_crimson"
        self.state: str = "idle"
        self.alpha: float = 0.0
        self.scale: float = 0.85
        self.x: int = self.screen_w // 2
        self.y: int = 48
        self.label: str = ""
        self.turn_active: bool = False
        self.state_changed_at: float = time.monotonic()
        self.dwell_until: float = 0.0
        self.yield_until: float = 0.0
        self.parked_user_pos: Optional[Tuple[int, int]] = None
        self.synthetic_window_until: float = 0.0

    def configure(
        self,
        *,
        pointer_mode: Optional[str] = None,
        speed_tier: Optional[str] = None,
        accent_preset: Optional[str] = None,
    ) -> None:
        if pointer_mode in ("agent_cursor", "system_cursor"):
            self.pointer_mode = pointer_mode
        if speed_tier and speed_tier.lower() in SPEED_TIERS:
            self.speed_tier = speed_tier.lower()
        if accent_preset and accent_preset.lower() in ACCENT_PRESETS:
            self.accent_preset = accent_preset.lower()

    def speed_timings_ms(self) -> Tuple[int, int]:
        if os.environ.get("NEXUS_FAST_CURSOR", "").strip() in ("1", "true", "True"):
            return (0, 0)
        return SPEED_TIERS.get(self.speed_tier, (190, 35))

    def accent_hex(self) -> str:
        return ACCENT_PRESETS.get(self.accent_preset, "#E11D48")

    def begin_action(self, target_x: int, target_y: int, *, label: str = "Pointing", now: Optional[float] = None) -> Tuple[int, int]:
        """Fade in from Command Island on new turn (or last active pos within same turn)."""
        t = time.monotonic() if now is None else float(now)
        if not self.turn_active or self.state in ("idle", "fade_out"):
            self.x, self.y = self.screen_w // 2, 48
            self.state = "fade_in"
            self.alpha = 1.0
            self.scale = 1.0
        else:
            self.state = "active"
            self.alpha = 1.0
            self.scale = 1.0
        self.turn_active = True
        self.label = label
        self.state_changed_at = t
        return self.x, self.y

    def move_to(self, target_x: int, target_y: int, *, label: str = "Pointing", now: Optional[float] = None) -> None:
        t = time.monotonic() if now is None else float(now)
        self.x, self.y = int(target_x), int(target_y)
        self.state = "typing" if "typing" in label.lower() else "active"
        self.alpha = 1.0
        self.scale = 1.0
        self.label = label
        self.state_changed_at = t

    def enter_typing_anchor(self, box_x: int, box_y: int, *, now: Optional[float] = None) -> Tuple[int, int]:
        """Anchor cursor to input box edge with 'Typing…' badge so it never covers typed text."""
        t = time.monotonic() if now is None else float(now)
        ax = max(16, int(box_x) - 18)
        ay = max(16, int(box_y))
        self.x, self.y = ax, ay
        self.state = "typing"
        self.alpha = 1.0
        self.scale = 1.0
        self.label = "Typing…"
        self.state_changed_at = t
        return ax, ay

    def complete_turn(self, *, now: Optional[float] = None) -> None:
        """Start 1.8s dwell before 250ms smooth fade-out to idle (alpha=0)."""
        t = time.monotonic() if now is None else float(now)
        if self.state == "idle":
            return
        self.state = "dwell"
        self.dwell_until = t + 1.8
        self.state_changed_at = t

    def tick(self, *, now: Optional[float] = None) -> CursorSnapshot:
        """Advance dwell / fade-out / yield timers deterministically."""
        t = time.monotonic() if now is None else float(now)
        if self.state == "dwell" and t >= self.dwell_until:
            self.state = "fade_out"
            self.state_changed_at = t
        elif self.state == "fade_out":
            frac = min(1.0, (t - self.state_changed_at) / 0.25)
            self.alpha = max(0.0, 1.0 - frac)
            if frac >= 1.0:
                self.state = "idle"
                self.alpha = 0.0
                self.scale = 0.85
                self.turn_active = False
        elif self.state == "paused_yield" and t >= self.yield_until:
            self.state = "idle"
            self.alpha = 0.0
            self.turn_active = False
        return CursorSnapshot(
            state=self.state,
            visible=self.alpha > 0.01 and self.state != "idle",
            alpha=self.alpha,
            scale=self.scale,
            x=self.x,
            y=self.y,
            label=self.label,
            accent_hex=self.accent_hex(),
        )

    def on_user_mouse_move(self, ux: int, uy: int, last_ux: int, last_uy: int, *, now: Optional[float] = None) -> bool:
        """'Your Mouse Wins': yield immediately if user moves > 35px outside synthetic window."""
        t = time.monotonic() if now is None else float(now)
        if t < self.synthetic_window_until or self.state == "idle":
            return False
        if math.hypot(ux - last_ux, uy - last_uy) > 35.0:
            self.state = "paused_yield"
            self.alpha = 0.45
            self.label = "Paused — Your Control"
            self.yield_until = t + 1.2
            self.turn_active = False
            return True
        return False

    def hard_stop(self) -> None:
        self.state = "idle"
        self.alpha = 0.0
        self.scale = 0.85
        self.turn_active = False
        self.label = ""

    @staticmethod
    def should_restore_parked_pos(cur_x: int, cur_y: int, target_x: int, target_y: int) -> bool:
        """Restore parked user cursor only if user did not manually move it away during click."""
        return math.hypot(cur_x - target_x, cur_y - target_y) <= 35.0
