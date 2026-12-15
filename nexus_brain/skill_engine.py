"""
NEXUS AI — Unified SkillEngine (agentskills.io `SKILL.md` standard).

Consolidates Nexus AI's four overlapping automation subsystems into ONE
architecture with backward-compatible adapters and legacy migrations:
  - SkillCatalog      (built-in + custom markdown skills)
  - WalkthroughStore  (app UI step-by-step walkthroughs)
  - WorkflowCompiler  (parameterized deterministic DAG/step workflows)
  - PlaybookEngine    (keyword/intent-matched playbooks & sub-playbooks)
  - SkillDiscovery    (trace-mined recurring multi-tool skills)
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime
from functools import lru_cache
import inspect
import json
import logging
from pathlib import Path
import re
import time
from typing import Any, Awaitable, Callable, Dict, Iterable, List, Optional, Tuple
import uuid

import yaml

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.skill_engine")


def _slugify(raw: str, default: str = "unnamed-skill") -> str:
    """Normalize any name/ID into a safe directory-friendly kebab-case slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", (raw or "").strip().lower())
    cleaned = re.sub(r"-+", "-", cleaned).strip("-_")
    return cleaned or default


@dataclass(slots=True)
class SkillParameterSpec:
    """Runtime input parameter slot declared in SKILL.md frontmatter."""

    name: str
    description: str = ""
    type: str = "string"
    default: Any = ""
    required: bool = False
    choices: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "type": self.type,
            "default": self.default,
            "required": self.required,
            "choices": list(self.choices),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SkillParameterSpec":
        return cls(
            name=str(data.get("name", "param")),
            description=str(data.get("description", "")),
            type=str(data.get("type", "string")),
            default=data.get("default", ""),
            required=bool(data.get("required", False)),
            choices=list(data.get("choices") or []),
        )


@dataclass(slots=True)
class SkillStepSpec:
    """Optional deterministic execution step attached to a SKILL.md skill."""

    id: str = "step_1"
    description: str = ""
    tool: str = ""  # tool_name | "llm" | "sub_playbook" | "sub_skill"
    tool_input: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    output_key: str = ""
    retry_on_failure: bool = False
    max_retries: int = 1
    can_fail_safely: bool = False
    timeout_seconds: int = 30
    requires_human_checkpoint: bool = False
    llm_prompt_template: Optional[str] = None
    sub_playbook: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "id": self.id,
            "description": self.description,
            "tool": self.tool,
            "tool_input": dict(self.tool_input or {}),
        }
        if self.depends_on:
            out["depends_on"] = list(self.depends_on)
        if self.output_key:
            out["output_key"] = self.output_key
        if self.retry_on_failure:
            out["retry_on_failure"] = True
        if self.max_retries != 1:
            out["max_retries"] = self.max_retries
        if self.can_fail_safely:
            out["can_fail_safely"] = True
        if self.timeout_seconds != 30:
            out["timeout_seconds"] = self.timeout_seconds
        if self.requires_human_checkpoint:
            out["requires_human_checkpoint"] = True
        if self.llm_prompt_template is not None:
            out["llm_prompt_template"] = self.llm_prompt_template
        if self.sub_playbook is not None:
            out["sub_playbook"] = self.sub_playbook
        return out

    @classmethod
    def from_dict(cls, data: Dict[str, Any], index: int = 1) -> "SkillStepSpec":
        raw_input = data.get("tool_input")
        if raw_input is None:
            raw_input = data.get("params")
        return cls(
            id=str(data.get("id") or f"step_{index}"),
            description=str(data.get("description", "")),
            tool=str(data.get("tool") or data.get("tool_name") or ""),
            tool_input=dict(raw_input) if isinstance(raw_input, dict) else {},
            depends_on=list(data.get("depends_on") or []),
            output_key=str(data.get("output_key", "")),
            retry_on_failure=bool(data.get("retry_on_failure", False)),
            max_retries=max(int(data.get("max_retries", 1)), 1),
            can_fail_safely=bool(data.get("can_fail_safely", False)),
            timeout_seconds=max(int(data.get("timeout_seconds", 30)), 1),
            requires_human_checkpoint=bool(data.get("requires_human_checkpoint", False)),
            llm_prompt_template=data.get("llm_prompt_template"),
            sub_playbook=data.get("sub_playbook"),
        )


@dataclass
class SkillSpec:
    """Canonical agentskills.io skill definition (YAML frontmatter + Markdown)."""

    name: str
    description: str = ""
    instructions: str = ""
    kind: str = "skill"  # "skill" | "workflow" | "walkthrough" | "playbook" | "discovered"
    version: str = "1.0.0"
    author: str = "NEXUS AI"
    tags: List[str] = field(default_factory=list)
    recommended_tools: List[str] = field(default_factory=list)
    trigger_keywords: List[str] = field(default_factory=list)
    trigger_intents: List[str] = field(default_factory=list)
    app: str = ""
    parameters: List[SkillParameterSpec] = field(default_factory=list)
    steps: List[SkillStepSpec] = field(default_factory=list)
    instruction_steps: List[str] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    required_human_setup: str = ""
    output_schema: Dict[str, str] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    execution_count: int = 0
    last_execution: str = ""
    avg_duration_ms: float = 0.0
    success_rate: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    source_path: Optional[Path] = None

    @property
    def slug(self) -> str:
        return _slugify(self.name)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "instructions": self.instructions,
            "kind": self.kind,
            "version": self.version,
            "author": self.author,
            "tags": list(self.tags),
            "recommended_tools": list(self.recommended_tools),
            "trigger_keywords": list(self.trigger_keywords),
            "trigger_intents": list(self.trigger_intents),
            "app": self.app,
            "parameters": [p.to_dict() for p in self.parameters],
            "steps": [s.to_dict() for s in self.steps],
            "instruction_steps": list(self.instruction_steps),
            "required_tools": list(self.required_tools),
            "required_human_setup": self.required_human_setup,
            "output_schema": dict(self.output_schema),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "execution_count": self.execution_count,
            "last_execution": self.last_execution,
            "avg_duration_ms": self.avg_duration_ms,
            "success_rate": self.success_rate,
            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class SkillExecutionResult:
    """Unified execution outcome for SKILL.md steps, workflows, and playbooks."""

    skill_name: str
    success: bool
    results: Dict[str, Any] = field(default_factory=dict)
    state: Dict[str, Any] = field(default_factory=dict)
    failed_steps: List[Tuple[str, str]] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    duration_ms: float = 0.0
    partial: bool = False


