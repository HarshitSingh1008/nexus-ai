"""
NEXUS AI — Reusable App Walkthrough Store backed by unified SkillEngine (`SKILL.md`).
Maintains full backward compatibility with legacy `walkthroughs.json` files.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
import json
from pathlib import Path
from typing import Dict, List, Optional
import uuid

from nexus_brain.skill_engine import SkillEngine, SkillSpec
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

    @classmethod
    def from_spec(cls, spec: SkillSpec) -> "Walkthrough":
        wt_id = str(spec.metadata.get("walkthrough_id") or spec.name)
        steps = list(spec.instruction_steps)
        if not steps and spec.instructions:
            for line in spec.instructions.splitlines():
                cleaned = line.strip()
                if cleaned and cleaned[0].isdigit() and ". " in cleaned:
                    steps.append(cleaned.split(". ", 1)[1].strip())
        return cls(
            id=wt_id,
            app=spec.app.strip().lower(),
            goal=spec.description,
            steps=steps,
            created_at=spec.created_at,
        )


class WalkthroughStore:
    """Adapter storing walkthroughs as `kind='walkthrough'` SKILL.md manifests."""

    def __init__(
        self,
        store_path: Optional[Path] = None,
        skills_dir: Optional[Path] = None,
    ) -> None:
        self._path = Path(store_path) if store_path else (APP_ROOT / "walkthroughs.json")
        self._skills_dir = (
            Path(skills_dir)
            if skills_dir
            else (self._path.parent / "skills" / "walkthroughs")
        )
        self._engine = SkillEngine(skills_dir=self._skills_dir, include_builtins=False)
        if self._path.exists():
            self._engine.migrate_walkthroughs_json(self._path, persist=True)

    def save(self, app: str, goal: str, steps: List[str]) -> Walkthrough:
        wt_id = uuid.uuid4().hex[:8]
        clean_app = app.strip().lower()
        clean_goal = goal.strip()
        clean_steps = [s.strip() for s in steps if s.strip()]
        spec = SkillSpec(
            name=f"walkthrough-{clean_app}-{wt_id}",
            description=clean_goal,
            instructions="\n".join(f"{i + 1}. {s}" for i, s in enumerate(clean_steps)),
            kind="walkthrough",
            app=clean_app,
            tags=["walkthrough", clean_app] if clean_app else ["walkthrough"],
            instruction_steps=clean_steps,
            metadata={"walkthrough_id": wt_id},
        )
        self._engine.register(spec, persist=True)
        self._sync_legacy_json()
        return Walkthrough.from_spec(spec)

    def find(self, app: str = "", query: str = "") -> List[Walkthrough]:
        specs = self._engine.search(query=query, kind="walkthrough", app=app)
        return [Walkthrough.from_spec(s) for s in specs]

    def delete(self, walkthrough_id: str) -> bool:
        target_id = (walkthrough_id or "").strip()
        for spec in self._engine.list_skills(kind="walkthrough"):
            if spec.metadata.get("walkthrough_id") == target_id or spec.name == target_id:
                ok = self._engine.unregister(spec.name, delete_disk=True)
                if ok:
                    self._sync_legacy_json()
                return ok
        return False

    def _sync_legacy_json(self) -> None:
        """Keep legacy walkthroughs.json synchronized for older callers if parent writable."""
        try:
            items = [Walkthrough.from_spec(s).to_dict() for s in self._engine.list_skills(kind="walkthrough")]
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(items, indent=2), encoding="utf-8")
        except OSError:
            pass


@lru_cache(maxsize=1)
def get_walkthrough_store() -> WalkthroughStore:
    return WalkthroughStore()
