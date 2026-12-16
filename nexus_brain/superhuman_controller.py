"""Minimal 3-Role Superhuman Controller with streaming line-by-line execution."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

logger = logging.getLogger("nexus.superhuman")

_PROTOCOL_ORDER_NOTE = (
    "Protocol-First Speed Ladder: Tier 0 (run_system_command, python_interpreter, file_manager, mcp_bridge) "
    "-> Tier 1 (web_tools CDP DOM) -> Tier 2 (desktop_automation UIA) -> Tier 3 (Computer Use fallback)."
)


@dataclass
class Milestone:
    id: str
    goal: str
    resource_type: Literal["headless", "gui"] = "headless"
    preferred_tier: int = 0
    done_when: str = ""
    max_retries: int = 2


def _extract_json_block(raw: str) -> Any:
    text = (raw or "").strip()
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.I)
    if fenced:
        text = fenced.group(1).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    for opener, closer in (("[", "]"), ("{", "}")):
        i = text.find(opener)
        j = text.rfind(closer)
        if i != -1 and j > i:
            try:
                return json.loads(text[i : j + 1])
            except Exception:
                pass
    return None


class SuperhumanController:
    """3-Role controller: Feasibility Gate -> Deep Milestone Planner -> Streaming Line Executor + Fast Decider."""

    def __init__(self, llm_router: Any = None, tool_registry: Any = None, memory_store: Any = None) -> None:
        self._router = llm_router
        self._registry = tool_registry
        self._memory = memory_store

    def _get_router(self):
        if self._router is None:
            from nexus_brain.llm_router import get_llm_router
            self._router = get_llm_router()
        return self._router

    def _get_registry(self):
        if self._registry is None:
            from nexus_tools.registry import get_tool_registry
            self._registry = get_tool_registry()
        return self._registry

    def _get_memory(self):
        if self._memory is None:
            try:
                from nexus_memory.memory_store import get_memory_store
                self._memory = get_memory_store()
            except Exception:
                return None
        return self._memory

    def _checkpoint_step(self, task_id: str, step_idx: int, milestone: Milestone, status: str, detail: str = "") -> None:
        if not task_id:
            return
        mem = self._get_memory()
        if mem is not None and hasattr(mem, "record_task_step"):
            try:
                mem.record_task_step(
                    task_id=task_id,
                    step_index=step_idx,
                    tool_name=f"milestone:{milestone.id}",
                    status=status,
                    detail=detail[:500],
                )
            except Exception:
                pass

    # ── Role 1: Feasibility & Spec Gate ───────────────────────────────────────

    async def check_feasibility(
        self,
        goal: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str, List[str]]:
        """Deterministic pre-flight check + optional fast decider gate."""
        clean_goal = (goal or "").strip()
        if not clean_goal:
            return False, "Empty goal provided.", []

        meta = metadata or {}
        predicates: List[str] = list(meta.get("done_when") or [])
        for req_path in meta.get("required_paths") or []:
            p = Path(str(req_path))
            if not p.exists():
                return False, f"Required path missing: {req_path}", predicates
            predicates.append(f"exists:{req_path}")

        if meta.get("require_cdp"):
            predicates.append("cdp_connected")

        if meta.get("use_llm_feasibility"):
            ok, reason = await self.decide_bool(
                f"Is this task feasible on a Windows desktop? Goal: {clean_goal}",
                evidence=json.dumps({"required_paths": meta.get("required_paths", [])}),
            )
            if not ok:
                return False, reason or "Feasibility gate rejected goal.", predicates

        if not predicates:
            predicates.append(f"goal_satisfied:{clean_goal[:80]}")
        return True, "Feasible", predicates

    # ── Role 2: Deep Milestone Planner / Replanner ────────────────────────────

    async def plan_milestones(
        self,
        goal: str,
        *,
        task_id: str = "",
        context: str = "",
    ) -> List[Milestone]:
        """Call planner ONCE to produce 2-8 verifiable Milestones."""
        router = self._get_router()
        prompt = (
            f"{_PROTOCOL_ORDER_NOTE}\n"
            "Return ONLY a JSON array of 2 to 8 milestone objects with keys: "
            "id, goal, resource_type ('headless'|'gui'), preferred_tier (0|1|2|3), done_when, max_retries (2).\n"
            f"Goal: {goal}\n"
        )
        if context:
            prompt += f"Context: {context[:1500]}\n"
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": "You are a concise DAG milestone planner. Output JSON array only."},
                {"role": "user", "content": prompt},
            ],
            role="planner",
            temperature=0.1,
            max_tokens=1200,
        )
        parsed = _extract_json_block(resp.content) if resp.success else None
        milestones: List[Milestone] = []
        if isinstance(parsed, list):
            for i, item in enumerate(parsed[:8]):
                if not isinstance(item, dict):
                    continue
                rt = "gui" if str(item.get("resource_type") or "").lower() == "gui" else "headless"
                tier = max(0, min(3, int(item.get("preferred_tier", 0))))
                milestones.append(
                    Milestone(
                        id=str(item.get("id") or f"m{i+1}"),
                        goal=str(item.get("goal") or goal),
                        resource_type=rt,
                        preferred_tier=tier,
                        done_when=str(item.get("done_when") or "verified"),
                        max_retries=max(1, min(3, int(item.get("max_retries", 2)))),
                    )
                )
        if not milestones:
            milestones = [Milestone(id="m1", goal=goal, resource_type="headless", preferred_tier=0, done_when="verified")]

        for idx, m in enumerate(milestones):
            self._checkpoint_step(task_id, idx, m, "planned", m.goal)
        return milestones

    async def replan(
        self,
        goal: str,
        failed_milestone: Milestone,
        error: str,
        *,
        task_id: str = "",
    ) -> List[Milestone]:
        """Replan remaining work when a milestone exhausts retries."""
        return await self.plan_milestones(
            goal,
            task_id=task_id,
            context=f"Previous milestone '{failed_milestone.id}' ({failed_milestone.goal}) failed: {error}",
        )

    # ── Role 3: Streaming Line-by-Line Executor + Fast Decider ────────────────

    async def decide_bool(
        self,
        question: str,
        *,
        evidence: str = "",
        deterministic_ok: Optional[bool] = None,
    ) -> Tuple[bool, str]:
        """Fast bounded boolean verdict (deterministic first, then decider role)."""
        if deterministic_ok is not None:
            return bool(deterministic_ok), "deterministic"
        router = self._get_router()
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": 'Reply with JSON only: {"yes": true|false, "reason": "..."}'},
                {"role": "user", "content": f"Question: {question}\nEvidence: {evidence[:1200]}"},
            ],
            role="decider",
            temperature=0.0,
            max_tokens=64,
        )
        parsed = _extract_json_block(resp.content) if resp.success else None
        if isinstance(parsed, dict) and "yes" in parsed:
            return bool(parsed["yes"]), str(parsed.get("reason") or "")
        return False, resp.error or "Unable to decide"

    async def execute_milestone(
        self,
        milestone: Milestone,
        *,
        task_id: str = "",
        context: str = "",
    ) -> Dict[str, Any]:
        """Stream NDJSON action lines and dispatch each immediately upon newline arrival."""
        from nexus_tools.automation_guard import get_automation_guard

        router = self._get_router()
        registry = self._get_registry()
        guard = get_automation_guard()

        messages = [
            {
                "role": "system",
                "content": (
                    f"{_PROTOCOL_ORDER_NOTE}\n"
                    "Output 1 to 6 NDJSON lines (one JSON object per line, no markdown): "
                    '{"tier": 0, "tool": "<canonical_tool>", "args": {...}, "expect": "..."}'
                ),
            },
            {
                "role": "user",
                "content": f"Milestone: {milestone.goal}\nDone when: {milestone.done_when}\n{context[:1000]}",
            },
        ]

        dispatched: List[Dict[str, Any]] = []
        stopped_reason = ""
        is_ui = milestone.resource_type == "gui"

        async for line in router.stream_lines(messages, role="executor", temperature=0.1, max_tokens=800):
            if callable(getattr(guard, "check_abort", None)) and guard.check_abort():
                stopped_reason = "AutomationGuard aborted"
                break
            action_obj = _extract_json_block(line)
            if not isinstance(action_obj, dict) or not action_obj.get("tool"):
                continue

            tool_name = str(action_obj["tool"])
            tool_args = dict(action_obj.get("args") or {})
            t_disp0 = __import__("time").perf_counter()
            raw_res = await registry.execute(tool_name, tool_args, is_ui=is_ui)
            disp_ms = (__import__("time").perf_counter() - t_disp0) * 1000.0
            parsed_res: Dict[str, Any] = {}
            if isinstance(raw_res, dict):
                parsed_res = raw_res
            elif isinstance(raw_res, str):
                maybe = _extract_json_block(raw_res)
                if isinstance(maybe, dict):
                    parsed_res = maybe

            try:
                from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
                get_six_clocks().record(
                    ActionClockRecord(
                        tool=tool_name,
                        action=str(tool_args.get("action") or tool_args.get("operation") or ""),
                        tier=int(action_obj.get("tier", milestone.preferred_tier)),
                        provider_slot="superhuman_stream",
                        dispatch_ms=round(disp_ms, 3),
                        verified=bool(parsed_res.get("verified", True)),
                        success=bool(parsed_res.get("success", True)),
                        zero_llm=False,
                        task_id=task_id,
                    )
                )
            except Exception:
                pass

            if parsed_res.get("success") is not False:
                try:
                    mem = self._get_memory()
                    if mem is not None and hasattr(mem, "record_task_step"):
                        mem.record_task_step(
                            task_id=task_id,
                            step_index=len(dispatched),
                            tool_name=tool_name,
                            status="completed",
                            output_payload={
                                "tool": tool_name,
                                "tier": int(action_obj.get("tier", milestone.preferred_tier)),
                                "args": tool_args,
                                "result": parsed_res,
                            },
                        )
                except Exception:
                    pass

            dispatched.append({"tool": tool_name, "args": tool_args, "result": parsed_res or raw_res})

            if parsed_res.get("requires_approval") is True:
                stopped_reason = "requires_approval"
                break
            if parsed_res.get("verified") is False or parsed_res.get("success") is False:
                stopped_reason = str(parsed_res.get("error") or "verification_failed")
                break

        ok = bool(dispatched) and not stopped_reason
        return {
            "success": ok,
            "milestone_id": milestone.id,
            "actions_dispatched": len(dispatched),
            "stopped_reason": stopped_reason,
            "results": dispatched,
        }

    async def run(
        self,
        goal: str,
        *,
        task_id: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Full 3-role execution: Feasibility -> Plan -> Streaming Milestones (+ bounded replan)."""
        feasible, reason, predicates = await self.check_feasibility(goal, metadata=metadata)
        if not feasible:
            return {"success": False, "stage": "feasibility", "error": reason, "predicates": predicates}

        milestones = await self.plan_milestones(goal, task_id=task_id)
        completed: List[Dict[str, Any]] = []
        replanned = False

        idx = 0
        while idx < len(milestones):
            m = milestones[idx]
            attempt = 0
            last_res: Dict[str, Any] = {}
            while attempt <= m.max_retries:
                attempt += 1
                self._checkpoint_step(task_id, idx, m, "running", f"attempt {attempt}")
                last_res = await self.execute_milestone(m, task_id=task_id)
                if last_res.get("success"):
                    self._checkpoint_step(task_id, idx, m, "completed", "ok")
                    completed.append(last_res)
                    break
                if last_res.get("stopped_reason") in ("requires_approval", "AutomationGuard aborted"):
                    self._checkpoint_step(task_id, idx, m, "paused", str(last_res.get("stopped_reason")))
                    return {
                        "success": False,
                        "stage": "execute",
                        "stopped_reason": last_res.get("stopped_reason"),
                        "completed": completed,
                    }
            else:
                self._checkpoint_step(task_id, idx, m, "failed", str(last_res.get("stopped_reason")))
                if not replanned:
                    replanned = True
                    milestones = await self.replan(goal, m, str(last_res.get("stopped_reason")), task_id=task_id)
                    idx = 0
                    continue
                return {
                    "success": False,
                    "stage": "execute",
                    "error": last_res.get("stopped_reason") or "Milestone retries exhausted",
                    "completed": completed,
                }
            idx += 1

        return {"success": True, "milestones_completed": len(completed), "completed": completed, "predicates": predicates}
