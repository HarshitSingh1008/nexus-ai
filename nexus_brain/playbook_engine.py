"""
NEXUS AI — LAW 1.1 PlaybookEngine adapter over unified SkillEngine (`SKILL.md`).

Consolidates playbook loading, keyword/intent matching (`STEP 0`), and step
execution onto `SkillEngine`, while preserving bounded decomposition (`STEP 3`),
API discovery delegation (`STEP 4`), and project memory (`STEP 5`).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from functools import lru_cache
import json
import logging
import time
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple
import uuid

from nexus_brain.llm_router import get_llm_router
from nexus_brain.skill_engine import SkillEngine, SkillSpec, SkillStepSpec
from nexus_config.audit_logger import get_audit_logger
from nexus_config.settings import APP_ROOT, get_settings

logger = logging.getLogger("nexus.playbook_engine")


@dataclass
class PlaybookStep:
    """A single step in a playbook workflow."""

    id: str
    description: str
    tool: str  # "llm" | tool_name | "sub_playbook"
    tool_input: Optional[Dict[str, Any]] = None
    sub_playbook: Optional[str] = None
    llm_prompt_template: Optional[str] = None
    output_key: Optional[str] = None
    can_fail_safely: bool = False
    requires_human_checkpoint: bool = False
    max_retries: int = 1


@dataclass
class Playbook:
    """Playbook definition synchronized with a `kind='playbook'` SkillSpec."""

    name: str
    description: str
    version: str = "1.0.0"
    trigger_keywords: List[str] = field(default_factory=list)
    trigger_intents: List[str] = field(default_factory=list)
    steps: List[PlaybookStep] = field(default_factory=list)
    required_tools: List[str] = field(default_factory=list)
    required_human_setup: str = ""
    output_schema: Dict[str, str] = field(default_factory=dict)

    def to_skill_spec(self) -> SkillSpec:
        return SkillSpec(
            name=self.name,
            description=self.description,
            kind="playbook",
            version=self.version,
            tags=["playbook"],
            trigger_keywords=list(self.trigger_keywords),
            trigger_intents=list(self.trigger_intents),
            steps=[
                SkillStepSpec(
                    id=s.id,
                    description=s.description,
                    tool=s.tool,
                    tool_input=dict(s.tool_input or {}),
                    output_key=s.output_key or "",
                    max_retries=s.max_retries,
                    can_fail_safely=s.can_fail_safely,
                    requires_human_checkpoint=s.requires_human_checkpoint,
                    llm_prompt_template=s.llm_prompt_template,
                    sub_playbook=s.sub_playbook,
                )
                for s in self.steps
            ],
            required_tools=list(self.required_tools),
            required_human_setup=self.required_human_setup,
            output_schema=dict(self.output_schema),
        )

    @classmethod
    def from_skill_spec(cls, spec: SkillSpec) -> "Playbook":
        return cls(
            name=spec.name,
            description=spec.description,
            version=spec.version,
            trigger_keywords=list(spec.trigger_keywords),
            trigger_intents=list(spec.trigger_intents),
            steps=[
                PlaybookStep(
                    id=s.id,
                    description=s.description,
                    tool=s.tool,
                    tool_input=dict(s.tool_input or {}) if s.tool_input else None,
                    sub_playbook=s.sub_playbook,
                    llm_prompt_template=s.llm_prompt_template,
                    output_key=s.output_key or None,
                    can_fail_safely=s.can_fail_safely,
                    requires_human_checkpoint=s.requires_human_checkpoint,
                    max_retries=s.max_retries,
                )
                for s in spec.steps
            ],
            required_tools=list(spec.required_tools),
            required_human_setup=spec.required_human_setup,
            output_schema=dict(spec.output_schema),
        )


@dataclass
class PlaybookResult:
    """Result of executing a playbook."""

    success: bool = False
    playbook_state: Dict[str, Any] = field(default_factory=dict)
    failed_steps: List[Tuple[str, str]] = field(default_factory=list)
    duration_ms: float = 0.0
    partial: bool = False
    preview_url: Optional[str] = None
    campaign_id: Optional[str] = None


@dataclass
class SubGoal:
    """A single node in a bounded decomposition tree."""

    id: str
    description: str
    tool: str
    tool_input: Optional[Dict[str, Any]] = None
    dependencies: List[str] = field(default_factory=list)
    status: str = "pending"
    result: Optional[str] = None
    error: Optional[str] = None
    debug_retries: int = 0


DECOMPOSITION_PROMPT = """You are NEXUS AI's bounded decomposition engine. Break the following goal into a tree of sub-goals that can be executed by available tools.