_FRONTMATTER_RE = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n(.*))?\Z", re.DOTALL)
_STEPS_FENCE_RE = re.compile(r"```(?:yaml|json)\s+steps\s*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)


def parse_skill_md(text: str, *, source_path: Optional[Path] = None) -> SkillSpec:
    """Parse an agentskills.io SKILL.md string into a validated SkillSpec."""
    m = _FRONTMATTER_RE.match(text.lstrip("\ufeff"))
    frontmatter: Dict[str, Any] = {}
    body = text
    if m:
        raw_fm = m.group(1)
        body = (m.group(2) or "").strip()
        loaded = yaml.safe_load(raw_fm)
        if isinstance(loaded, dict):
            frontmatter = loaded
        else:
            raise ValueError("SKILL.md YAML frontmatter must be a mapping")
    else:
        raise ValueError("SKILL.md missing required YAML frontmatter ('--- ... ---')")

    name = str(frontmatter.get("name") or (source_path.parent.name if source_path else "")).strip()
    if not name:
        raise ValueError("SKILL.md frontmatter missing required 'name'")

    raw_steps = frontmatter.get("steps") or []
    if not raw_steps:
        fence_match = _STEPS_FENCE_RE.search(body)
        if fence_match:
            parsed_fence = yaml.safe_load(fence_match.group(1))
            if isinstance(parsed_fence, list):
                raw_steps = parsed_fence

    steps = [
        SkillStepSpec.from_dict(s, idx + 1)
        for idx, s in enumerate(raw_steps)
        if isinstance(s, dict)
    ]
    params = [
        SkillParameterSpec.from_dict(p)
        for p in (frontmatter.get("parameters") or [])
        if isinstance(p, dict)
    ]

    instruction_steps = [
        str(item) for item in (frontmatter.get("instruction_steps") or []) if str(item).strip()
    ]

    return SkillSpec(
        name=name,
        description=str(frontmatter.get("description", "")).strip(),
        instructions=body.strip(),
        kind=str(frontmatter.get("kind", "skill")).strip() or "skill",
        version=str(frontmatter.get("version", "1.0.0")),
        author=str(frontmatter.get("author", "NEXUS AI")),
        tags=[str(t) for t in (frontmatter.get("tags") or [])],
        recommended_tools=[str(t) for t in (frontmatter.get("recommended_tools") or [])],
        trigger_keywords=[str(k) for k in (frontmatter.get("trigger_keywords") or [])],
        trigger_intents=[str(i) for i in (frontmatter.get("trigger_intents") or [])],
        app=str(frontmatter.get("app", "")),
        parameters=params,
        steps=steps,
        instruction_steps=instruction_steps,
        required_tools=[str(t) for t in (frontmatter.get("required_tools") or [])],
        required_human_setup=str(frontmatter.get("required_human_setup", "")),
        output_schema=dict(frontmatter.get("output_schema") or {}),
        created_at=str(frontmatter.get("created_at") or datetime.now().isoformat()),
        updated_at=str(frontmatter.get("updated_at") or datetime.now().isoformat()),
        execution_count=int(frontmatter.get("execution_count", 0)),
        last_execution=str(frontmatter.get("last_execution", "")),
        avg_duration_ms=float(frontmatter.get("avg_duration_ms", 0.0)),
        success_rate=float(frontmatter.get("success_rate", 1.0)),
        metadata=dict(frontmatter.get("metadata") or {}),
        source_path=source_path,
    )


def render_skill_md(skill: SkillSpec) -> str:
    """Serialize a SkillSpec to canonical agentskills.io SKILL.md format."""
    fm: Dict[str, Any] = {
        "name": skill.name,
        "description": skill.description or f"Skill {skill.name}",
        "kind": skill.kind,
        "version": skill.version,
        "author": skill.author,
    }
    if skill.tags:
        fm["tags"] = list(skill.tags)
    if skill.recommended_tools:
        fm["recommended_tools"] = list(skill.recommended_tools)
    if skill.trigger_keywords:
        fm["trigger_keywords"] = list(skill.trigger_keywords)
    if skill.trigger_intents:
        fm["trigger_intents"] = list(skill.trigger_intents)
    if skill.app:
        fm["app"] = skill.app
    if skill.required_tools:
        fm["required_tools"] = list(skill.required_tools)
    if skill.required_human_setup:
        fm["required_human_setup"] = skill.required_human_setup
    if skill.output_schema:
        fm["output_schema"] = dict(skill.output_schema)
    if skill.parameters:
        fm["parameters"] = [p.to_dict() for p in skill.parameters]
    if skill.steps:
        fm["steps"] = [s.to_dict() for s in skill.steps]
    if skill.instruction_steps:
        fm["instruction_steps"] = list(skill.instruction_steps)
    if skill.execution_count or skill.last_execution:
        fm["execution_count"] = skill.execution_count
        fm["last_execution"] = skill.last_execution
        fm["avg_duration_ms"] = round(skill.avg_duration_ms, 2)
        fm["success_rate"] = round(skill.success_rate, 4)
    if skill.metadata:
        fm["metadata"] = dict(skill.metadata)

    yaml_str = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
    body = skill.instructions.strip()
    if not body:
        lines = [f"# {skill.name}", ""]
        if skill.description:
            lines.extend([skill.description, ""])
        if skill.instruction_steps:
            lines.append("## Steps")
            lines.extend(f"{idx + 1}. {step}" for idx, step in enumerate(skill.instruction_steps))
        elif skill.steps:
            lines.append("## Deterministic Steps")
            for idx, st in enumerate(skill.steps):
                desc = st.description or st.tool
                lines.append(f"{idx + 1}. `{st.id}` (`{st.tool}`): {desc}")
        body = "\n".join(lines)

    return f"---\n{yaml_str}\n---\n\n{body}\n"


def builtin_skill_specs() -> List[SkillSpec]:
    """Build the 25 default NEXUS skills (agentskills.io native definitions)."""
    defs = [
        ("deep-research", "Multi-hop web and local document research with source synthesis.",
         "1. Break the query into 2-4 focused sub-questions.\n2. Search web_search and local_vector_db/pdf_reader in parallel.\n3. Fetch key URLs via web_fetch or http_request.\n4. Cross-check facts and return a structured, cited synthesis.",
         ["research", "web", "citations"], ["web_search", "web_fetch", "local_vector_db", "pdf_reader"]),
        ("code-review", "Inspect repository changes, tests, and security risks; apply surgical patches.",
         "1. Check git_operations status/diff and read affected files via file_manager.\n2. Check for bugs, edge cases, leaked secrets, and missing tests.\n3. Apply clean unified diffs with apply_patch and verify via run_system_command.",
         ["coding", "git", "testing"], ["git_operations", "file_manager", "apply_patch", "run_system_command"]),
        ("system-audit", "Check CPU, RAM, disk, running processes, and troubleshoot machine issues.",
         "1. Query system_monitor and process_manager for resource bottlenecks.\n2. Inspect logs or network status if needed.\n3. Summarize findings and actionable fixes clearly.",
         ["system", "diagnostics", "monitoring"], ["system_monitor", "process_manager", "run_system_command"]),
        ("morning-digest", "Compile a concise briefing from calendar, emails, tasks, and news.",
         "1. Query calendar_manager, email_client, and scheduler(action='list').\n2. Optionally fetch top headlines via web_search.\n3. Present a prioritized, spoken-friendly daily briefing.",
         ["briefing", "productivity", "daily"], ["calendar_manager", "email_client", "scheduler", "web_search"]),
        ("data-analysis", "Inspect CSV/JSON/SQLite datasets and compute summary statistics.",
         "1. Use db_query (for SQLite) or data_analyzer / python_interpreter.\n2. Check schema, row counts, nulls, and key aggregations.\n3. Report concrete numbers and generate charts/documents if requested.",
         ["data", "sql", "analytics"], ["db_query", "data_analyzer", "python_interpreter", "document_builder"]),
        ("backup-files", "Create a timestamped backup archive of specified files or directory.",
         "1. Confirm target paths exist via file_manager.\n2. Archive with timestamp using python_interpreter (zipfile) or powershell Compress-Archive.",
         ["files", "backup", "archive"], ["file_manager", "run_system_command", "python_interpreter"]),
        ("calendar-prep", "Prepare briefing materials for upcoming calendar events.",
         "1. Fetch upcoming events with calendar_manager.\n2. Search related emails, local notes, and knowledge graph context.\n3. Deliver crisp bulleted prep notes.",
         ["calendar", "meetings", "briefing"], ["calendar_manager", "knowledge_memory", "email_client"]),
        ("code-lint", "Read a source file, analyze it for code quality issues, and report findings.",
         "1. Read source with file_manager.\n2. Run project linter/typecheck if configured via run_system_command.\n3. Report top actionable defects cleanly.",
         ["coding", "lint", "quality"], ["file_manager", "run_system_command"]),
        ("code-test-gen", "Read a source file and generate unit tests for its functions and classes.",
         "1. Read target module via file_manager.\n2. Identify public entrypoints and edge cases.\n3. Write pytest unit tests and run them via run_system_command.",
         ["coding", "testing", "pytest"], ["file_manager", "run_system_command", "apply_patch"]),
        ("compare-docs", "Compare two documents and summarize their key differences.",
         "1. Read both documents with file_manager/pdf_reader.\n2. Compare structure, numbers, and claims via think.\n3. Output concise bulleted diff.",
         ["documents", "diff", "analysis"], ["file_manager", "pdf_reader", "think"]),
        ("daily-digest", "Compile a daily digest summarizing memory, schedule, emails, and activity.",
         "1. Call approval_guard(action='morning_brief') or gather calendar/email/reminders/usage.\n2. Summarize top priorities in short bullets.",
         ["digest", "daily", "productivity"], ["approval_guard", "calendar_manager", "email_client", "scheduler"]),
        ("dependency-audit", "Check project dependencies for vulnerabilities, outdated packages, or conflicts.",
         "1. Read requirements.txt/pyproject.toml/package.json.\n2. Inspect environment versions and audit advisories.\n3. Summarize critical risks concisely.",
         ["security", "dependencies", "audit"], ["file_manager", "run_system_command", "web_search"]),
        ("email-draft", "Draft a clear, professional email response based on context and intent.",
         "1. Check recent thread context via email_client if needed.\n2. Draft concise subject + body and ask user before sending.",
         ["email", "communication", "writing"], ["email_client", "think"]),
        ("file-deduplicator", "Find and report duplicate files in a directory by comparing checksums.",
         "1. Walk directory with python_interpreter or powershell.\n2. Group by size first, then SHA-256 hash.\n3. List duplicates with wasted space descending.",
         ["files", "cleanup", "storage"], ["python_interpreter", "file_manager"]),
        ("file-organizer", "Organize files in a directory by type (images, documents, archives, code).",
         "1. Inspect directory contents via file_manager.\n2. Categorize by extension and move cleanly without overwriting existing files.",
         ["files", "organization", "cleanup"], ["file_manager", "python_interpreter"]),
        ("knowledge-extract", "Extract structured entities and relationships from text into Knowledge Graph.",
         "1. Read document/notes.\n2. Extract people, projects, tools, and relations.\n3. Store via knowledge_memory(action='add_relation').",
         ["memory", "knowledge-graph", "extraction"], ["file_manager", "knowledge_memory"]),
        ("meeting-notes", "Generate structured meeting notes and action items from raw transcripts.",
         "1. Read transcript via file_manager/clipboard.\n2. Extract decisions, owners, and deadlines.\n3. Save to vault via chief_of_staff(action='capture').",
         ["meetings", "notes", "summary"], ["file_manager", "chief_of_staff"]),
        ("pdf-summarize", "Extract text from a PDF document and generate a structured summary.",
         "1. Read PDF pages with pdf_reader.\n2. Synthesize key takeaways and action points concisely.",
         ["pdf", "documents", "summary"], ["pdf_reader", "think"]),
        ("search-and-index", "Search local documents matching a query and index them into vector/graph memory.",
         "1. Search matching files via file_manager/device_control.\n2. Index snippets into local_vector_db and knowledge_memory.",
         ["search", "indexing", "memory"], ["file_manager", "local_vector_db", "knowledge_memory"]),
        ("security-scan", "Scan source code or authorized domains for security issues and exposures.",
         "1. Read local code or run security_recon only on user-authorized scope.\n2. Check for secrets, injection sinks, and missing headers.",
         ["security", "audit", "recon"], ["file_manager", "security_recon", "run_system_command"]),
        ("todo-from-notes", "Extract actionable todo items from unstructured notes and schedule deadlines.",
         "1. Read notes/clipboard.\n2. Extract tasks with due dates and save via chief_of_staff or scheduler.",
         ["tasks", "todo", "productivity"], ["file_manager", "chief_of_staff", "scheduler"]),
        ("topic-research", "Research a topic via multi-engine web search + local memory and synthesize findings.",
         "1. Search local memory first, then web_search.\n2. Fetch top pages via web_fetch.\n3. Deliver concise sourced bullets.",
         ["research", "web", "memory"], ["web_search", "web_fetch", "local_vector_db", "knowledge_memory"]),
        ("translate-doc", "Translate a document or snippet accurately while preserving structure.",
         "1. Read source text.\n2. Translate cleanly preserving headings and code/Markdown structure.",
         ["translation", "documents", "language"], ["file_manager"]),
        ("web-summarize", "Fetch a web page or inspect an open browser tab and summarize key points.",
         "1. Fetch URL via web_fetch (or inspect/axtree via browser_ghost for JS pages).\n2. Return concise bullet points.",
         ["web", "summary", "browser"], ["web_fetch", "browser_ghost"]),
    ]
    return [
        SkillSpec(
            name=name,
            description=desc,
            instructions=instr,
            kind="skill",
            tags=tags,
            recommended_tools=tools,
        )
        for name, desc, instr, tags, tools in defs
    ]


class SkillEngine:
    """
    Unified skill store, matcher, migrator, and deterministic executor backed by
    agentskills.io `SKILL.md` files.
    """

    def __init__(
        self,
        skills_dir: Optional[Path] = None,
        *,
        include_builtins: bool = True,
        auto_load: bool = True,
    ) -> None:
        self._dir = Path(skills_dir) if skills_dir else (APP_ROOT / "skills")
        self._skills: Dict[str, SkillSpec] = {}
        self._include_builtins = include_builtins
        if include_builtins:
            for builtin in builtin_skill_specs():
                self._skills[builtin.name] = builtin
        if auto_load:
            self.reload()

    @property
    def skills_dir(self) -> Path:
        return self._dir

    # ─── Loading & Registration ──────────────────────────────────────────

    def reload(self) -> int:
        """Reload skills from `skills_dir` (`<slug>/SKILL.md` and `*.md`)."""
        preserved = (
            {s.name: s for s in builtin_skill_specs()}
            if self._include_builtins
            else {}
        )
        self._skills = preserved

        if not self._dir.exists():
            return 0

        loaded = 0
        candidates: List[Path] = []
        candidates.extend(sorted(self._dir.glob("*/SKILL.md")))
        candidates.extend(
            p for p in sorted(self._dir.glob("*.md")) if p.name.upper() != "README.MD"
        )
        for md_path in candidates:
            try:
                spec = parse_skill_md(md_path.read_text(encoding="utf-8"), source_path=md_path)
                self._skills[spec.name] = spec
                loaded += 1
            except Exception as exc:
                logger.warning("Skipping invalid SKILL.md %s: %s", md_path, exc)

        # Also migrate any loose legacy JSON skill definitions found directly in skills_dir
        for json_path in sorted(self._dir.glob("*.json")):
            try:
                spec = self.migrate_skill_json(json_path)
                if spec and spec.name not in self._skills:
                    self._skills[spec.name] = spec
                    loaded += 1
            except Exception as exc:
                logger.debug("Skipping legacy JSON skill %s: %s", json_path, exc)

        return loaded

    def register(
        self,
        skill: SkillSpec,
        *,
        persist: bool = True,
    ) -> SkillSpec:
        """Register or update a skill and write canonical `<skills_dir>/<slug>/SKILL.md`."""
        skill.updated_at = datetime.now().isoformat()
        if persist:
            slug = skill.slug
            target_dir = self._dir / slug
            target_dir.mkdir(parents=True, exist_ok=True)
            md_path = target_dir / "SKILL.md"
            md_path.write_text(render_skill_md(skill), encoding="utf-8")
            skill.source_path = md_path
        self._skills[skill.name] = skill
        return skill

    def unregister(self, name_or_slug: str, *, delete_disk: bool = True) -> bool:
        """Remove a skill from memory (and its SKILL.md directory if requested)."""
        target = self.get(name_or_slug)
        if not target:
            return False
        self._skills.pop(target.name, None)
        if delete_disk and target.source_path and target.source_path.exists():
            try:
                parent = target.source_path.parent
                target.source_path.unlink()
                if parent != self._dir and parent.exists() and not any(parent.iterdir()):
                    parent.rmdir()
            except OSError as exc:
                logger.warning("Failed to delete skill file %s: %s", target.source_path, exc)
        return True

    # ─── Query & Matching ────────────────────────────────────────────────

    def list_skills(self, *, kind: Optional[str] = None) -> List[SkillSpec]:
        items = list(self._skills.values())
        if kind:
            items = [s for s in items if s.kind == kind]
        return sorted(items, key=lambda s: s.name)

    def get(self, name: str) -> Optional[SkillSpec]:
        key = (name or "").strip()
        if not key:
            return None
        if key in self._skills:
            return self._skills[key]
        low = key.lower()
        slug = _slugify(key, default="")
        for skill in self._skills.values():
            if skill.name.lower() == low or (slug and skill.slug == slug):
                return skill
            if skill.metadata.get("walkthrough_id") == key:
                return skill
        return None

    def search(
        self,
        query: str = "",
        *,
        kind: Optional[str] = None,
        app: str = "",
    ) -> List[SkillSpec]:
        q = (query or "").strip().lower()
        a = (app or "").strip().lower()
        out: List[SkillSpec] = []
        for s in self.list_skills(kind=kind):
            if a and a not in s.app.lower():
                continue
            if not q:
                out.append(s)
                continue
            if (
                q in s.name.lower()
                or q in s.description.lower()
                or q in s.instructions.lower()
                or any(q in t.lower() for t in s.tags)
                or any(q in st.lower() for st in s.instruction_steps)
            ):
                out.append(s)
        return out

    def match(
        self,
        goal: str,
        *,
        intent: Optional[str] = None,
        kind: Optional[str] = None,
    ) -> Optional[SkillSpec]:
        """Match a natural-language goal using trigger keywords (+1) and intents (+2)."""
        candidates = self.list_skills(kind=kind)
        if not candidates:
            return None

        goal_lower = (goal or "").lower()
        best: Optional[SkillSpec] = None
        best_score = 0

        for skill in candidates:
            score = 0
            for kw in skill.trigger_keywords:
                if kw and kw.lower() in goal_lower:
                    score += 1
            if intent and intent in skill.trigger_intents:
                score += 2
            if score > best_score:
                best_score = score
                best = skill

        return best if best_score >= 1 else None

    # ─── Template Resolution & Execution ─────────────────────────────────

    @staticmethod
    def resolve_templates(
        value: Any,
        params: Optional[Dict[str, Any]] = None,
        state: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Recursively substitute `{{param}}` and `${state_key}` placeholders across
        strings, dicts, and lists.
        """
        merged: Dict[str, Any] = {}
        if state:
            merged.update(state)
        if params:
            merged.update(params)

        if isinstance(value, str):
            resolved = value
            if "{{" in resolved:
                resolved = re.sub(
                    r"\{\{\s*([^}]+?)\s*\}\}",
                    lambda m: str(merged.get(m.group(1), m.group(0))),
                    resolved,
                )
            if "${" in resolved:
                if resolved.startswith("${") and resolved.endswith("}") and resolved.count("${") == 1:
                    key = resolved[2:-1].strip()
                    return merged.get(key, "")
                resolved = re.sub(
                    r"\$\{\s*([^}]+?)\s*\}",
                    lambda m: str(merged.get(m.group(1), "")),
                    resolved,
                )
            return resolved
        if isinstance(value, dict):
            return {k: SkillEngine.resolve_templates(v, params, state) for k, v in value.items()}
        if isinstance(value, list):
            return [SkillEngine.resolve_templates(v, params, state) for v in value]
        return value

    async def execute(
        self,
        skill: SkillSpec,
        *,
        params: Optional[Dict[str, Any]] = None,
        state: Optional[Dict[str, Any]] = None,
        tool_executor: Optional[Callable[[str, Dict[str, Any], bool], Awaitable[str]]] = None,
        llm_executor: Optional[Callable[[SkillStepSpec, Dict[str, Any]], Awaitable[str]]] = None,
        progress_callback: Optional[Callable[[str, str], Awaitable[None]]] = None,
        persist_stats: bool = True,
    ) -> SkillExecutionResult:
        """
        Execute deterministic steps on a SkillSpec, respecting `depends_on`,
        retries, human checkpoints, and nested sub-skills/sub-playbooks.
        """
        start = time.perf_counter()
        exec_params = dict(params or {})
        pb_state: Dict[str, Any] = dict(state or {})
        pb_state.update(exec_params)
        results: Dict[str, Any] = {}
        failed_steps: List[Tuple[str, str]] = []
        errors: List[str] = []

        if tool_executor is None:
            tool_executor = _default_tool_executor

        completed: set[str] = set()
        steps = list(skill.steps)

        while len(completed) < len(steps):
            progress = False

            for step in steps:
                if step.id in completed:
                    continue
                if any(dep not in completed for dep in step.depends_on):
                    continue

                progress = True
                if progress_callback:
                    await progress_callback(step.id, "running")

                if step.requires_human_checkpoint:
                    if progress_callback:
                        await progress_callback(step.id, "awaiting_approval")
                    self._check_human_checkpoint(skill.name, step)

                attempts = max(step.max_retries, 2 if step.retry_on_failure else 1)
                step_success = False
                step_output: Any = ""
                last_err = ""

                for _attempt in range(1, attempts + 1):
                    try:
                        if step.tool == "llm":
                            if llm_executor is None:
                                step_output = await _default_llm_executor(step, pb_state)
                            else:
                                step_output = await llm_executor(step, pb_state)
                        elif step.tool in ("sub_playbook", "sub_skill"):
                            sub_name = step.sub_playbook or ""
                            sub = self.get(sub_name)
                            if sub:
                                sub_res = await self.execute(
                                    sub,
                                    params=exec_params,
                                    state=pb_state,
                                    tool_executor=tool_executor,
                                    llm_executor=llm_executor,
                                    progress_callback=progress_callback,
                                    persist_stats=persist_stats,
                                )
                                pb_state.update(sub_res.state)
                                step_output = json.dumps(asdict(sub_res), default=str)
                                if not sub_res.success:
                                    raise RuntimeError(f"Sub-skill '{sub_name}' failed")
                            else:
                                raise ValueError(f"Sub-skill '{sub_name}' not found")
                        else:
                            resolved_input = self.resolve_templates(step.tool_input, exec_params, pb_state)
                            step_output = await tool_executor(step.tool, resolved_input, False)

                        step_success = True
                        break
                    except Exception as exc:
                        last_err = str(exc)

                if step_success:
                    results[step.id] = step_output
                    if step.output_key:
                        pb_state[step.output_key] = step_output
                    if progress_callback:
                        await progress_callback(step.id, "completed")
                else:
                    failed_steps.append((step.id, last_err))
                    errors.append(f"{step.id}: {last_err}")
                    if progress_callback:
                        await progress_callback(step.id, "failed")
                    if not step.can_fail_safely and not any(s.depends_on for s in steps):
                        completed.add(step.id)
                        duration_ms = (time.perf_counter() - start) * 1000
                        self._record_stats(skill, duration_ms, False, persist=persist_stats)
                        return SkillExecutionResult(
                            skill_name=skill.name,
                            success=False,
                            results=results,
                            state=pb_state,
                            failed_steps=failed_steps,
                            errors=errors,
                            duration_ms=duration_ms,
                            partial=bool(results),
                        )

                completed.add(step.id)

            if not progress:
                msg = "Dependency cycle detected or stuck — cannot proceed"
                errors.append(msg)
                failed_steps.append(("dependency_cycle", msg))
                break

        duration_ms = (time.perf_counter() - start) * 1000
        success = len(failed_steps) == 0
        self._record_stats(skill, duration_ms, success, persist=persist_stats)
        return SkillExecutionResult(
            skill_name=skill.name,
            success=success,
            results=results,
            state=pb_state,
            failed_steps=failed_steps,
            errors=errors,
            duration_ms=duration_ms,
            partial=(len(failed_steps) > 0 and len(results) > 0),
        )

    @staticmethod
    def _check_human_checkpoint(skill_name: str, step: SkillStepSpec) -> None:
        try:
            from nexus_brain.approval_store import get_approval_store

            store = get_approval_store()
            perm_key = f"skill.{_slugify(skill_name)}.{_slugify(step.id)}"
            perm = store.get_permission(perm_key)
            if perm and perm.decision == "always_deny":
                raise PermissionError(f"Blocked by denied permission rule '{perm_key}'")
        except PermissionError:
            raise
        except Exception as exc:
            logger.debug("Checkpoint pre-check skipped (%s): %s", step.id, exc)

    def _record_stats(
        self,
        skill: SkillSpec,
        duration_ms: float,
        success: bool,
        *,
        persist: bool = True,
    ) -> None:
        n = skill.execution_count + 1
        skill.execution_count = n
        skill.last_execution = time.strftime("%Y-%m-%dT%H:%M:%S")
        skill.avg_duration_ms = (skill.avg_duration_ms * (n - 1) + duration_ms) / n
        skill.success_rate = (skill.success_rate * (n - 1) + (1.0 if success else 0.0)) / n
        if persist and skill.source_path is not None:
            self.register(skill, persist=True)

    # ─── Trace-Based Skill Discovery ─────────────────────────────────────

    def mine_traces(
        self,
        traces: Iterable[Any],
        *,
        min_frequency: int = 3,
        min_sequence_length: int = 2,
        max_sequence_length: int = 4,
        min_outcome: float = 0.5,
        auto_register: bool = False,
    ) -> List[Tuple[SkillSpec, int, float]]:
        """Mine recurring successful multi-tool sequences into SKILL.md specs."""
        seq_outcomes: Dict[Tuple[str, ...], List[float]] = defaultdict(list)
        seq_inputs: Dict[Tuple[str, ...], List[str]] = defaultdict(list)

        for trace in traces:
            tools = _extract_trace_tools(trace)
            outcome = _extract_trace_outcome(trace)
            query = _extract_trace_query(trace)
            if len(tools) < min_sequence_length:
                continue

            upper = min(max_sequence_length + 1, len(tools) + 1)
            for length in range(min_sequence_length, upper):
                for start in range(len(tools) - length + 1):
                    seq = tuple(tools[start : start + length])
                    seq_outcomes[seq].append(outcome)
                    if query and len(seq_inputs[seq]) < 3 and query not in seq_inputs[seq]:
                        seq_inputs[seq].append(query)

        results: List[Tuple[SkillSpec, int, float]] = []
        for seq, outcomes in seq_outcomes.items():
            freq = len(outcomes)
            avg = sum(outcomes) / len(outcomes) if outcomes else 0.0
            if freq >= min_frequency and avg >= min_outcome:
                name = "auto-" + "-".join(s.replace("_", "-") for s in seq)
                desc = f"Auto-discovered workflow: {' -> '.join(seq)} (seen {freq}x)"
                instr = "\n".join(f"{i + 1}. Call `{t}`" for i, t in enumerate(seq))
                steps = [
                    SkillStepSpec(id=f"step_{i + 1}", description=f"Run {t}", tool=t)
                    for i, t in enumerate(seq)
                ]
                spec = SkillSpec(
                    name=name,
                    description=desc,
                    instructions=instr,
                    kind="discovered",
                    tags=["auto-discovered"],
                    recommended_tools=list(seq),
                    steps=steps,
                    metadata={"frequency": freq, "avg_outcome": round(avg, 3), "examples": seq_inputs.get(seq, [])},
                )
                results.append((spec, freq, round(avg, 3)))

        results.sort(key=lambda item: item[1] * item[2], reverse=True)
        if auto_register:
            for spec, _freq, _avg in results:
                self.register(spec, persist=True)
        return results

    # ─── Legacy Format Converters & Migrations ───────────────────────────

    def migrate_skill_json(self, json_path: Path, *, persist: bool = True) -> Optional[SkillSpec]:
        """Convert a legacy `~/.nexus_ai/skills/*.json` file into SKILL.md."""
        data = json.loads(Path(json_path).read_text(encoding="utf-8"))
        spec = SkillSpec(
            name=str(data["name"]),
            description=str(data.get("description", "")),
            instructions=str(data.get("instructions", "")),
            kind="skill",
            tags=list(data.get("tags") or []),
            recommended_tools=list(data.get("recommended_tools") or []),
        )
        if persist:
            self.register(spec, persist=True)
        return spec

    def migrate_walkthroughs_json(self, json_path: Path, *, persist: bool = True) -> List[SkillSpec]:
        """Convert legacy `walkthroughs.json` entries into `kind='walkthrough'` SKILL.md skills."""
        p = Path(json_path)
        if not p.exists():
            return []
        raw_items = json.loads(p.read_text(encoding="utf-8"))
        migrated: List[SkillSpec] = []
        for item in raw_items:
            wt_id = str(item.get("id") or uuid.uuid4().hex[:8])
            app = str(item.get("app", "")).strip().lower()
            goal = str(item.get("goal", "")).strip()
            steps_list = [str(s).strip() for s in (item.get("steps") or []) if str(s).strip()]
            name = f"walkthrough-{_slugify(app, 'app')}-{_slugify(wt_id, uuid.uuid4().hex[:6])}"
            spec = SkillSpec(
                name=name,
                description=goal or f"Walkthrough for {app}",
                instructions="\n".join(f"{i + 1}. {s}" for i, s in enumerate(steps_list)),
                kind="walkthrough",
                app=app,
                tags=["walkthrough", app] if app else ["walkthrough"],
                instruction_steps=steps_list,
                created_at=str(item.get("created_at") or datetime.now().isoformat()),
                metadata={"walkthrough_id": wt_id},
            )
            if persist:
                self.register(spec, persist=True)
            migrated.append(spec)
        return migrated

    def migrate_nexflow_json(self, json_path: Path, *, persist: bool = True) -> SkillSpec:
        """Convert a `.nexflow.json` workflow file into `kind='workflow'` SKILL.md."""
        p = Path(json_path)
        data = json.loads(p.read_text(encoding="utf-8"))
        name = str(data.get("name") or p.stem.replace(".nexflow", "")).strip()
        params = [SkillParameterSpec.from_dict(param) for param in (data.get("parameters") or [])]
        steps = [SkillStepSpec.from_dict(st, idx + 1) for idx, st in enumerate(data.get("steps") or [])]
        spec = SkillSpec(
            name=name,
            description=str(data.get("description", "")),
            kind="workflow",
            version=str(data.get("version", "1.0.0")),
            author=str(data.get("author", "NEXUS AI")),
            tags=list(data.get("tags") or ["workflow"]),
            parameters=params,
            steps=steps,
            created_at=str(data.get("created_at") or datetime.now().isoformat()),
            updated_at=str(data.get("updated_at") or datetime.now().isoformat()),
            execution_count=int(data.get("execution_count", 0)),
            last_execution=str(data.get("last_execution", "")),
            avg_duration_ms=float(data.get("avg_duration_ms", 0.0)),
            success_rate=float(data.get("success_rate", 1.0)),
            metadata={"workflow_id": data.get("workflow_id", str(uuid.uuid4()))},
        )
        if persist:
            self.register(spec, persist=True)
        return spec

    def migrate_playbook_json(self, json_path: Path, *, persist: bool = True) -> SkillSpec:
        """Convert a legacy `~/.nexus_ai/playbooks/*.json` file into `kind='playbook'` SKILL.md."""
        p = Path(json_path)
        data = json.loads(p.read_text(encoding="utf-8"))
        steps = [SkillStepSpec.from_dict(st, idx + 1) for idx, st in enumerate(data.get("steps") or [])]
        spec = SkillSpec(
            name=str(data["name"]),
            description=str(data.get("description", "")),
            kind="playbook",
            version=str(data.get("version", "1.0.0")),
            tags=["playbook"],
            trigger_keywords=list(data.get("trigger_keywords") or []),
            trigger_intents=list(data.get("trigger_intents") or []),
            steps=steps,
            required_tools=list(data.get("required_tools") or []),
            required_human_setup=str(data.get("required_human_setup", "")),
            output_schema=dict(data.get("output_schema") or {}),
        )
        if persist:
            self.register(spec, persist=True)
        return spec

    def migrate_all_legacy(self, app_root: Path = APP_ROOT) -> Dict[str, int]:
        """Migrate any legacy JSON skills, walkthroughs, workflows, and playbooks to SKILL.md."""
        counts = {"skills": 0, "walkthroughs": 0, "workflows": 0, "playbooks": 0}

        skills_dir = app_root / "skills"
        if skills_dir.exists():
            for jf in skills_dir.glob("*.json"):
                try:
                    self.migrate_skill_json(jf, persist=True)
                    counts["skills"] += 1
                except Exception as exc:
                    logger.debug("Skill JSON migration failed (%s): %s", jf, exc)

        wt_file = app_root / "walkthroughs.json"
        if wt_file.exists():
            try:
                migrated = self.migrate_walkthroughs_json(wt_file, persist=True)
                counts["walkthroughs"] += len(migrated)
            except Exception as exc:
                logger.debug("Walkthroughs JSON migration failed: %s", exc)

        wf_dir = app_root / "workflows"
        if wf_dir.exists():
            for jf in wf_dir.glob("*.nexflow.json"):
                try:
                    self.migrate_nexflow_json(jf, persist=True)
                    counts["workflows"] += 1
                except Exception as exc:
                    logger.debug("Workflow JSON migration failed (%s): %s", jf, exc)

        pb_dir = app_root / "playbooks"
        if pb_dir.exists():
            for jf in pb_dir.glob("*.json"):
                try:
                    self.migrate_playbook_json(jf, persist=True)
                    counts["playbooks"] += 1
                except Exception as exc:
                    logger.debug("Playbook JSON migration failed (%s): %s", jf, exc)

        return counts


# ─── Default Executors & Trace Helpers ───────────────────────────────────────

async def _default_tool_executor(tool_name: str, tool_input: Dict[str, Any], is_ui: bool = False) -> str:
    from nexus_tools.registry import get_tool_registry

    registry = get_tool_registry()
    res = registry.execute(tool_name, tool_input, is_ui)
    if inspect.isawaitable(res):
        res = await res
    return str(res)


async def _default_llm_executor(step: SkillStepSpec, pb_state: Dict[str, Any]) -> str:
    if not step.llm_prompt_template:
        raise ValueError(f"LLM step '{step.id}' has no prompt template")
    from nexus_brain.llm_router import get_llm_router

    prompt = step.llm_prompt_template.format(
        state=json.dumps(pb_state, indent=2),
        **pb_state,
    )
    response = await get_llm_router().generate(
        messages=[
            {"role": "system", "content": "You are NEXUS AI executing a skill step."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=1024,
    )
    if not getattr(response, "success", False):
        raise RuntimeError(f"LLM step failed: {getattr(response, 'error', 'unknown')}")
    return str(getattr(response, "content", "")).strip()


def _extract_trace_tools(trace: Any) -> List[str]:
    steps = trace.get("steps", []) if isinstance(trace, dict) else getattr(trace, "steps", [])
    tools: List[str] = []
    for step in steps or []:
        if isinstance(step, dict):
            st = step.get("step_type", "tool_call")
            if st in ("tool_call", "tool"):
                name = step.get("tool_name") or step.get("name") or ""
                if name:
                    tools.append(str(name))
        else:
            st = getattr(step, "step_type", "")
            st_val = getattr(st, "value", str(st))
            if st_val in ("tool_call", "tool"):
                name = getattr(step, "tool_name", "") or getattr(step, "name", "")
                if not name:
                    inp = getattr(step, "input", {}) or {}
                    if isinstance(inp, dict):
                        name = inp.get("tool", "") or ""
                if name:
                    tools.append(str(name))
    return tools


def _extract_trace_outcome(trace: Any) -> float:
    raw = (
        trace.get("outcome", trace.get("feedback"))
        if isinstance(trace, dict)
        else getattr(trace, "outcome", getattr(trace, "feedback", None))
    )
    if isinstance(raw, bool):
        return 1.0 if raw else 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        low = raw.strip().lower()
        if low in ("success", "ok", "true"):
            return 1.0
        if low in ("failure", "fail", "false"):
            return 0.0
        try:
            return float(low)
        except ValueError:
            return 0.0
    return 0.0


def _extract_trace_query(trace: Any) -> str:
    if isinstance(trace, dict):
        return str(trace.get("query", "") or "")
    return str(getattr(trace, "query", "") or "")


@lru_cache(maxsize=1)
def get_skill_engine() -> SkillEngine:
    """Return the singleton unified SkillEngine."""
    return SkillEngine()
