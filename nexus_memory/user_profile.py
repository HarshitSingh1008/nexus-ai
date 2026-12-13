"""
NEXUS AI v4.0 — Persistent User Profile (USER.md) & Quick Fact Store
Merged from OpenUltron (`tools/user_profile_manage.py`, `server/assistant_tools.py` memory).

Maintains:
- USER.md: Human-editable Markdown profile entries at APP_ROOT/USER.md
- facts table: SQLite quick-remembered facts (secret-filtered, capped at 200)
"""

from __future__ import annotations

import re
import sqlite3
import threading
import time
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from nexus_config.settings import APP_ROOT


class UserProfileStore:
    """Manages USER.md entries and quick SQLite remembered facts."""

    def __init__(
        self,
        profile_path: Optional[Path] = None,
        db_path: Optional[Path] = None,
    ) -> None:
        self._profile_path = Path(profile_path) if profile_path else (APP_ROOT / "USER.md")
        self._db_path = Path(db_path) if db_path else (APP_ROOT / "db" / "profile_facts.db")
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(str(self._db_path), timeout=10, check_same_thread=False)

    def _init_db(self) -> None:
        with self._lock:
            con = self._connect()
            try:
                with con:
                    con.execute(
                        "CREATE TABLE IF NOT EXISTS memory "
                        "(id INTEGER PRIMARY KEY AUTOINCREMENT, fact TEXT UNIQUE, ts REAL)"
                    )
            finally:
                con.close()

    # ── Quick Facts (remember / forget / recall) ─────────────────────────────

    def remember(self, fact: str) -> Dict[str, object]:
        from nexus_tools.security_guard import looks_secret

        clean = re.sub(r"\s+", " ", str(fact or "")).strip()[:300]
        if not clean:
            return {"ok": False, "error": "Nothing to remember."}
        if looks_secret(clean):
            return {"ok": False, "error": "Refused: passwords, API keys, OTPs, and cards cannot be saved."}
        with self._lock:
            con = self._connect()
            try:
                with con:
                    con.execute(
                        "INSERT OR IGNORE INTO memory (fact, ts) VALUES (?, ?)", (clean, time.time())
                    )
                    con.execute(
                        "DELETE FROM memory WHERE id <= (SELECT MAX(id) - 200 FROM memory)"
                    )
            finally:
                con.close()
        return {"ok": True, "fact": clean}

    def forget(self, query: str) -> int:
        words = str(query or "").strip()
        if not words:
            return 0
        with self._lock:
            con = self._connect()
            try:
                with con:
                    n = con.execute("DELETE FROM memory WHERE fact LIKE ?", (f"%{words}%",)).rowcount
            finally:
                con.close()
        return n

    def recall(self, limit: int = 40) -> List[str]:
        lim = max(1, min(int(limit or 40), 200))
        with self._lock:
            con = self._connect()
            try:
                rows = con.execute("SELECT fact FROM memory ORDER BY id DESC LIMIT ?", (lim,)).fetchall()
            finally:
                con.close()
        return [r[0] for r in rows]

    # ── USER.md Profile Entries ──────────────────────────────────────────────

    def read_profile(self) -> str:
        if not self._profile_path.exists():
            return ""
        return self._profile_path.read_text(encoding="utf-8", errors="ignore")

    def add_profile_entry(self, entry: str) -> Dict[str, object]:
        from nexus_tools.security_guard import looks_secret

        clean = (entry or "").strip()
        if not clean:
            return {"ok": False, "error": "Entry cannot be empty."}
        if looks_secret(clean):
            return {"ok": False, "error": "Refused: secrets cannot be added to USER.md."}
        self._profile_path.parent.mkdir(parents=True, exist_ok=True)
        existing = self.read_profile().rstrip()
        prefix = f"{existing}\n" if existing else "# User Profile\n\n"
        self._profile_path.write_text(f"{prefix}- {clean}\n", encoding="utf-8")
        return {"ok": True, "added": clean}

    def update_profile_entry(self, old: str, new: str) -> Dict[str, object]:
        from nexus_tools.security_guard import looks_secret

        if not self._profile_path.exists():
            return {"ok": False, "error": "USER.md does not exist."}
        if looks_secret(new):
            return {"ok": False, "error": "Refused: secrets cannot be saved to USER.md."}
        text = self.read_profile()
        if old not in text:
            return {"ok": False, "error": f"Entry not found: {old}"}
        self._profile_path.write_text(text.replace(old, new, 1), encoding="utf-8")
        return {"ok": True, "old": old, "new": new}

    def remove_profile_entry(self, entry: str) -> Dict[str, object]:
        if not self._profile_path.exists():
            return {"ok": False, "error": "USER.md does not exist."}
        lines = self.read_profile().splitlines()
        kept = [ln for ln in lines if entry not in ln]
        if len(kept) == len(lines):
            return {"ok": False, "error": f"Entry not found: {entry}"}
        self._profile_path.write_text("\n".join(kept) + "\n", encoding="utf-8")
        return {"ok": True, "removed": entry}


@lru_cache(maxsize=1)
def get_user_profile() -> UserProfileStore:
    return UserProfileStore()
