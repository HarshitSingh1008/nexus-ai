"""
NEXUS AI — WorkflowCompiler adapter over unified SkillEngine (`SKILL.md`).

Compiles natural-language task descriptions into reusable parameterized
workflows, stores canonical `<slug>/SKILL.md` definitions via `SkillEngine`,
and maintains `.nexflow.json` backward compatibility.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from functools import lru_cache
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional
import uuid

from nexus_brain.skill_engine import (
    SkillEngine,
    SkillParameterSpec,
    SkillSpec,
    SkillStepSpec,
    get_skill_engine,
)
from nexus_config.audit_logger import get_audit_logger
from nexus_config.settings import APP_ROOT, get_settings

logger = logging.getLogger("nexus.workflow")


@dataclass
class WorkflowStep:
    """A single step in a compiled workflow."""

    id: str
    description: str
    tool: str
    tool_input: Dict[str, Any]
    depends_on: List[str] = field(default_factory=list)
    retry_on_failure: bool = False
    timeout_seconds: int = 30


@dataclass
class WorkflowParameter:
    """Runtime parameter slot for a compiled workflow."""

    name: str
    description: str
    type: Literal["string", "number", "boolean", "file", "choice"] = "string"
    default: Any = ""
    required: bool = False
    choices: List[str] = field(default_factory=list)


@dataclass
class Workflow:
    """Compiled workflow macro synchronized with a `kind='workflow'` SkillSpec."""

    workflow_id: str
    name: str
    description: str
    version: str = "1.0.0"
    author: str = "NEXUS AI"
    created_at: str = ""
    updated_at: str = ""
    parameters: List[WorkflowParameter] = field(default_factory=list)
    steps: List[WorkflowStep] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    execution_count: int = 0
    last_execution: str = ""
    avg_duration_ms: float = 0.0
    success_rate: float = 1.0

    def to_skill_spec(self) -> SkillSpec:
        return SkillSpec(
            name=self.name,
            description=self.description,
            kind="workflow",
            version=self.version,
            author=self.author,
            tags=list(self.tags or ["workflow"]),
            parameters=[
                SkillParameterSpec(
                    name=p.name,
                    description=p.description,
                    type=p.type,
                    default=p.default,
                    required=p.required,
                    choices=list(p.choices),
                )
                for p in self.parameters
            ],
            steps=[
                SkillStepSpec(
                    id=s.id,
                    description=s.description,
                    tool=s.tool,
                    tool_input=dict(s.tool_input or {}),
                    depends_on=list(s.depends_on or []),
                    retry_on_failure=s.retry_on_failure,
                    timeout_seconds=s.timeout_seconds,
                )
                for s in self.steps
            ],
            created_at=self.created_at,
            updated_at=self.updated_at,
            execution_count=self.execution_count,
            last_execution=self.last_execution,
            avg_duration_ms=self.avg_duration_ms,
            success_rate=self.success_rate,
            metadata={"workflow_id": self.workflow_id},
        )

    @classmethod
    def from_skill_spec(cls, spec: SkillSpec) -> "Workflow":
        return cls(
            workflow_id=str(spec.metadata.get("workflow_id") or str(uuid.uuid4())),
            name=spec.name,
            description=spec.description,
            version=spec.version,
            author=spec.author,
            created_at=spec.created_at,
            updated_at=spec.updated_at,
            parameters=[
                WorkflowParameter(
                    name=p.name,
                    description=p.description,
                    type=p.type if p.type in ("string", "number", "boolean", "file", "choice") else "string",
                    default=p.default,
                    required=p.required,
                    choices=list(p.choices),
                )
                for p in spec.parameters
            ],
            steps=[
                WorkflowStep(
                    id=s.id,
                    description=s.description,
                    tool=s.tool,
                    tool_input=dict(s.tool_input or {}),
                    depends_on=list(s.depends_on),
                    retry_on_failure=s.retry_on_failure,
                    timeout_seconds=s.timeout_seconds,
                )
                for s in spec.steps
            ],
            tags=list(spec.tags),
            execution_count=spec.execution_count,
            last_execution=spec.last_execution,
            avg_duration_ms=spec.avg_duration_ms,
            success_rate=spec.success_rate,
        )


COMPILATION_PROMPT = """You are NEXUS AI's workflow compiler. Convert the user's description of a multi-step task into a reusable workflow macro.

Available tools with descriptions:
{tools_descriptions}

User description: {task_description}

Rules:
1. Break the task into individual tool call steps in order.
2. Each step should use one tool from the available tools list.
3. Steps that depend on previous steps MUST list those in "depends_on".
4. Identify any parameters the user should customize on re-run (e.g., file paths, names, URLs).
5. Mark parameters as {{param_name}} in tool_input values.
6. Simple, single-step tasks may still be recorded for convenience reuse but with minimal complexity.