Goal: {goal}

Available tools: {tools_list}

Rules:
1. Max {max_nodes} sub-goals total.
2. Each sub-goal must map to an available tool or be marked "decompose" for further breakdown.
3. Mark dependencies between sub-goals (which must complete before others).
4. If a sub-goal is too complex, mark it as "decompose" to recurse (max depth: {max_depth}).
5. Each sub-goal needs: id, description, tool, tool_input, dependencies.

Respond with JSON ONLY:
{{
    "task_description": "Brief description",
    "sub_goals": [
        {{
            "id": "sg_1",
            "description": "What this sub-goal does",
            "tool": "tool_name_or_decompose",
            "tool_input": {{"param1": "value1"}},
            "dependencies": []
        }}
    ]
}}"""


class PlaybookEngine:
    """
    LAW 1.1 Playbook Engine — delegates playbook loading, STEP 0 matching, and
    step execution to unified `SkillEngine`, while retaining bounded decomposition.
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._audit_logger = get_audit_logger()
        self._llm_router = get_llm_router()
        self._playbooks_dir = APP_ROOT / "playbooks"
        self._playbooks_dir.mkdir(parents=True, exist_ok=True)
        self._skills_dir = APP_ROOT / "skills" / "playbooks"
        self._engine = SkillEngine(skills_dir=self._skills_dir, include_builtins=False)
        self._playbooks: Dict[str, Playbook] = {}
        self._tool_executor: Optional[Callable[[str, Dict[str, Any], bool], Awaitable[str]]] = None
        self._load_playbooks()

    def set_tool_executor(
        self,
        executor: Callable[[str, Dict[str, Any], bool], Awaitable[str]],
    ) -> None:
        """Set the tool execution function (injected by application layer)."""
        self._tool_executor = executor

    # ── Playbook Loading & Migration ──────────────────────────────────────

    def _load_playbooks(self) -> int:
        """Load SKILL.md playbooks and migrate legacy `playbooks/*.json` into SkillEngine."""
        count = 0
        self._engine = SkillEngine(skills_dir=self._skills_dir, include_builtins=False)
        self._playbooks.clear()

        for file_path in sorted(self._playbooks_dir.glob("*.json")):
            try:
                spec = self._engine.migrate_playbook_json(file_path, persist=True)
                pb = Playbook.from_skill_spec(spec)
                self._playbooks[pb.name] = pb
                count += 1
            except Exception as e:
                logger.warning("Failed to load playbook '%s': %s", file_path.stem, e)

        for spec in self._engine.list_skills(kind="playbook"):
            if spec.name not in self._playbooks:
                self._playbooks[spec.name] = Playbook.from_skill_spec(spec)
                count += 1

        logger.info("Loaded %d playbooks from %s", len(self._playbooks), self._playbooks_dir)
        return len(self._playbooks)

    def reload_playbooks(self) -> int:
        """Reload all playbooks from disk."""
        return self._load_playbooks()

    def get_playbook(self, name: str) -> Optional[Playbook]:
        """Get a playbook by name."""
        return self._playbooks.get(name)

    def list_playbooks(self) -> List[str]:
        """List all loaded playbook names."""
        return sorted(self._playbooks.keys())

    # ── STEP 0: Playbook Match ────────────────────────────────────────────

    def match_playbook(
        self,
        goal: str,
        intent: Optional[str] = None,
    ) -> Optional[Playbook]:
        """Match a goal against loaded playbooks via SkillEngine."""
        matched_spec = self._engine.match(goal, intent=intent, kind="playbook")
        if matched_spec is None:
            return None
        return self._playbooks.get(matched_spec.name) or Playbook.from_skill_spec(matched_spec)

    # ── STEP 1/2: Playbook Execution ──────────────────────────────────────

    async def execute_playbook(
        self,
        playbook: Playbook,
        state: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[Callable[[str, str], Awaitable[None]]] = None,
    ) -> PlaybookResult:
        """Execute a playbook workflow by delegating step execution to SkillEngine."""
        spec = playbook.to_skill_spec()

        async def _llm_bridge(step_spec: SkillStepSpec, pb_state: Dict[str, Any]) -> str:
            step = PlaybookStep(
                id=step_spec.id,
                description=step_spec.description,
                tool=step_spec.tool,
                llm_prompt_template=step_spec.llm_prompt_template,
            )
            return await self._execute_llm_step(step, pb_state)

        async def _tool_bridge(tool_name: str, tool_input: Dict[str, Any], is_ui: bool) -> str:
            if self._tool_executor is None:
                raise RuntimeError("Tool executor not set — call set_tool_executor() first.")
            return await self._tool_executor(tool_name, tool_input, is_ui)

        exec_res = await self._engine.execute(
            spec,
            state=state,
            tool_executor=_tool_bridge,
            llm_executor=_llm_bridge,
            progress_callback=progress_callback,
            persist_stats=False,
        )

        return PlaybookResult(
            success=exec_res.success,
            playbook_state=exec_res.state,
            failed_steps=exec_res.failed_steps,
            duration_ms=exec_res.duration_ms,
            partial=exec_res.partial,
            preview_url=exec_res.state.get("preview_url"),
            campaign_id=exec_res.state.get("campaign_id"),
        )

    async def _execute_llm_step(
        self,
        step: PlaybookStep,
        pb_state: Dict[str, Any],
    ) -> str:
        """Execute an LLM reasoning step via configured router."""
        if not step.llm_prompt_template:
            raise ValueError(f"LLM step '{step.id}' has no prompt template")

        prompt = step.llm_prompt_template.format(
            state=json.dumps(pb_state, indent=2),
            **pb_state,
        )
        response = await self._llm_router.generate(
            messages=[
                {"role": "system", "content": "You are NEXUS AI executing a playbook step."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=1024,
            prefer_provider="groq",
        )
        if not response.success:
            raise RuntimeError(f"LLM step failed: {response.error}")
        return response.content.strip()

    async def _execute_tool_step(
        self,
        step: PlaybookStep,
        pb_state: Dict[str, Any],
    ) -> str:
        """Execute a single tool step with `${var}` resolution."""
        if self._tool_executor is None:
            raise RuntimeError("Tool executor not set — call set_tool_executor() first.")
        tool_input = self._engine.resolve_templates(dict(step.tool_input or {}), None, pb_state)
        return await self._tool_executor(step.tool, tool_input, False)

    # ── STEP 3: Bounded Decomposition ────────────────────────────────────

    async def decompose_goal(
        self,
        goal: str,
        tools_list: str,
        depth: int = 0,
    ) -> List[SubGoal]:
        """Decompose a goal into a bounded tree of sub-goals."""
        max_depth = self._settings.MAX_RECURSION_DEPTH
        max_nodes = self._settings.MAX_DAG_NODES

        if depth >= max_depth:
            raise RuntimeError(
                f"Max recursion depth ({max_depth}) exceeded for goal: {goal[:100]}"
            )

        prompt = DECOMPOSITION_PROMPT.format(
            goal=goal[:1000],
            tools_list=tools_list[:2000],
            max_nodes=max_nodes,
            max_depth=max_depth,
        )

        response = await self._llm_router.generate(
            messages=[
                {"role": "system", "content": "You are a task decomposition expert. Respond with JSON only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=2000,
            response_format={"type": "json_object"},
            prefer_provider="groq",
        )

        if not response.success:
            return [SubGoal(id="sg_0", description=goal[:200], tool="llm", tool_input={"prompt": goal})]

        try:
            data = json.loads(response.content)
            raw_goals = data.get("sub_goals", [])
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning("Decomposition parsing failed: %s", e)
            return [SubGoal(id="sg_0", description=goal[:200], tool="llm", tool_input={"prompt": goal})]

        if not raw_goals:
            return [SubGoal(id="sg_0", description=goal[:200], tool="llm", tool_input={"prompt": goal})]

        if len(raw_goals) > max_nodes:
            logger.warning("Decomposition produced %d sub-goals, truncating to %d", len(raw_goals), max_nodes)
            raw_goals = raw_goals[:max_nodes]

        sub_goals: List[SubGoal] = []
        for g in raw_goals:
            sub_goals.append(
                SubGoal(
                    id=g.get("id", f"sg_{len(sub_goals)}"),
                    description=g.get("description", ""),
                    tool=g.get("tool", "llm"),
                    tool_input=g.get("tool_input"),
                    dependencies=g.get("dependencies", []),
                )
            )

        final_goals: List[SubGoal] = []
        for sg in sub_goals:
            if sg.tool == "decompose":
                try:
                    children = await self.decompose_goal(sg.description, tools_list, depth + 1)
                    sg.status = "completed"
                    final_goals.append(sg)
                    final_goals.extend(children)
                except RuntimeError as e:
                    logger.warning("Decomposition recursion halted: %s", e)
                    sg.tool = "llm"
                    final_goals.append(sg)
            else:
                final_goals.append(sg)

        return final_goals

    async def execute_decomposition(
        self,
        sub_goals: List[SubGoal],
        progress_callback: Optional[Callable[[str, str], Awaitable[None]]] = None,
    ) -> Dict[str, Any]:
        """Execute a bounded decomposition tree of SubGoals."""
        if self._tool_executor is None:
            raise RuntimeError("Tool executor not set — call set_tool_executor() first.")

        max_retries = self._settings.MAX_DEBUG_RETRIES
        results: Dict[str, Any] = {}
        completed: set[str] = set()
        failed: List[Tuple[str, str]] = []
        escalated: List[str] = []

        while len(completed) + len(failed) + len(escalated) < len(sub_goals):
            ready = []
            for g in sub_goals:
                if g.id in completed or g.id in [f[0] for f in failed] or g.id in escalated:
                    continue
                if g.status == "completed":
                    continue
                if all(d in completed for d in g.dependencies):
                    ready.append(g)

            if not ready:
                break

            for goal in ready:
                if progress_callback:
                    await progress_callback(goal.id, "running")
                try:
                    if goal.tool == "llm":
                        prompt = (
                            goal.tool_input.get("prompt", goal.description)
                            if goal.tool_input
                            else goal.description
                        )
                        response = await self._llm_router.generate(
                            messages=[
                                {"role": "system", "content": "Execute this sub-goal."},
                                {"role": "user", "content": prompt},
                            ],
                            temperature=0.1,
                            max_tokens=1024,
                            prefer_provider="groq",
                        )
                        result = response.content if response.success else f"Error: {response.error}"
                    else:
                        result = await self._tool_executor(goal.tool, goal.tool_input or {}, False)

                    results[goal.id] = result
                    goal.status = "completed"
                    completed.add(goal.id)
                    if progress_callback:
                        await progress_callback(goal.id, "completed")
                except Exception as e:
                    goal.debug_retries += 1
                    error_msg = f"{type(e).__name__}: {e}"
                    if goal.debug_retries >= max_retries:
                        escalated.append(goal.id)
                        goal.status = "escalated"
                        results[goal.id] = f"ESCALATED: {error_msg}"
                        if progress_callback:
                            await progress_callback(goal.id, "escalated")
                    else:
                        failed.append((goal.id, error_msg))
                        goal.status = "failed"
                        if progress_callback:
                            await progress_callback(goal.id, "failed")

        return results

    # ── STEP 4: API Discovery ─────────────────────────────────────────────

    async def discover_api(
        self,
        service_name: str,
        docs_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Discover REST endpoints and auth setup via `nexus_tools.api_discovery`."""
        from nexus_tools.api_discovery import get_api_discoverer

        discovery = await get_api_discoverer().discover(service_name=service_name, docs_url=docs_url)
        return {
            "service": discovery.service_name,
            "base_url": discovery.base_url,
            "auth_type": discovery.auth_type,
            "endpoints": [asdict(ep) for ep in discovery.endpoints],
            "needs_human_setup": discovery.needs_human_setup,
            "status": "needs_human_setup" if discovery.needs_human_setup else "ready",
            "message": discovery.human_setup_instructions,
        }

    # ── STEP 5: Project Memory ────────────────────────────────────────────

    def store_project_memory(
        self,
        goal: str,
        playbook_name: str,
        result: PlaybookResult,
    ) -> str:
        """Persist completed project outcome into vector memory."""
        try:
            from nexus_memory.vector_store import get_vector_store

            store = get_vector_store()
            doc_id = f"proj_{uuid.uuid4().hex[:12]}"
            document = json.dumps(
                {
                    "goal": goal,
                    "playbook": playbook_name,
                    "success": result.success,
                    "duration_ms": result.duration_ms,
                    "preview_url": result.preview_url,
                    "campaign_id": result.campaign_id,
                    "state_keys": list(result.playbook_state.keys()),
                },
                indent=2,
            )
            store.add_memory(
                collection="project_memory",
                doc_id=doc_id,
                document=document,
                metadata={
                    "goal": goal[:200],
                    "playbook": playbook_name,
                    "success": result.success,
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                },
            )
            return doc_id
        except Exception as e:
            logger.warning("Failed to store project memory: %s", e)
            return ""

    def query_project_memory(
        self,
        query: str,
        n: int = 3,
    ) -> List[Dict[str, Any]]:
        """Query project memory for similar past executions."""
        try:
            from nexus_memory.vector_store import get_vector_store

            result = get_vector_store().query("project_memory", query, n)
            documents = []
            if result and result.get("documents"):
                for doc in result["documents"][0]:
                    try:
                        documents.append(json.loads(doc))
                    except (json.JSONDecodeError, TypeError):
                        documents.append({"raw": doc})
            return documents
        except Exception as e:
            logger.warning("Project memory query failed: %s", e)
            return []

    # ── Candidate Playbook Generation ─────────────────────────────────────

    def generate_candidate_playbook(
        self,
        goal: str,
        sub_goals: List[SubGoal],
        result: Dict[str, Any],
    ) -> str:
        """Persist a candidate playbook in both SKILL.md and JSON review formats."""
        playbook_name = f"candidate_{uuid.uuid4().hex[:8]}"
        steps = [
            {
                "id": sg.id,
                "description": sg.description,
                "tool": sg.tool,
                "tool_input": sg.tool_input,
                "output_key": sg.id,
                "can_fail_safely": True,
                "max_retries": 1,
            }
            for sg in sub_goals
            if sg.tool != "decompose"
        ]
        req_tools = sorted(
            {sg.tool for sg in sub_goals if sg.tool not in ("llm", "decompose")}
        )
        candidate = {
            "name": playbook_name,
            "description": f"Candidate playbook for: {goal[:200]}",
            "version": "0.1.0",
            "trigger_keywords": [],
            "trigger_intents": [],
            "steps": steps,
            "required_tools": req_tools,
            "required_human_setup": "Review and approve this candidate playbook before adding to the library.",
            "output_schema": {},
        }
        candidate_path = self._playbooks_dir / f"{playbook_name}.json"
        candidate_path.write_text(json.dumps(candidate, indent=2), encoding="utf-8")
        self._engine.migrate_playbook_json(candidate_path, persist=True)
        return str(candidate_path)


@lru_cache(maxsize=1)
def get_playbook_engine() -> PlaybookEngine:
    """Return the singleton PlaybookEngine instance."""
    return PlaybookEngine()
