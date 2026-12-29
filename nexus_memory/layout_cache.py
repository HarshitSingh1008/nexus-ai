"""NEXUS AI v6.2 — SQLite Relative Layout Cache for Zero-LLM Repeat Grounding."""

from __future__ import annotations

import math
import sqlite3
import threading
import time
from pathlib import Path
from typing import Optional, Tuple

_CACHE_LOCK = threading.Lock()
_DEFAULT_CACHE: Optional["LayoutCache"] = None


class LayoutCache:
    """Window-relative (0.0..1.0) verified click target cache backed by SQLite."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = Path(db_path) if db_path else (Path.home() / ".nexus_ai" / "layout_cache.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self._db_path), timeout=2.0)

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS layout_targets (
                    exe_name TEXT NOT NULL,
                    window_class TEXT NOT NULL,
                    label TEXT NOT NULL,
                    rel_x REAL NOT NULL,
                    rel_y REAL NOT NULL,
                    rel_w REAL NOT NULL,
                    rel_h REAL NOT NULL,
                    hits INTEGER NOT NULL DEFAULT 1,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (exe_name, window_class, label)
                )
                """
            )
            conn.commit()

    @staticmethod
    def _norm(val: str) -> str:
        return " ".join(str(val or "").strip().lower().split())

    def record_verified(
        self,
        exe_name: str,
        window_class: str,
        label: str,
        screen_x: int,
        screen_y: int,
        window_rect: Tuple[int, int, int, int],
        *,
        box_w: int = 24,
        box_h: int = 24,
    ) -> None:
        left, top, right, bottom = window_rect
        ww = max(1, int(right - left))
        wh = max(1, int(bottom - top))
        rx = max(0.0, min(1.0, (float(screen_x) - left) / ww))
        ry = max(0.0, min(1.0, (float(screen_y) - top) / wh))
        rw = max(0.0, min(1.0, float(box_w) / ww))
        rh = max(0.0, min(1.0, float(box_h) / wh))
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO layout_targets (exe_name, window_class, label, rel_x, rel_y, rel_w, rel_h, hits, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                ON CONFLICT(exe_name, window_class, label) DO UPDATE SET
                    rel_x=excluded.rel_x, rel_y=excluded.rel_y,
                    rel_w=excluded.rel_w, rel_h=excluded.rel_h,
                    hits=layout_targets.hits + 1, updated_at=excluded.updated_at
                """,
                (self._norm(exe_name), self._norm(window_class), self._norm(label), rx, ry, rw, rh, now),
            )
            conn.commit()

    def lookup(
        self,
        exe_name: str,
        window_class: str,
        label: str,
        window_rect: Tuple[int, int, int, int],
        *,
        ttl_seconds: float = 86400.0,
    ) -> Optional[Tuple[int, int]]:
        left, top, right, bottom = window_rect
        ww = max(1, int(right - left))
        wh = max(1, int(bottom - top))
        min_ts = time.time() - float(ttl_seconds)
        with self._lock, self._connect() as conn:
            row = conn.execute(
                """
                SELECT rel_x, rel_y, updated_at FROM layout_targets
                WHERE exe_name=? AND window_class=? AND label=? AND updated_at>=?
                """,
                (self._norm(exe_name), self._norm(window_class), self._norm(label), min_ts),
            ).fetchone()
        if not row:
            return None
        cx = int(round(left + float(row[0]) * ww))
        cy = int(round(top + float(row[1]) * wh))
        return (cx, cy)

    def invalidate(self, exe_name: str, window_class: str, label: str) -> int:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM layout_targets WHERE exe_name=? AND window_class=? AND label=?",
                (self._norm(exe_name), self._norm(window_class), self._norm(label)),
            )
            conn.commit()
            return int(cur.rowcount or 0)

    def invalidate_near(
        self,
        exe_name: str,
        window_class: str,
        screen_x: int,
        screen_y: int,
        window_rect: Tuple[int, int, int, int],
        *,
        max_dist_px: float = 28.0,
    ) -> int:
        left, top, right, bottom = window_rect
        ww = max(1, int(right - left))
        wh = max(1, int(bottom - top))
        ex = self._norm(exe_name)
        wc = self._norm(window_class)
        removed = 0
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT label, rel_x, rel_y FROM layout_targets WHERE exe_name=? AND window_class=?",
                (ex, wc),
            ).fetchall()
            for lbl, rx, ry in rows:
                cx = left + float(rx) * ww
                cy = top + float(ry) * wh
                if math.hypot(cx - screen_x, cy - screen_y) <= max_dist_px:
                    conn.execute(
                        "DELETE FROM layout_targets WHERE exe_name=? AND window_class=? AND label=?",
                        (ex, wc, lbl),
                    )
                    removed += 1
            conn.commit()
        return removed


def get_layout_cache() -> LayoutCache:
    global _DEFAULT_CACHE
    with _CACHE_LOCK:
        if _DEFAULT_CACHE is None:
            _DEFAULT_CACHE = LayoutCache()
        return _DEFAULT_CACHE
