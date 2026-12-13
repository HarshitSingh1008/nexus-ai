"""
NEXUS AI — SkillCatalog compatibility adapter over unified SkillEngine (`SKILL.md`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import logging
from pathlib import Path
from typing import Dict, List, Optional

from nexus_brain.skill_engine import (
    SkillEngine,
    SkillSpec,
    builtin_skill_specs,
    get_skill_engine,
)
from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.skills")


@dataclass
class Skill:
    name: str
    description: str
    instructions: str
    tags: List[str] = field(default_factory=list)
    recommended_tools: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "description": self.description,
            "instructions": self.instructions,
            "tags": self.tags,
            "recommended_tools": self.recommended_tools,
        }

    @classmethod
    def from_spec(cls, spec: SkillSpec) -> "Skill":
        return cls(
            name=spec.name,
            description=spec.description,
            instructions=spec.instructions,
            tags=list(spec.tags),
            recommended_tools=list(spec.recommended_tools),
        )


_BUILTIN_SKILLS: List[Skill] = [Skill.from_spec(s) for s in builtin_skill_specs()]


class SkillCatalog:
    """Compatibility facade delegating skill storage/search to unified SkillEngine."""

    def __init__(self, skills_dir: Optional[Path] = None) -> None:
        self._dir = Path(skills_dir) if skills_dir else (APP_ROOT / "skills")
        self._engine = (
            get_skill_engine()
            if skills_dir is None
            else SkillEngine(skills_dir=self._dir, include_builtins=True)
        )

    def list_skills(self) -> List[Skill]:
        return [Skill.from_spec(s) for s in self._engine.list_skills()]

    def get(self, name: str) -> Optional[Skill]:
        spec = self._engine.get(name)
        return Skill.from_spec(spec) if spec else None

    def search(self, query: str) -> List[Skill]:
        return [Skill.from_spec(s) for s in self._engine.search(query)]

    def register(
        self,
        name: str,
        description: str,
        instructions: str,
        tags: Optional[List[str]] = None,
        recommended_tools: Optional[List[str]] = None,
    ) -> Skill:
        clean_name = name.strip().lower().replace(" ", "-")
        spec = SkillSpec(
            name=clean_name,
            description=description.strip(),
            instructions=instructions.strip(),
            kind="skill",
            tags=list(tags or []),
            recommended_tools=list(recommended_tools or []),
        )
        saved = self._engine.register(spec, persist=True)
        return Skill.from_spec(saved)


@lru_cache(maxsize=1)
def get_skill_catalog() -> SkillCatalog:
    return SkillCatalog()
