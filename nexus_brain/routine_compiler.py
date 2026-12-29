"""Self-Healing Routine Compiler & 0-LLM Runner."""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nexus.routine_compiler")

_PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")


@dataclass
class RoutineSpec:
    routine_id: str
    name: str
    steps: List[Dict[str, Any]]
    description: str = ""
    trigger_phrases: List[str] = field(default_factory=list)
    params_schema: Dict[str, Any] = field(default_factory=dict)
    version: int = 1
    run_count: int = 0
    heal_count: int = 0
    last_run_ms: float = 0.0


def _extract_placeholders(obj: Any) -> List[str]:
    found: List[str] = []
    if isinstance(obj, str):
        for m in _PLACEHOLDER_RE.finditer(obj):
            if m.group(1) not in found:
                found.append(m.group(1))
    elif isinstance(obj, dict):
        for v in obj.values():
            for p in _extract_placeholders(v):
                if p not in found:
                    found.append(p)
    elif isinstance(obj, list):
        for item in obj:
            for p in _extract_placeholders(item):
                if p not in found:
                    found.append(p)
    return found


def _render_placeholders(obj: Any, params: Dict[str, Any]) -> Any:
    if isinstance(obj, str):
        def _repl(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in params:
                raise KeyError(key)
            return str(params[key])

        return _PLACEHOLDER_RE.sub(_repl, obj)
    if isinstance(obj, dict):
        return {k: _render_placeholders(v, params) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_render_placeholders(v, params) for v in obj]
    return obj


def _apply_param_hints(obj: Any, hints: Dict[str, str]) -> Any:
    if isinstance(obj, str):
        out = obj
        for param_name, literal in hints.items():
            if literal and str(literal) in out:
                out = out.replace(str(literal), f"{{{{{param_name}}}}}")
        return out
    if isinstance(obj, dict):
        return {k: _apply_param_hints(v, hints) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_apply_param_hints(v, hints) for v in obj]
    return obj


class RoutineCompiler:
    """Compiles completed task steps or explicit step lists into 0-LLM SQLite routines."""

    def __init__(self, memory_store: Any = None, llm_router: Any = None) -> None:
        self._memory = memory_store
        self._router = llm_router

    def _get_memory(self):
        if self._memory is None:
            from nexus_memory.memory_store import get_memory_store
            self._memory = get_memory_store()
        return self._memory

    def _get_router(self):
        if self._router is None:
            from nexus_brain.llm_router import get_llm_router
            self._router = get_llm_router()
        return self._router

    def compile_from_steps(
        self,
        name: str,
        steps: List[Dict[str, Any]],
        *,
        description: str = "",
        trigger_phrases: Optional[List[str]] = None,
        param_hints: Optional[Dict[str, str]] = None,
    ) -> RoutineSpec:
        normalized: List[Dict[str, Any]] = []
        hints = param_hints or {}
        for idx, raw in enumerate(steps):
            if not isinstance(raw, dict) or not raw.get("tool"):
                continue
            args = _apply_param_hints(dict(raw.get("args") or {}), hints)
            step: Dict[str, Any] = {
                "step_id": str(raw.get("step_id") or f"s{idx+1}"),
                "tier": int(raw.get("tier", 0)),
                "tool": str(raw["tool"]),
                "args": args,
            }
            if raw.get("watch"):
                step["watch"] = dict(raw["watch"])
            if raw.get("expect"):
                step["expect"] = dict(raw["expect"])
            normalized.append(step)

        if not normalized:
            raise ValueError("Cannot compile routine with zero valid steps")

        placeholders = _extract_placeholders(normalized)
        params_schema = {p: {"type": "string", "required": True} for p in placeholders}
        rid = f"rt_{uuid.uuid4().hex[:12]}"
        row = self._get_memory().save_routine(
            routine_id=rid,
            name=name,
            description=description,
            trigger_phrases=trigger_phrases or [],
            params_schema=params_schema,
            steps=normalized,
        )
        return RoutineSpec(
            routine_id=row["routine_id"],
            name=row["name"],
            steps=json.loads(row["steps_json"]),
            description=row.get("description", ""),
            trigger_phrases=json.loads(row.get("trigger_phrases_json", "[]")),
            params_schema=json.loads(row.get("params_schema_json", "{}")),
            version=int(row.get("version", 1)),
            run_count=int(row.get("run_count", 0)),
            heal_count=int(row.get("heal_count", 0)),
            last_run_ms=float(row.get("last_run_ms", 0.0)),
        )

    def compile_from_task(
        self,
        task_id: str,
        name: str,
        *,
        description: str = "",
        trigger_phrases: Optional[List[str]] = None,
        param_hints: Optional[Dict[str, str]] = None,
    ) -> RoutineSpec:
        mem = self._get_memory()
        raw_steps = mem.get_task_steps(task_id)
        extracted: List[Dict[str, Any]] = []
        for idx, row in enumerate(raw_steps):
            if str(row.get("status") or "").lower() not in ("completed", "done", "success"):
                continue
            try:
                out = json.loads(row.get("output_json") or "{}")
            except Exception:
                out = {}
            tool = out.get("tool")
            if not tool or str(tool).startswith("milestone:"):
                continue
            extracted.append({
                "step_id": row.get("step_id") or f"s{idx+1}",
                "tier": int(out.get("tier", 0)),
                "tool": str(tool),
                "args": dict(out.get("args") or {}),
            })
        if not extracted:
            raise ValueError(f"No completed tool steps found for task_id '{task_id}'")
        return self.compile_from_steps(
            name,
            extracted,
            description=description,
            trigger_phrases=trigger_phrases,
            param_hints=param_hints,
        )


class RoutineRunner:
    """Executes compiled routines with 0 LLM calls and single-step self-healing on drift."""

    def __init__(
        self,
        memory_store: Any = None,
        tool_registry: Any = None,
        llm_router: Any = None,
        registry: Any = None,
    ) -> None:
        self._memory = memory_store
        self._registry = registry if registry is not None else tool_registry
        self._router = llm_router

    def _get_memory(self):
        if self._memory is None:
            from nexus_memory.memory_store import get_memory_store
            self._memory = get_memory_store()
        return self._memory

    def _get_registry(self):
        if self._registry is None:
            from nexus_tools.registry import get_tool_registry
            self._registry = get_tool_registry()
        return self._registry

    def _get_router(self):
        if self._router is None:
            from nexus_brain.llm_router import get_llm_router
            self._router = get_llm_router()
        return self._router

    @staticmethod
    def _parse_tool_output(raw: Any) -> Dict[str, Any]:
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        return {"success": True, "verified": True, "raw": str(raw)}

    @staticmethod
    def _check_expect(expect: Optional[Dict[str, Any]], parsed: Dict[str, Any]) -> bool:
        if not expect:
            return True
        post = parsed.get("post_state") or {}
        for k, v in expect.items():
            if post.get(k) != v and parsed.get(k) != v:
                return False
        return True

    async def _heal_single_step(
        self,
        step: Dict[str, Any],
        error_msg: str,
    ) -> Optional[Dict[str, Any]]:
        router = self._get_router()
        role = "vision" if int(step.get("tier", 0)) >= 2 else "executor"
        prompt = (
            "Repair ONLY this single failed routine step. Return ONLY one JSON object "
            '{"tool": "<canonical_tool>", "args": {...}}.\n'
            f"Failed step: {json.dumps(step, ensure_ascii=False)}\n"
            f"Error: {error_msg[:600]}"
        )
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": "You repair a single failed desktop automation step. Output JSON only."},
                {"role": "user", "content": prompt},
            ],
            role=role,  # type: ignore[arg-type]
            temperature=0.0,
            max_tokens=300,
        )
        if not resp.success or not resp.content:
            return None
        text = resp.content.strip()
        i, j = text.find("{"), text.rfind("}")
        if i == -1 or j <= i:
            return None
        try:
            repaired = json.loads(text[i : j + 1])
        except Exception:
            return None
        if not isinstance(repaired, dict) or not repaired.get("tool"):
            return None
        return {
            "step_id": step.get("step_id", "s1"),
            "tier": int(step.get("tier", 0)),
            "tool": str(repaired["tool"]),
            "args": dict(repaired.get("args") or {}),
            **({"expect": step["expect"]} if step.get("expect") else {}),
        }

    async def run_routine(
        self,
        name: str,
        params: Optional[Dict[str, Any]] = None,
        *,
        auto_heal: bool = True,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        mem = self._get_memory()
        row = mem.get_routine(name)
        if not row:
            return {"success": False, "error": f"Routine '{name}' not found", "llm_calls": 0}

        steps: List[Dict[str, Any]] = json.loads(row["steps_json"])
        provided = params or {}
        try:
            rendered_steps = _render_placeholders(steps, provided)
        except KeyError as missing:
            return {
                "success": False,
                "error": f"Missing required routine parameter: {missing.args[0]}",
                "llm_calls": 0,
            }

        registry = self._get_registry()
        from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks

        clocks = get_six_clocks()
        results: List[Dict[str, Any]] = []
        llm_calls = 0
        healed = False
        cur_version = int(row.get("version", 1))
        cur_heal_count = int(row.get("heal_count", 0))

        for idx, step in enumerate(rendered_steps):
            tool_name = str(step["tool"])
            tool_args = dict(step.get("args") or {})
            is_ui = int(step.get("tier", 0)) >= 2
            if step.get("watch"):
                try:
                    import nexus_brain.watchers as watchers
                    watch_name = str(step["watch"].get("name") or step["watch"].get("type") or "")
                    watch_method = getattr(watchers, f"watch_{watch_name}", None)
                    if watch_method is not None:
                        await watch_method(**dict(step["watch"].get("args") or {}))
                except Exception as exc:
                    return {"success": False, "failed_step": idx, "error": f"Watch failed: {exc}", "llm_calls": llm_calls}
            s0 = time.perf_counter()
            raw = await registry.execute(tool_name, tool_args, is_ui=is_ui)
            dispatch_ms = (time.perf_counter() - s0) * 1000.0
            parsed = self._parse_tool_output(raw)
            step_ok = bool(parsed.get("success", True)) and parsed.get("verified", True) is not False and self._check_expect(step.get("expect"), parsed)

            if not step_ok:
                # Never auto-heal user abort / yield / approval gates
                if parsed.get("aborted") or parsed.get("yielded_to_user") or parsed.get("requires_approval"):
                    return {
                        "success": False,
                        "failed_step": idx,
                        "error": parsed.get("error") or "Halted by safety/approval gate",
                        "results": results,
                        "llm_calls": llm_calls,
                    }
                if not auto_heal:
                    return {
                        "success": False,
                        "failed_step": idx,
                        "error": parsed.get("error") or "Step failed",
                        "results": results,
                        "llm_calls": llm_calls,
                    }

                # De-optimize ONLY Step k
                inf0 = time.perf_counter()
                repaired = await self._heal_single_step(steps[idx], str(parsed.get("error") or "Step failed"))
                inf_ms = (time.perf_counter() - inf0) * 1000.0
                llm_calls += 1
                if not repaired:
                    return {
                        "success": False,
                        "failed_step": idx,
                        "error": parsed.get("error") or "Self-healing failed",
                        "results": results,
                        "llm_calls": llm_calls,
                    }

                r_args = _render_placeholders(repaired["args"], provided)
                s1 = time.perf_counter()
                raw2 = await registry.execute(repaired["tool"], r_args, is_ui=is_ui)
                disp2_ms = (time.perf_counter() - s1) * 1000.0
                parsed2 = self._parse_tool_output(raw2)
                ok2 = bool(parsed2.get("success", True)) and parsed2.get("verified", True) is not False and self._check_expect(repaired.get("expect"), parsed2)
                clocks.record(
                    ActionClockRecord(
                        tool=repaired["tool"],
                        action="routine_heal",
                        tier=int(repaired.get("tier", 0)),
                        provider_slot="hydra_heal",
                        inference_ms=round(inf_ms, 3),
                        dispatch_ms=round(disp2_ms, 3),
                        verified=ok2,
                        success=ok2,
                        zero_llm=False,
                        task_id=row["routine_id"],
                    )
                )
                if not ok2:
                    return {
                        "success": False,
                        "failed_step": idx,
                        "error": parsed2.get("error") or "Repaired step failed",
                        "results": results,
                        "llm_calls": llm_calls,
                    }

                # Persist repaired Step k into SQLite routines (version += 1, heal_count += 1)
                steps[idx] = repaired
                healed = True
                cur_version += 1
                cur_heal_count += 1
                mem.save_routine(
                    routine_id=row["routine_id"],
                    name=name,
                    description=row.get("description", ""),
                    trigger_phrases=json.loads(row.get("trigger_phrases_json", "[]")),
                    params_schema=json.loads(row.get("params_schema_json", "{}")),
                    steps=steps,
                    version=cur_version,
                    heal_count=cur_heal_count,
                )
                results.append({"step": idx, "tool": repaired["tool"], "healed": True, "result": parsed2})
                continue

            clocks.record(
                ActionClockRecord(
                    tool=tool_name,
                    action="routine_step",
                    tier=int(step.get("tier", 0)),
                    provider_slot="routine_0llm",
                    inference_ms=0.0,
                    dispatch_ms=round(dispatch_ms, 3),
                    verified=True,
                    success=True,
                    zero_llm=True,
                    task_id=row["routine_id"],
                )
            )
            results.append({"step": idx, "tool": tool_name, "healed": False, "result": parsed})

        total_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        mem.record_routine_run(name, total_ms, healed=False)
        updated = mem.get_routine(name) or row
        return {
            "success": True,
            "routine": name,
            "version": int(updated.get("version", 1)),
            "heal_count": int(updated.get("heal_count", 0)),
            "healed": healed,
            "llm_calls": llm_calls,
            "duration_ms": total_ms,
            "steps_executed": len(results),
            "results": results,
        }


def maybe_compile_from_turn(
    user_prompt: str,
    tool_history: List[Dict[str, Any]],
    *,
    memory_store: Any = None,
) -> Optional[RoutineSpec]:
    """Learn-Once helper: compile a >=2 step verified turn when user asks to save/remember it as a routine."""
    m = re.search(r"(?:save|remember)\s+(?:that|this)(?:\s+as)?\s+routine\s+([a-zA-Z0-9_\-\s]{2,48})", str(user_prompt or ""), re.IGNORECASE)
    if not m:
        return None
    steps = [
        {"tool": str(h.get("tool")), "args": dict(h.get("args") or {})}
        for h in (tool_history or [])
        if h.get("tool") and h.get("status", "success") == "success"
    ]
    if len(steps) < 2:
        return None
    return RoutineCompiler(memory_store=memory_store).compile_from_steps(m.group(1).strip(), steps)
