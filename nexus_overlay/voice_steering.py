"""NEXUS AI v6.3 — Thread-Safe Right-Alt Mid-Turn Voice Steering Controller."""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional


class VoiceSteeringController:
    """Routes Right-Alt/voice redirects during active execution into a step-polled steer queue."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._active = False
        self._task_id: Optional[str] = None
        self._pending: List[Dict[str, Any]] = []

    def set_task_active(self, active: bool, task_id: Optional[str] = None) -> None:
        with self._lock:
            self._active = bool(active)
            self._task_id = task_id if active else None

    def is_task_active(self) -> bool:
        with self._lock:
            return bool(self._active)

    def enqueue_steer(self, instruction: str, *, source: str = "right_alt") -> Dict[str, Any]:
        txt = str(instruction or "").strip()
        item = {
            "instruction": txt,
            "source": str(source or "right_alt"),
            "task_id": self._task_id,
            "ts": time.time(),
        }
        with self._lock:
            if txt:
                self._pending.append(item)
        if txt:
            from nexus_overlay.event_bridge import emit_rolling_caption

            emit_rolling_caption("user", f"STEER RECEIVED: {txt}", badge="STEER", reset=True)
        return item

    def route_utterance(self, instruction: str, *, source: str = "right_alt") -> bool:
        """If a task is actively executing, enqueue as mid-turn steer and return True."""
        with self._lock:
            if not self._active:
                return False
        if not str(instruction or "").strip():
            return False
        self.enqueue_steer(instruction, source=source)
        return True

    def consume_pending_steers(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._pending)
            self._pending.clear()
            return items

    def clear(self) -> None:
        with self._lock:
            self._pending.clear()


_STEER_CTL: Optional[VoiceSteeringController] = None
_STEER_LOCK = threading.Lock()


def get_voice_steering() -> VoiceSteeringController:
    global _STEER_CTL
    with _STEER_LOCK:
        if _STEER_CTL is None:
            _STEER_CTL = VoiceSteeringController()
        return _STEER_CTL
