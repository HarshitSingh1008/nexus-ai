"""NEXUS AI v6.4 — Action-Anchored Safety Diff Cards with Secret Redaction & Clamping."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

_SECRET_PATTERNS = (
    (re.compile(r"Bearer\s+[A-Za-z0-9._\-]{8,}", re.I), "Bearer [REDACTED]"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{12,}"), "[REDACTED_KEY]"),
    (re.compile(r"\bsk-[0-9A-Za-z_\-]{12,}"), "[REDACTED_KEY]"),
    (re.compile(r"\bghp_[0-9A-Za-z]{12,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"(?i)(token|password|secret|api_key)\s*=\s*[^\s'\"]+"), r"\1=[REDACTED]"),
)


def redact_preview_text(text: str) -> str:
    out = str(text or "")
    for pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


@dataclass
class SafetyDiffCard:
    action: str
    target: str
    risk_level: str = "HIGH"
    preview_lines: List[str] = field(default_factory=list)
    anchor_xy: Optional[Tuple[int, int]] = None
    controls_text: str = "ENTER · APPROVE   |   ESC×2 · ABORT"


def build_safety_card(
    action: str,
    target: str,
    risk_level: str = "HIGH",
    preview_lines: Optional[List[str]] = None,
    anchor_xy: Optional[Tuple[int, int]] = None,
) -> SafetyDiffCard:
    safe_target = redact_preview_text(target)[:160]
    safe_lines = [redact_preview_text(ln)[:120] for ln in (preview_lines or [])[:4]]
    return SafetyDiffCard(
        action=str(action or "action").upper(),
        target=safe_target,
        risk_level=str(risk_level or "HIGH").upper(),
        preview_lines=safe_lines,
        anchor_xy=(int(anchor_xy[0]), int(anchor_xy[1])) if anchor_xy else None,
    )


def compute_safety_card_rect(
    anchor_x: int,
    anchor_y: int,
    card_w: int,
    card_h: int,
    screen_w: int,
    screen_h: int,
) -> Tuple[int, int, int, int]:
    """Anchor card beside cursor (anchor_x+28, anchor_y+20) and clamp inside work area."""
    w = min(int(card_w), max(160, int(screen_w) - 32))
    h = min(int(card_h), max(80, int(screen_h) - 80))

    x = int(anchor_x) + 28
    if x + w > int(screen_w) - 16:
        x = int(anchor_x) - w - 20
    x = max(16, min(int(screen_w) - w - 16, x))

    y = int(anchor_y) + 20
    if y + h > int(screen_h) - 64:
        y = int(anchor_y) - h - 16
    y = max(16, min(int(screen_h) - h - 64, y))

    return (x, y, w, h)
