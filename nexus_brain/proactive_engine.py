"""
NEXUS AI v4.0 — Cooldown-Gated Proactive Nudge Engine
Inspired by potlakai/nus-desktop (companion/src/proactive.js).

Surfaces non-intrusive nudges for due/upcoming scheduled tasks or saved
app walkthroughs, with per-day snoozing and a 20-minute global cooldown.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable, Dict, Optional


class ProactiveEngine:
    COOLDOWN_SECONDS = 20 * 60

    def __init__(self, now_fn: Optional[Callable[[], float]] = None) -> None:
        import time

        self._now = now_fn or time.time
        self._last_nudge_at: float = 0.0
        self._last_app: str = ""
        self._shown_today: Dict[str, str] = {}
        self._snoozed_today: Dict[str, str] = {}

    def snooze(self, key: str) -> None:
        today = datetime.fromtimestamp(self._now()).strftime("%Y-%m-%d")
        self._snoozed_today[key] = today

    def tick(
        self,
        fg_process: str = "",
        upcoming_task_prompt: str = "",
        upcoming_task_id: str = "",
        has_walkthrough: bool = False,
    ) -> Optional[Dict[str, str]]:
        now = self._now()
        today = datetime.fromtimestamp(now).strftime("%Y-%m-%d")

        if now - self._last_nudge_at < self.COOLDOWN_SECONDS and self._last_nudge_at > 0:
            return None

        def _is_fresh(key: str) -> bool:
            return self._shown_today.get(key) != today and self._snoozed_today.get(key) != today

        if upcoming_task_id and upcoming_task_prompt:
            key = f"task:{upcoming_task_id}:{today}"
            if _is_fresh(key):
                self._shown_today[key] = today
                self._last_nudge_at = now
                return {"key": key, "kind": "plan", "text": f"Upcoming: {upcoming_task_prompt}"}

        proc = (fg_process or "").strip().lower()
        app_changed = bool(proc and proc != self._last_app)
        if proc:
            self._last_app = proc
        if app_changed and has_walkthrough:
            key = f"app:{proc}:{today}"
            if _is_fresh(key):
                self._shown_today[key] = today
                self._last_nudge_at = now
                return {"key": key, "kind": "app", "text": f"Saved walkthroughs available for {proc}."}

        return None
