"""NEXUS AI v6.4 — Auto-Prompted Learn-Once Routine Observer."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

_OBS_LOCK = threading.Lock()
_DEFAULT_OBSERVER: Optional["RoutineObserver"] = None
_DESTRUCTIVE_OPS = frozenset({"delete", "rmdir", "unlink", "format", "kill"})


class RoutineObserver:
    """Observes repeated >=3-step deterministic tool traces and suggests 0-LLM routine compilation."""

    def __init__(self, db_path: Optional[Path] = None, memory_store: Any = None) -> None:
        self._db_path = Path(db_path) if db_path else (Path.home() / ".nexus_ai" / "routine_observer.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._memory = memory_store
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self._db_path), timeout=2.0)

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS observed_workflows (
                    signature TEXT PRIMARY KEY,
                    suggested_name TEXT NOT NULL,
                    steps_json TEXT NOT NULL,
                    seen_count INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'observed',
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def compute_signature(steps: List[Dict[str, Any]]) -> str:
        tokens = []
        for st in steps:
            tool = str(st.get("tool") or "").strip().lower()
            args = st.get("args") or {}
            op = str(args.get("action") or args.get("operation") or "").strip().lower()
            tokens.append(f"{tool}:{op}")
        return hashlib.sha1("|".join(tokens).encode("utf-8")).hexdigest()[:16]

    @staticmethod
    def _suggest_name(user_intent: str, sig: str) -> str:
        words = [w.lower() for w in re.findall(r"[a-zA-Z0-9]+", str(user_intent or ""))][:4]
        return "_".join(words) if words else f"routine_{sig[:6]}"

    def record_successful_trace(
        self,
        steps: List[Dict[str, Any]],
        user_intent: str = "",
    ) -> Optional[Dict[str, Any]]:
        clean_steps: List[Dict[str, Any]] = []
        for st in steps or []:
            if not isinstance(st, dict) or not st.get("tool"):
                continue
            if st.get("status", "success") != "success":
                return None
            args = dict(st.get("args") or {})
            op = str(args.get("action") or args.get("operation") or "").strip().lower()
            if op in _DESTRUCTIVE_OPS:
                return None
            clean_steps.append({"tool": str(st["tool"]), "args": args})

        if len(clean_steps) < 3:
            return None

        sig = self.compute_signature(clean_steps)
        s_name = self._suggest_name(user_intent, sig)
        steps_json = json.dumps(clean_steps, ensure_ascii=False)
        now = time.time()

        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT seen_count, status, suggested_name FROM observed_workflows WHERE signature=?",
                (sig,),
            ).fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO observed_workflows (signature, suggested_name, steps_json, seen_count, status, updated_at) VALUES (?, ?, ?, 1, 'observed', ?)",
                    (sig, s_name, steps_json, now),
                )
                conn.commit()
                return None

            seen_count = int(row[0]) + 1
            status = str(row[1])
            existing_name = str(row[2] or s_name)
            conn.execute(
                "UPDATE observed_workflows SET seen_count=?, steps_json=?, updated_at=? WHERE signature=?",
                (seen_count, steps_json, now, sig),
            )
            conn.commit()

        if status == "observed" and seen_count >= 2:
            return {
                "suggest_save": True,
                "signature": sig,
                "suggested_name": existing_name,
                "steps": clean_steps,
                "prompt_text": f"Save '{existing_name}' as a <50ms 0-LLM routine?",
            }
        return None

    def accept_suggestion(
        self,
        signature: str,
        routine_name: Optional[str] = None,
        *,
        compiler: Any = None,
    ) -> Any:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT suggested_name, steps_json FROM observed_workflows WHERE signature=?",
                (signature,),
            ).fetchone()
        if not row:
            return None

        name = str(routine_name or row[0] or f"routine_{signature[:6]}").strip()
        steps = json.loads(row[1])
        if compiler is None:
            from nexus_brain.routine_compiler import RoutineCompiler
            compiler = RoutineCompiler(memory_store=self._memory)
        spec = compiler.compile_from_steps(name, steps)
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE observed_workflows SET status='saved', updated_at=? WHERE signature=?",
                (time.time(), signature),
            )
            conn.commit()
        return spec

    def dismiss_suggestion(self, signature: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE observed_workflows SET status='dismissed', updated_at=? WHERE signature=?",
                (time.time(), signature),
            )
            conn.commit()


def get_routine_observer() -> RoutineObserver:
    global _DEFAULT_OBSERVER
    with _OBS_LOCK:
        if _DEFAULT_OBSERVER is None:
            _DEFAULT_OBSERVER = RoutineObserver()
        return _DEFAULT_OBSERVER
