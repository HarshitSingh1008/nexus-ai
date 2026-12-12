"""
NEXUS AI v4.0 — Reusable App Walkthrough Recorder & Replay
Inspired by potlakai/nus-desktop (companion/src/guide/walkthroughs.js).

Stores step-by-step UI walkthroughs per application so repeated tasks
can be replayed deterministically without extra LLM calls.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
import json
from pathlib import Path
from typing import Dict, List, Optional
import uuid

from nexus_config.settings import APP_ROOT


@dataclass
class Walkthrough:
    id: str
    app: str
    goal: str
    steps: List[str]
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "app": self.app,
            "goal": self.goal,
            "steps": self.steps,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: Dict) -> "Walkthrough":
        return cls(
            id=d["id"],
            app=d["app"],
            goal=d["goal"],
            steps=list(d.get("steps", [])),
            created_at=d.get("created_at", datetime.now().isoformat()),
        )


class WalkthroughStore:
    def __init__(self, store_path: Optional[Path] = None) -> None:
        self._path = store_path or (APP_ROOT / "walkthroughs.json")
        self._items: Dict[str, Walkthrough] = {}
        self._load()

    def save(self, app: str, goal: str, steps: List[str]) -> Walkthrough:
        wt = Walkthrough(
            id=uuid.uuid4().hex[:8],
            app=app.strip().lower(),
            goal=goal.strip(),
            steps=[s.strip() for s in steps if s.strip()],
        )
        self._items[wt.id] = wt
        self._persist()
        return wt

    def find(self, app: str = "", query: str = "") -> List[Walkthrough]:
        a = app.strip().lower()
        q = query.strip().lower()
        out = []
        for wt in self._items.values():
            if a and a not in wt.app:
                continue
            if q and q not in wt.goal.lower() and not any(q in s.lower() for s in wt.steps):
                continue
            out.append(wt)
        return out

    def delete(self, walkthrough_id: str) -> bool:
        if walkthrough_id in self._items:
            del self._items[walkthrough_id]
            self._persist()
            return True
        return False

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            for item in json.loads(self._path.read_text(encoding="utf-8")):
                wt = Walkthrough.from_dict(item)
                self._items[wt.id] = wt
        except Exception:
            pass

    def _persist(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps([w.to_dict() for w in self._items.values()], indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass


@lru_cache(maxsize=1)
def get_walkthrough_store() -> WalkthroughStore:
    return WalkthroughStore()
