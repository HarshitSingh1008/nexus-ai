"""
NEXUS AI v4.0 — Reusable Skill Catalog
Inspired by OpenJarvis skills/ & agentskills.io specification.

Ships built-in task skills (deep-research, code-review, system-audit,
morning-digest, data-analysis) and supports saving/loading custom user skills
in APP_ROOT/skills/*.json.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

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


_BUILTIN_SKILLS: List[Skill] = [
    Skill(
        name="deep-research",
        description="Multi-hop web and local document research with source synthesis.",
        instructions=(
            "1. Break the query into 2-4 focused sub-questions.\n"
            "2. Search web_search and local_vector_db/pdf_reader in parallel.\n"
            "3. Fetch key URLs via web_fetch or http_request.\n"
            "4. Cross-check facts and return a structured, cited synthesis."
        ),
        tags=["research", "web", "citations"],
        recommended_tools=["web_search", "web_fetch", "local_vector_db", "pdf_reader"],
    ),
    Skill(
        name="code-review",
        description="Inspect repository changes, tests, and security risks; apply surgical patches.",
        instructions=(
            "1. Check git_operations status/diff and read affected files via file_manager.\n"
            "2. Check for bugs, edge cases, leaked secrets, and missing tests.\n"
            "3. Apply clean unified diffs with apply_patch and verify via run_system_command."
        ),
        tags=["coding", "git", "testing"],
        recommended_tools=["git_operations", "file_manager", "apply_patch", "run_system_command"],
    ),
    Skill(
        name="system-audit",
        description="Check CPU, RAM, disk, running processes, and troubleshoot machine issues.",
        instructions=(
            "1. Query system_monitor and process_manager for resource bottlenecks.\n"
            "2. Inspect logs or network status if needed.\n"
            "3. Summarize findings and actionable fixes clearly."
        ),
        tags=["system", "diagnostics", "monitoring"],
        recommended_tools=["system_monitor", "process_manager", "run_system_command"],
    ),
    Skill(
        name="morning-digest",
        description="Compile a concise briefing from calendar, emails, tasks, and news.",
        instructions=(
            "1. Query calendar_manager, email_client, and scheduler(action='list').\n"
            "2. Optionally fetch top headlines via web_search.\n"
            "3. Present a prioritized, spoken-friendly daily briefing."
        ),
        tags=["briefing", "productivity", "daily"],
        recommended_tools=["calendar_manager", "email_client", "scheduler", "web_search"],
    ),
    Skill(
        name="data-analysis",
        description="Inspect CSV/JSON/SQLite datasets and compute summary statistics.",
        instructions=(
            "1. Use db_query (for SQLite) or data_analyzer / python_interpreter.\n"
            "2. Check schema, row counts, nulls, and key aggregations.\n"
            "3. Report concrete numbers and generate charts/documents if requested."
        ),
        tags=["data", "sql", "analytics"],
        recommended_tools=["db_query", "data_analyzer", "python_interpreter", "document_builder"],
    ),
]


class SkillCatalog:
    """Manages built-in and user-defined skills."""

    def __init__(self, skills_dir: Optional[Path] = None) -> None:
        self._dir = skills_dir or (APP_ROOT / "skills")
        self._skills: Dict[str, Skill] = {s.name: s for s in _BUILTIN_SKILLS}
        self._load_user_skills()

    def _load_user_skills(self) -> None:
        if not self._dir.exists():
            return
        for path in self._dir.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                skill = Skill(
                    name=data["name"],
                    description=data.get("description", ""),
                    instructions=data.get("instructions", ""),
                    tags=data.get("tags", []),
                    recommended_tools=data.get("recommended_tools", []),
                )
                self._skills[skill.name] = skill
            except Exception as e:
                logger.debug("Skipping invalid skill %s: %s", path, e)

    def list_skills(self) -> List[Skill]:
        return sorted(self._skills.values(), key=lambda s: s.name)

    def get(self, name: str) -> Optional[Skill]:
        return self._skills.get(name.strip().lower())

    def search(self, query: str) -> List[Skill]:
        q = (query or "").strip().lower()
        if not q:
            return self.list_skills()
        return [
            s
            for s in self.list_skills()
            if q in s.name.lower()
            or q in s.description.lower()
            or any(q in t.lower() for t in s.tags)
        ]

    def register(
        self,
        name: str,
        description: str,
        instructions: str,
        tags: Optional[List[str]] = None,
        recommended_tools: Optional[List[str]] = None,
    ) -> Skill:
        clean_name = name.strip().lower().replace(" ", "-")
        skill = Skill(
            name=clean_name,
            description=description.strip(),
            instructions=instructions.strip(),
            tags=tags or [],
            recommended_tools=recommended_tools or [],
        )
        self._skills[clean_name] = skill
        self._dir.mkdir(parents=True, exist_ok=True)
        (self._dir / f"{clean_name}.json").write_text(
            json.dumps(skill.to_dict(), indent=2), encoding="utf-8"
        )
        return skill


@lru_cache(maxsize=1)
def get_skill_catalog() -> SkillCatalog:
    return SkillCatalog()
