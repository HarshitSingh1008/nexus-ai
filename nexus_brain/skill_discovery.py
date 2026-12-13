"""
NEXUS AI v4.0 — Automated Skill Discovery & ACE-Style Adaptive Playbook
Merged from OpenUltron (`learning/agents/skill_discovery.py` and `learning/agents/ace_optimizer.py`).

- SkillDiscovery: Mines recurring successful multi-tool sequences from execution traces
  and registers them into SkillCatalog so repetitive workflows become reusable skills.
- AdaptivePlaybook: Maintains lightweight natural-language strategy heuristics with
  helpful/harmful feedback counters in APP_ROOT/learning/playbook.json.
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
    """Mine recurring tool sequences from execution traces into reusable SkillCatalog skills."""

    def __init__(
        self,
        *,
        min_frequency: int = 3,
        min_sequence_length: int = 2,
        max_sequence_length: int = 4,
        min_outcome: float = 0.5,
    ) -> None:
        self._min_freq = min_frequency
        self._min_len = min_sequence_length
        self._max_len = max_sequence_length
        self._min_outcome = min_outcome
        self._discovered: List[DiscoveredSkill] = []

    def analyze_traces(self, traces: List[Any]) -> List[DiscoveredSkill]:
        seq_outcomes: Dict[Tuple[str, ...], List[float]] = defaultdict(list)
        seq_inputs: Dict[Tuple[str, ...], List[str]] = defaultdict(list)

        for trace in traces:
            tools = self._extract_tool_sequence(trace)
            outcome = self._extract_outcome(trace)
            query = self._extract_query(trace)
            if len(tools) < self._min_len:
                continue

            upper = min(self._max_len + 1, len(tools) + 1)
            for length in range(self._min_len, upper):
                for start in range(len(tools) - length + 1):
                    seq = tuple(tools[start : start + length])
                    seq_outcomes[seq].append(outcome)
                    if query and len(seq_inputs[seq]) < 3 and query not in seq_inputs[seq]:
                        seq_inputs[seq].append(query)

        discovered: List[DiscoveredSkill] = []
        for seq, outcomes in seq_outcomes.items():
            freq = len(outcomes)
            avg = sum(outcomes) / len(outcomes) if outcomes else 0.0
            if freq >= self._min_freq and avg >= self._min_outcome:
                name = "auto-" + "-".join(s.replace("_", "-") for s in seq)
                desc = f"Auto-discovered workflow: {' -> '.join(seq)} (seen {freq}x)"
                discovered.append(
                    DiscoveredSkill(
                        name=name,
                        description=desc,
                        tool_sequence=list(seq),
                        frequency=freq,
                        avg_outcome=round(avg, 3),
                        example_inputs=seq_inputs.get(seq, []),
                    )
                )

        discovered.sort(key=lambda s: s.frequency * s.avg_outcome, reverse=True)
        self._discovered = discovered
        return discovered

    def register_discovered(self, catalog: Any = None) -> int:
        """Persist discovered skills into SkillCatalog."""
        if not self._discovered:
            return 0
        if catalog is None:
            from nexus_brain.skill_catalog import get_skill_catalog

            catalog = get_skill_catalog()

        count = 0
        for skill in self._discovered:
            steps = "\n".join(f"{i + 1}. Call `{t}`" for i, t in enumerate(skill.tool_sequence))
            catalog.register(
                name=skill.name,
                description=skill.description,
                instructions=steps,
                tags=["auto-discovered"],
                recommended_tools=skill.tool_sequence,
            )
            count += 1
        return count

    @staticmethod
    def _extract_tool_sequence(trace: Any) -> List[str]:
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

    @staticmethod
    def _extract_outcome(trace: Any) -> float:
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

    @staticmethod
    def _extract_query(trace: Any) -> str:
        if isinstance(trace, dict):
            return str(trace.get("query", "") or "")
        return str(getattr(trace, "query", "") or "")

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

    def record_lesson(self, rule: str, helpful: bool = True, tag: str = "general") -> Dict[str, Any]:
        clean = " ".join((rule or "").split())[:220]
        if not clean:
            return {}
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
