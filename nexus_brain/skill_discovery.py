"""
NEXUS AI — Automated Skill Discovery & ACE-Style Adaptive Playbook
Delegates trace mining and canonical SKILL.md registration to unified SkillEngine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_brain.skill_engine import SkillEngine, SkillSpec, get_skill_engine
from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.skill_discovery")


@dataclass(slots=True)
class DiscoveredSkill:
    name: str
    description: str
    tool_sequence: List[str]
    frequency: int
    avg_outcome: float
    example_inputs: List[str] = field(default_factory=list)


class SkillDiscovery:
    """Mine recurring tool sequences from execution traces into unified SkillEngine SKILL.md skills."""

    def __init__(
        self,
        *,
        min_frequency: int = 3,
        min_sequence_length: int = 2,
        max_sequence_length: int = 4,
        min_outcome: float = 0.5,
        engine: Optional[SkillEngine] = None,
    ) -> None:
        self._min_freq = min_frequency
        self._min_len = min_sequence_length
        self._max_len = max_sequence_length
        self._min_outcome = min_outcome
        self._engine = engine or get_skill_engine()
        self._discovered: List[DiscoveredSkill] = []

    def analyze_traces(self, traces: List[Any]) -> List[DiscoveredSkill]:
        mined = self._engine.mine_traces(
            traces,
            min_frequency=self._min_freq,
            min_sequence_length=self._min_len,
            max_sequence_length=self._max_len,
            min_outcome=self._min_outcome,
            auto_register=False,
        )
        self._discovered = [
            DiscoveredSkill(
                name=spec.name,
                description=spec.description,
                tool_sequence=list(spec.recommended_tools),
                frequency=freq,
                avg_outcome=avg,
                example_inputs=list(spec.metadata.get("examples", [])),
            )
            for spec, freq, avg in mined
        ]
        return list(self._discovered)

    def analyze_from_runtime_traces(self, limit: int = 200) -> List[DiscoveredSkill]:
        """Collect execution traces from TimingTracer/MetricsCollector buffer and mine skills."""
        from nexus_brain.learning_gate import get_execution_trace_buffer

        traces = get_execution_trace_buffer().list_traces(limit=limit)
        return self.analyze_traces(traces)

    def register_discovered(
        self,
        catalog: Any = None,
        *,
        run_eval_suite: bool = False,
        enforce_eval_gate: bool = True,
    ) -> int:
        """
        Persist discovered skills as canonical SKILL.md artifacts ONLY after passing
        closed-loop `EvalGate` checks (no secret/leak/injection/tool regressions).
        """
        if not self._discovered:
            return 0

        gate = None
        if enforce_eval_gate:
            from nexus_brain.learning_gate import EvalGate

            gate = EvalGate()

        count = 0
        for skill in self._discovered:
            if gate is not None:
                verdict = gate.evaluate_discovered_skill(skill, run_suite=run_eval_suite)
                if not verdict.approved:
                    logger.warning(
                        "Rejected discovered skill '%s': %s",
                        skill.name,
                        "; ".join(verdict.reasons),
                    )
                    continue

            steps_md = "\n".join(
                f"{i + 1}. Call `{t}`" for i, t in enumerate(skill.tool_sequence)
            )
            if catalog is not None:
                catalog.register(
                    name=skill.name,
                    description=skill.description,
                    instructions=steps_md,
                    tags=["auto-discovered"],
                    recommended_tools=skill.tool_sequence,
                )
            else:
                self._engine.register(
                    SkillSpec(
                        name=skill.name,
                        description=skill.description,
                        instructions=steps_md,
                        kind="discovered",
                        tags=["auto-discovered"],
                        recommended_tools=list(skill.tool_sequence),
                    ),
                    persist=True,
                )
            count += 1
        return count

    def discover_and_promote(
        self,
        catalog: Any = None,
        *,
        traces: Optional[List[Any]] = None,
        run_eval_suite: bool = True,
    ) -> Dict[str, Any]:
        """Closed-loop trace discovery -> EvalGate non-regression check -> promotion."""
        source_traces = traces if traces is not None else self._runtime_traces()
        candidates = self.analyze_traces(source_traces)
        promoted = self.register_discovered(
            catalog=catalog,
            run_eval_suite=run_eval_suite,
            enforce_eval_gate=True,
        )
        return {
            "traces_analyzed": len(source_traces),
            "candidates_found": len(candidates),
            "promoted": promoted,
            "rejected": len(candidates) - promoted,
        }

    @staticmethod
    def _runtime_traces(limit: int = 200) -> List[Dict[str, Any]]:
        from nexus_brain.learning_gate import get_execution_trace_buffer

        return get_execution_trace_buffer().list_traces(limit=limit)

    @property
    def discovered_skills(self) -> List[DiscoveredSkill]:
        return list(self._discovered)


class AdaptivePlaybook:
    """
    Lightweight ACE-style strategy playbook tracking what worked vs failed across runs.
    """

    def __init__(self, path: Optional[Path] = None) -> None:
        self._path = Path(path) if path else (APP_ROOT / "learning" / "playbook.json")
        self._entries: List[Dict[str, Any]] = self._load()

    def _load(self) -> List[Dict[str, Any]]:
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return []

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._entries[-100:], indent=2), encoding="utf-8")

    def record_lesson(
        self,
        rule: str,
        helpful: bool = True,
        tag: str = "general",
        *,
        run_eval_suite: bool = False,
        enforce_eval_gate: bool = True,
    ) -> Dict[str, Any]:
        clean = " ".join((rule or "").split())[:220]
        if not clean:
            return {}
        if enforce_eval_gate:
            from nexus_brain.learning_gate import EvalGate

            verdict = EvalGate().evaluate_heuristic(clean, run_suite=run_eval_suite)
            if not verdict.approved:
                logger.warning("EvalGate blocked playbook heuristic promotion: %s", "; ".join(verdict.reasons))
                return {"rejected": True, "reasons": verdict.reasons}

        for entry in self._entries:
            if entry.get("rule", "").lower() == clean.lower():
                if helpful:
                    entry["helpful"] = int(entry.get("helpful", 0)) + 1
                else:
                    entry["harmful"] = int(entry.get("harmful", 0)) + 1
                self._save()
                return entry
        entry = {
            "id": f"str-{len(self._entries) + 1:05d}",
            "rule": clean,
            "tag": tag,
            "helpful": 1 if helpful else 0,
            "harmful": 0 if helpful else 1,
        }
        self._entries.append(entry)
        self._save()
        return entry

    def promote_lesson(self, rule: str, helpful: bool = True, tag: str = "general") -> Dict[str, Any]:
        """Promote a new heuristic ONLY after full offline eval-suite non-regression passes."""
        return self.record_lesson(
            rule,
            helpful=helpful,
            tag=tag,
            run_eval_suite=True,
            enforce_eval_gate=True,
        )

    def top_lessons(self, limit: int = 5) -> List[str]:
        ranked = sorted(
            self._entries,
            key=lambda e: int(e.get("helpful", 0)) - int(e.get("harmful", 0)),
            reverse=True,
        )
        out: List[str] = []
        for e in ranked[:limit]:
            net = int(e.get("helpful", 0)) - int(e.get("harmful", 0))
            if net >= 0 and e.get("rule"):
                out.append(f"[{e['id']}] helpful={e.get('helpful', 0)} :: {e['rule']}")
        return out
