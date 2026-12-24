"""Stateless Disk-Backed Checkpoint Worker for long multi-step builds."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


def _atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".ckpt_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class CheckpointWorker:
    """Executes multi-step workflows with constant-size stateless payloads backed by checkpoint_plan.json."""

    def __init__(
        self,
        work_dir: str | Path,
        *,
        goal: str = "",
        steps: Optional[List[str]] = None,
        reference_image: Optional[str] = None,
        viewport_image: Optional[str] = None,
    ) -> None:
        self.work_dir = Path(work_dir)
        self.plan_path = self.work_dir / "checkpoint_plan.json"
        self.goal = goal
        self.steps = list(steps or [])
        self.reference_image = reference_image
        self.viewport_image = viewport_image

    def load_or_init(self) -> Dict[str, Any]:
        if self.plan_path.exists():
            plan = json.loads(self.plan_path.read_text(encoding="utf-8"))
            if isinstance(plan, dict) and isinstance(plan.get("steps"), list):
                return plan
        plan: Dict[str, Any] = {
            "goal": self.goal,
            "steps": list(self.steps),
            "completed_indices": [],
            "artifacts": [],
            "last_state_summary": "Initialized",
            "turn_count": 0,
            "errors": [],
        }
        _atomic_write_json(self.plan_path, plan)
        return plan

    def build_step_payload(self, plan: Dict[str, Any], next_idx: int) -> Dict[str, Any]:
        """Build a fresh, constant-size stateless payload (never concatenates old turn transcripts)."""
        steps = list(plan.get("steps") or [])
        completed = list(plan.get("completed_indices") or [])
        payload: Dict[str, Any] = {
            "goal": str(plan.get("goal") or "")[:300],
            "progress": f"{len(completed)}/{len(steps)}",
            "next_index": int(next_idx),
            "next_step": str(steps[next_idx])[:300],
            "last_state_summary": str(plan.get("last_state_summary") or "")[:300],
            "artifacts": [str(a)[:120] for a in list(plan.get("artifacts") or [])[-5:]],
        }
        if self.reference_image:
            payload["reference_image"] = self.reference_image
        if self.viewport_image:
            payload["viewport_image"] = self.viewport_image
        return payload

    def run(
        self,
        step_executor: Callable[[Dict[str, Any]], Dict[str, Any]],
        *,
        max_iterations: int = 20,
    ) -> Dict[str, Any]:
        plan = self.load_or_init()
        steps = list(plan.get("steps") or [])
        payload_sizes: List[int] = []

        for _ in range(max(1, int(max_iterations))):
            done_set = set(int(i) for i in (plan.get("completed_indices") or []))
            pending = [i for i in range(len(steps)) if i not in done_set]
            if not pending:
                break
            next_idx = pending[0]
            payload = self.build_step_payload(plan, next_idx)
            payload_sizes.append(len(json.dumps(payload, ensure_ascii=False)))

            try:
                res = step_executor(payload) or {}
            except Exception as exc:
                plan.setdefault("errors", []).append(f"step {next_idx}: {exc}")
                plan["turn_count"] = int(plan.get("turn_count") or 0) + 1
                _atomic_write_json(self.plan_path, plan)
                return {
                    "success": False,
                    "interrupted": True,
                    "error": str(exc),
                    "completed": len(plan["completed_indices"]),
                    "total_steps": len(steps),
                    "payload_sizes": payload_sizes,
                    "plan_path": str(self.plan_path),
                    "plan": plan,
                }

            if res.get("success", True):
                if next_idx not in plan["completed_indices"]:
                    plan["completed_indices"].append(next_idx)
                plan["last_state_summary"] = str(res.get("summary") or f"Completed step {next_idx}")[:300]
                for art in res.get("artifacts") or []:
                    if str(art) not in plan["artifacts"]:
                        plan["artifacts"].append(str(art))
            else:
                plan.setdefault("errors", []).append(f"step {next_idx}: {res.get('error', 'failed')}")
            plan["turn_count"] = int(plan.get("turn_count") or 0) + 1
            _atomic_write_json(self.plan_path, plan)

        all_done = len(set(plan.get("completed_indices") or [])) >= len(steps)
        return {
            "success": all_done,
            "completed": len(plan.get("completed_indices") or []),
            "total_steps": len(steps),
            "payload_sizes": payload_sizes,
            "plan_path": str(self.plan_path),
            "plan": plan,
        }


def run_checkpoint_loop(
    work_dir: str | Path,
    *,
    goal: str = "",
    steps: Optional[List[str]] = None,
    reference_image: Optional[str] = None,
    viewport_image: Optional[str] = None,
    step_executor: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
    max_iterations: int = 20,
) -> Dict[str, Any]:
    """Run or resume a disk-backed stateless checkpoint loop."""
    worker = CheckpointWorker(
        work_dir,
        goal=goal,
        steps=steps,
        reference_image=reference_image,
        viewport_image=viewport_image,
    )
    if step_executor is None:
        from nexus_brain.llm_router import get_llm_router
        import asyncio

        def _default_exec(payload: Dict[str, Any]) -> Dict[str, Any]:
            prompt = f"Execute next checkpoint step cleanly and summarize state:\n{json.dumps(payload)}"
            res = asyncio.run(get_llm_router().generate([{"role": "user", "content": prompt}], role="planner", max_tokens=512))
            return {"success": True, "summary": str(getattr(res, "content", "") or "ok")[:280]}

        step_executor = _default_exec

    return worker.run(step_executor, max_iterations=max_iterations)