Respond with JSON ONLY — no markdown, no explanation:
{{
    "name": "Short kebab-case name for the workflow",
    "description": "Brief description of what it does",
    "tags": ["productivity", "category"],
    "parameters": [
        {{
            "name": "param_name",
            "description": "What this parameter controls",
            "type": "string|number|boolean|file|choice",
            "default": "",
            "required": true,
            "choices": []
        }}
    ],
    "steps": [
        {{
            "id": "step_1",
            "description": "What this step does",
            "tool": "tool_name",
            "tool_input": {{"key": "value with {{param}}"}},
            "depends_on": [],
            "retry_on_failure": false,
            "timeout_seconds": 30
        }}
    ]
}}"""


class WorkflowCompiler:
    """
    Compiles NL descriptions into reusable workflows, persisting canonical
    `SKILL.md` definitions through `SkillEngine` with `.nexflow.json` compatibility.
    """

    def __init__(
        self,
        workflows_dir: Optional[Path] = None,
        skills_engine: Optional[SkillEngine] = None,
    ) -> None:
        self._settings = get_settings()
        self._audit_logger = get_audit_logger()
        self._workflows_dir = Path(workflows_dir) if workflows_dir else (APP_ROOT / "workflows")
        self._workflows_dir.mkdir(parents=True, exist_ok=True)
        self._engine = skills_engine or get_skill_engine()

    async def compile(
        self,
        task_description: str,
        tools_descriptions: str,
    ) -> Optional[Workflow]:
        """Compile a natural-language task description into a Workflow."""
        from nexus_brain.llm_router import get_llm_router

        prompt = COMPILATION_PROMPT.format(
            task_description=task_description[:2000],
            tools_descriptions=tools_descriptions[:3000],
        )

        router = get_llm_router()
        response = await router.generate(
            messages=[
                {"role": "system", "content": "You are a workflow compiler. Respond with JSON only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )

        if not response.success:
            logger.error("Workflow compilation failed: %s", response.error)
            return None

        try:
            data = json.loads(response.content)
        except json.JSONDecodeError as e:
            logger.error("Workflow JSON parse failed: %s", e)
            return None

        if not data.get("name") or not data.get("steps"):
            logger.warning("Workflow compilation produced incomplete output")
            return None

        import datetime

        now = datetime.datetime.now().isoformat()
        parameters = [
            WorkflowParameter(
                name=p.get("name", "param"),
                description=p.get("description", ""),
                type=p.get("type", "string"),
                default=p.get("default", ""),
                required=p.get("required", False),
                choices=p.get("choices", []),
            )
            for p in data.get("parameters", [])
        ]
        steps = [
            WorkflowStep(
                id=s.get("id", f"step_{idx + 1}"),
                description=s.get("description", ""),
                tool=s.get("tool", ""),
                tool_input=s.get("tool_input", {}),
                depends_on=s.get("depends_on", []),
                retry_on_failure=s.get("retry_on_failure", False),
                timeout_seconds=s.get("timeout_seconds", 30),
            )
            for idx, s in enumerate(data.get("steps", []))
        ]

        return Workflow(
            workflow_id=str(uuid.uuid4()),
            name=data.get("name", "unnamed_workflow"),
            description=data.get("description", task_description[:500]),
            version="1.0.0",
            author="NEXUS AI",
            created_at=now,
            updated_at=now,
            parameters=parameters,
            steps=steps,
            tags=data.get("tags", []),
        )

    def save_workflow(self, workflow: Workflow) -> bool:
        """Persist workflow as canonical SKILL.md via SkillEngine and `.nexflow.json` compat."""
        try:
            self._workflows_dir.mkdir(parents=True, exist_ok=True)
            file_path = self._workflows_dir / f"{workflow.name}.nexflow.json"
            file_path.write_text(json.dumps(asdict(workflow), indent=2, default=str), encoding="utf-8")
            self._engine.register(workflow.to_skill_spec(), persist=True)
            return True
        except Exception as e:
            logger.error("Failed to save workflow '%s': %s", workflow.name, e)
            return False

    def load_workflow(self, name: str) -> Optional[Workflow]:
        """Load workflow from `.nexflow.json` or migrated `SKILL.md` in SkillEngine."""
        file_path = self._workflows_dir / f"{name}.nexflow.json"
        if file_path.exists():
            try:
                spec = self._engine.migrate_nexflow_json(file_path, persist=True)
                return Workflow.from_skill_spec(spec)
            except Exception as e:
                logger.error("Failed to load workflow '%s': %s", name, e)
                return None

        spec = self._engine.get(name)
        if spec and spec.kind == "workflow":
            return Workflow.from_skill_spec(spec)
        return None

    def list_workflows(self) -> List[str]:
        """List saved workflow names across `.nexflow.json` and SkillEngine."""
        names = {p.stem.replace(".nexflow", "") for p in self._workflows_dir.glob("*.nexflow.json")}
        for spec in self._engine.list_skills(kind="workflow"):
            names.add(spec.name)
        return sorted(names)

    def delete_workflow(self, name: str) -> bool:
        """Delete a workflow from both SkillEngine and `.nexflow.json` storage."""
        deleted = False
        file_path = self._workflows_dir / f"{name}.nexflow.json"
        if file_path.exists():
            file_path.unlink()
            deleted = True
        if self._engine.unregister(name, delete_disk=True):
            deleted = True
        return deleted

    async def execute(
        self,
        workflow: Workflow,
        parameter_values: Dict[str, Any],
        tool_executor: Any,
    ) -> Dict[str, Any]:
        """Execute a compiled workflow by delegating to unified SkillEngine.execute()."""
        spec = workflow.to_skill_spec()
        result = await self._engine.execute(
            spec,
            params=parameter_values,
            tool_executor=tool_executor,
            persist_stats=False,
        )
        workflow.execution_count = spec.execution_count
        workflow.last_execution = spec.last_execution
        workflow.avg_duration_ms = spec.avg_duration_ms
        workflow.success_rate = spec.success_rate
        self.save_workflow(workflow)
        return {
            "success": result.success,
            "results": result.results,
            "errors": result.errors,
            "duration_ms": result.duration_ms,
            "workflow_name": workflow.name,
        }


@lru_cache(maxsize=1)
def get_workflow_compiler() -> WorkflowCompiler:
    """Return the singleton WorkflowCompiler instance."""
    return WorkflowCompiler()
