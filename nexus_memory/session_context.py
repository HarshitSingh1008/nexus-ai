"""NEXUS AI v4.0 — Persistent session context store."""

import json
import threading
import time
from functools import lru_cache

from nexus_config.settings import APP_ROOT, get_settings


class SessionContext:
    """Thread-safe JSON-backed store for session task history and preferences."""

    def __init__(self) -> None:
        self._s = get_settings()
        self._f = APP_ROOT / "session_context.json"
        self._lock = threading.Lock()
        self._d = self._load()
        self._dirty = False
        threading.Thread(target=self._save_loop, daemon=True).start()

    def _load(self) -> dict:
        if self._f.exists():
            try:
                return json.loads(self._f.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "preferences": {},
            "task_history": [],
            "last_session": None,
            "workflow_count": 0,
            "synthesized_tools": [],
        }

    def save(self) -> None:
        with self._lock:
            self._f.write_text(json.dumps(self._d, indent=2, default=str), encoding="utf-8")
            self._dirty = False

    def _save_loop(self) -> None:
        while True:
            time.sleep(60)
            if self._dirty:
                self.save()

    def get(self, key: str, default=None):
        with self._lock:
            return self._d.get(key, default)

    def set(self, key: str, value) -> None:
        with self._lock:
            self._d[key] = value
            self._dirty = True

    def add_task(self, task_data: dict) -> None:
        with self._lock:
            self._d.setdefault("task_history", []).append(task_data)
            hist_len = self._s.WORKFLOW_HISTORY_LENGTH
            if len(self._d["task_history"]) > hist_len:
                self._d["task_history"] = self._d["task_history"][-hist_len:]
            self._dirty = True

    def get_last_task_summary(self):
        history = self.get("task_history", [])
        if not history:
            return None
        last_item = history[-1]
        status = "success" if last_item.get("success") else "failed"
        return f"'{last_item.get('task', '')}' - {status}"


@lru_cache(maxsize=1)
def get_session_context() -> SessionContext:
    return SessionContext()
