"""
NEXUS AI v4.0 — Persistent Background Task Scheduler
Inspired by OpenJarvis scheduler primitives.

Supports:
  - "once": relative duration ("60", "5m", "2h") or ISO-8601 timestamp
  - "interval": recurring every N seconds/minutes/hours ("300", "10m", "1h")
  - "daily": recurring daily at HH:MM (local time)
Persisted to APP_ROOT/schedules.json.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import lru_cache
import json
import logging
from pathlib import Path
import re
import threading
import uuid
from typing import Callable, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.scheduler")

_DURATION_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([smhd]?)\s*$", re.I)


def _parse_duration_seconds(value: str) -> Optional[float]:
    m = _DURATION_RE.match(value or "")
    if not m:
        return None
    amount = float(m.group(1))
    unit = m.group(2).lower()
    multiplier = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    return max(1.0, amount * multiplier)


def compute_next_run(
    schedule_type: str, schedule_value: str, now: Optional[datetime] = None
) -> Optional[datetime]:
    """Compute the next run datetime (local naive) for a schedule."""
    now = now or datetime.now()
    stype = (schedule_type or "").strip().lower()
    val = (schedule_value or "").strip()

    if stype == "once":
        secs = _parse_duration_seconds(val)
        if secs is not None:
            return now + timedelta(seconds=secs)
        try:
            return datetime.fromisoformat(val)
        except ValueError:
            return None

    if stype == "interval":
        secs = _parse_duration_seconds(val)
        if secs is None:
            return None
        return now + timedelta(seconds=secs)

    if stype == "daily":
        try:
            hour_s, min_s = val.split(":", 1)
            target = now.replace(
                hour=int(hour_s), minute=int(min_s), second=0, microsecond=0
            )
            if target <= now:
                target += timedelta(days=1)
            return target
        except Exception:
            return None

    return None


@dataclass
class ScheduledTask:
    id: str
    prompt: str
    schedule_type: str  # "once" | "interval" | "daily"
    schedule_value: str
    status: str = "active"  # "active" | "completed" | "cancelled"
    next_run: Optional[str] = None
    last_run: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Optional[str]]:
        return {
            "id": self.id,
            "prompt": self.prompt,
            "schedule_type": self.schedule_type,
            "schedule_value": self.schedule_value,
            "status": self.status,
            "next_run": self.next_run,
            "last_run": self.last_run,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "ScheduledTask":
        return cls(
            id=data["id"],
            prompt=data["prompt"],
            schedule_type=data["schedule_type"],
            schedule_value=data["schedule_value"],
            status=data.get("status", "active"),
            next_run=data.get("next_run"),
            last_run=data.get("last_run"),
            created_at=data.get("created_at", datetime.now().isoformat()),
        )


class TaskScheduler:
    """JSON-backed background scheduler for timed and recurring prompts."""

    def __init__(
        self,
        store_path: Optional[Path] = None,
        poll_interval: float = 15.0,
    ) -> None:
        self._store_path = store_path or (APP_ROOT / "schedules.json")
        self._poll_interval = poll_interval
        self._lock = threading.Lock()
        self._tasks: Dict[str, ScheduledTask] = {}
        self._callback: Optional[Callable[[ScheduledTask], None]] = None
        self._pause_check: Optional[Callable[[], bool]] = None
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._load()

    def set_callback(self, callback: Callable[[ScheduledTask], None]) -> None:
        self._callback = callback

    def schedule(
        self,
        prompt: str,
        schedule_type: str = "once",
        schedule_value: str = "60",
    ) -> ScheduledTask:
        next_dt = compute_next_run(schedule_type, schedule_value)
        if next_dt is None:
            raise ValueError(
                f"Invalid schedule: type={schedule_type!r}, value={schedule_value!r}"
            )
        task = ScheduledTask(
            id=uuid.uuid4().hex[:8],
            prompt=prompt.strip(),
            schedule_type=schedule_type.lower().strip(),
            schedule_value=schedule_value.strip(),
            status="active",
            next_run=next_dt.isoformat(),
        )
        with self._lock:
            self._tasks[task.id] = task
            self._save()
        logger.info("Scheduled task %s (%s=%s)", task.id, task.schedule_type, task.schedule_value)
        return task

    def list_tasks(self, include_inactive: bool = False) -> List[ScheduledTask]:
        with self._lock:
            tasks = list(self._tasks.values())
        if not include_inactive:
            return [t for t in tasks if t.status == "active"]
        return tasks

    def cancel(self, task_id: str) -> bool:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task or task.status != "active":
                return False
            task.status = "cancelled"
            self._save()
        return True

    def set_pause_check(self, pause_check: Optional[Callable[[], bool]]) -> None:
        self._pause_check = pause_check

    def run_due_tasks(self, now: Optional[datetime] = None) -> List[ScheduledTask]:
        if self._pause_check is not None:
            try:
                if self._pause_check():
                    return []
            except Exception:
                pass
        now = now or datetime.now()
        due: List[ScheduledTask] = []
        with self._lock:
            for task in self._tasks.values():
                if task.status != "active" or not task.next_run:
                    continue
                try:
                    due_at = datetime.fromisoformat(task.next_run)
                except ValueError:
                    continue
                if due_at <= now:
                    task.last_run = now.isoformat()
                    if task.schedule_type == "once":
                        task.status = "completed"
                        task.next_run = None
                    else:
                        nxt = compute_next_run(task.schedule_type, task.schedule_value, now=now)
                        task.next_run = nxt.isoformat() if nxt else None
                    due.append(task)
            if due:
                self._save()

        for task in due:
            if self._callback:
                try:
                    self._callback(task)
                except Exception as e:
                    logger.warning("Scheduled task %s callback error: %s", task.id, e)
        return due

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="nexus-scheduler"
        )
        self._thread.start()
        logger.info("TaskScheduler started (poll=%.1fs)", self._poll_interval)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.run_due_tasks()
            except Exception as e:
                logger.debug("Scheduler poll error: %s", e)
            self._stop_event.wait(self._poll_interval)

    def _load(self) -> None:
        if not self._store_path.exists():
            return
        try:
            data = json.loads(self._store_path.read_text(encoding="utf-8"))
            for item in data:
                t = ScheduledTask.from_dict(item)
                self._tasks[t.id] = t
        except Exception as e:
            logger.warning("Failed to load schedules from %s: %s", self._store_path, e)

    def _save(self) -> None:
        try:
            self._store_path.parent.mkdir(parents=True, exist_ok=True)
            payload = [t.to_dict() for t in self._tasks.values()]
            self._store_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning("Failed to save schedules: %s", e)


@lru_cache(maxsize=1)
def get_task_scheduler() -> TaskScheduler:
    """Return the singleton TaskScheduler instance."""
    return TaskScheduler()
