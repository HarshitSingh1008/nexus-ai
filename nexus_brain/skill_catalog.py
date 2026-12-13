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
    # ── OpenUltron / OpenJarvis 20 Built-in Skills ─────────────────────────────
    Skill(
        name="backup-files",
        description="Create a timestamped backup archive of specified files or directory.",
        instructions="1. Confirm target paths exist via file_manager.\n2. Archive with timestamp using python_interpreter (zipfile) or powershell Compress-Archive.",
        tags=["files", "backup", "archive"],
        recommended_tools=["file_manager", "run_system_command", "python_interpreter"],
    ),
    Skill(
        name="calendar-prep",
        description="Prepare briefing materials for upcoming calendar events.",
        instructions="1. Fetch upcoming events with calendar_manager.\n2. Search related emails, local notes, and knowledge graph context.\n3. Deliver crisp bulleted prep notes.",
        tags=["calendar", "meetings", "briefing"],
        recommended_tools=["calendar_manager", "knowledge_memory", "email_client"],
    ),
    Skill(
        name="code-lint",
        description="Read a source file, analyze it for code quality issues, and report findings.",
        instructions="1. Read source with file_manager.\n2. Run project linter/typecheck if configured via run_system_command.\n3. Report top actionable defects cleanly.",
        tags=["coding", "lint", "quality"],
        recommended_tools=["file_manager", "run_system_command"],
    ),
    Skill(
        name="code-test-gen",
        description="Read a source file and generate unit tests for its functions and classes.",
        instructions="1. Read target module via file_manager.\n2. Identify public entrypoints and edge cases.\n3. Write pytest unit tests and run them via run_system_command.",
        tags=["coding", "testing", "pytest"],
        recommended_tools=["file_manager", "run_system_command", "apply_patch"],
    ),
    Skill(
        name="compare-docs",
        description="Compare two documents and summarize their key differences.",
        instructions="1. Read both documents with file_manager/pdf_reader.\n2. Compare structure, numbers, and claims via think.\n3. Output concise bulleted diff.",
        tags=["documents", "diff", "analysis"],
        recommended_tools=["file_manager", "pdf_reader", "think"],
    ),
    Skill(
        name="daily-digest",
        description="Compile a daily digest summarizing memory, schedule, emails, and activity.",
        instructions="1. Call approval_guard(action='morning_brief') or gather calendar/email/reminders/usage.\n2. Summarize top priorities in short bullets.",
        tags=["digest", "daily", "productivity"],
        recommended_tools=["approval_guard", "calendar_manager", "email_client", "scheduler"],
    ),
    Skill(
        name="dependency-audit",
        description="Check project dependencies for vulnerabilities, outdated packages, or conflicts.",
        instructions="1. Read requirements.txt/pyproject.toml/package.json.\n2. Inspect environment versions and audit advisories.\n3. Summarize critical risks concisely.",
        tags=["security", "dependencies", "audit"],
        recommended_tools=["file_manager", "run_system_command", "web_search"],
    ),
    Skill(
        name="email-draft",
        description="Draft a clear, professional email response based on context and intent.",
        instructions="1. Check recent thread context via email_client if needed.\n2. Draft concise subject + body and ask user before sending.",
        tags=["email", "communication", "writing"],
        recommended_tools=["email_client", "think"],
    ),
    Skill(
        name="file-deduplicator",
        description="Find and report duplicate files in a directory by comparing checksums.",
        instructions="1. Walk directory with python_interpreter or powershell.\n2. Group by size first, then SHA-256 hash.\n3. List duplicates with wasted space descending.",
        tags=["files", "cleanup", "storage"],
        recommended_tools=["python_interpreter", "file_manager"],
    ),
    Skill(
        name="file-organizer",
        description="Organize files in a directory by type (images, documents, archives, code).",
        instructions="1. Inspect directory contents via file_manager.\n2. Categorize by extension and move cleanly without overwriting existing files.",
        tags=["files", "organization", "cleanup"],
        recommended_tools=["file_manager", "python_interpreter"],
    ),
    Skill(
        name="knowledge-extract",
        description="Extract structured entities and relationships from text into Knowledge Graph.",
        instructions="1. Read document/notes.\n2. Extract people, projects, tools, and relations.\n3. Store via knowledge_memory(action='add_relation').",
        tags=["memory", "knowledge-graph", "extraction"],
        recommended_tools=["file_manager", "knowledge_memory"],
    ),
    Skill(
        name="meeting-notes",
        description="Generate structured meeting notes and action items from raw transcripts.",
        instructions="1. Read transcript via file_manager/clipboard.\n2. Extract decisions, owners, and deadlines.\n3. Save to vault via chief_of_staff(action='capture').",
        tags=["meetings", "notes", "summary"],
        recommended_tools=["file_manager", "chief_of_staff"],
    ),
    Skill(
        name="pdf-summarize",
        description="Extract text from a PDF document and generate a structured summary.",
        instructions="1. Read PDF pages with pdf_reader.\n2. Synthesize key takeaways and action points concisely.",
        tags=["pdf", "documents", "summary"],
        recommended_tools=["pdf_reader", "think"],
    ),
    Skill(
        name="search-and-index",
        description="Search local documents matching a query and index them into vector/graph memory.",
        instructions="1. Search matching files via file_manager/device_control.\n2. Index snippets into local_vector_db and knowledge_memory.",
        tags=["search", "indexing", "memory"],
        recommended_tools=["file_manager", "local_vector_db", "knowledge_memory"],
    ),
    Skill(
        name="security-scan",
        description="Scan source code or authorized domains for security issues and exposures.",
        instructions="1. Read local code or run security_recon only on user-authorized scope.\n2. Check for secrets, injection sinks, and missing headers.",
        tags=["security", "audit", "recon"],
        recommended_tools=["file_manager", "security_recon", "run_system_command"],
    ),
    Skill(
        name="todo-from-notes",
        description="Extract actionable todo items from unstructured notes and schedule deadlines.",
        instructions="1. Read notes/clipboard.\n2. Extract tasks with due dates and save via chief_of_staff or scheduler.",
        tags=["tasks", "todo", "productivity"],
        recommended_tools=["file_manager", "chief_of_staff", "scheduler"],
    ),
    Skill(
        name="topic-research",
        description="Research a topic via multi-engine web search + local memory and synthesize findings.",
        instructions="1. Search local memory first, then web_search.\n2. Fetch top pages via web_fetch.\n3. Deliver concise sourced bullets.",
        tags=["research", "web", "memory"],
        recommended_tools=["web_search", "web_fetch", "local_vector_db", "knowledge_memory"],
    ),
    Skill(
        name="translate-doc",
        description="Translate a document or snippet accurately while preserving structure.",
        instructions="1. Read source text.\n2. Translate cleanly preserving headings and code/Markdown structure.",
        tags=["translation", "documents", "language"],
        recommended_tools=["file_manager"],
    ),
    Skill(
        name="web-summarize",
        description="Fetch a web page or inspect an open browser tab and summarize key points.",
        instructions="1. Fetch URL via web_fetch (or inspect/axtree via browser_ghost for JS pages).\n2. Return concise bullet points.",
        tags=["web", "summary", "browser"],
        recommended_tools=["web_fetch", "browser_ghost"],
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
