"""Thread-safe mid-flight steering interrupt signal for batch/draw_path execution."""

from __future__ import annotations

import threading
from typing import Optional

_LOCK = threading.Lock()
_PENDING_STEER: Optional[str] = None


def request_steer(instruction: str) -> None:
    """Signal an active batch/draw_path to halt cleanly before the next step."""
    global _PENDING_STEER
    with _LOCK:
        _PENDING_STEER = str(instruction or "").strip() or "redirect"


def consume_steer_interrupt() -> Optional[str]:
    """Return and clear any pending steering instruction (None if none)."""
    global _PENDING_STEER
    with _LOCK:
        msg, _PENDING_STEER = _PENDING_STEER, None
        return msg


def clear_steer_interrupt() -> None:
    global _PENDING_STEER
    with _LOCK:
        _PENDING_STEER = None
