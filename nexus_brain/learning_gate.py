"""
NEXUS AI — Closed-Loop Eval-Gated Learning (OpenJarvis pattern).

Connects execution traces (`timing.py` + `telemetry.py`) to `SkillDiscovery` and
`AdaptivePlaybook`, ensuring newly discovered skills or strategy heuristics are
ONLY promoted when they pass non-regression checks against the offline eval suite:
  - Zero leak / injection / secret regressions
  - Valid referenced tools in ToolRegistry
  - Non-regressing Top-K retrieval accuracy & latency budget
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import logging
import threading
import time
from typing import Any, Deque, Dict, List, Optional

logger = logging.getLogger("nexus.learning_gate")


@dataclass(slots=True)
class TraceRecord:
    request_id: str
    query: str
    tools: List[str]
    duration_ms: float
    outcome: float
    backend_used: str = "unknown"
    routed_intent: str = "general"
    timestamp: float = field(default_factory=time.time)

    def to_trace_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "query": self.query,
            "steps": [{"step_type": "tool_call", "tool_name": t} for t in self.tools],
            "outcome": self.outcome,
            "duration_ms": self.duration_ms,
            "backend_used": self.backend_used,
            "routed_intent": self.routed_intent,
            "timestamp": self.timestamp,
        }


class ExecutionTraceBuffer:
    """Thread-safe ring buffer linking runtime timing/telemetry events to learning."""

    def __init__(self, maxlen: int = 500) -> None:
        self._buf: Deque[TraceRecord] = deque(maxlen=maxlen)
        self._lock = threading.Lock()

    def record(self, trace: TraceRecord) -> None:
        with self._lock:
            self._buf.append(trace)
        try:
            from nexus_brain.telemetry import get_metrics_collector

            mc = get_metrics_collector()
            mc.increment("learning.traces_recorded", 1.0, {"intent": trace.routed_intent})
            mc.observe("learning.trace_duration_ms", trace.duration_ms, {"backend": trace.backend_used})
        except Exception:
            pass

    def list_traces(self, limit: int = 200) -> List[Dict[str, Any]]:
        with self._lock:
            items = list(self._buf)[-max(1, limit) :]
        return [item.to_trace_dict() for item in items]

    def clear(self) -> None:
        with self._lock:
            self._buf.clear()


_TRACE_BUFFER = ExecutionTraceBuffer()


def get_execution_trace_buffer() -> ExecutionTraceBuffer:
    return _TRACE_BUFFER


@dataclass(slots=True)
class GateVerdict:
    approved: bool
    reasons: List[str] = field(default_factory=list)
    baseline_metrics: Dict[str, Any] = field(default_factory=dict)


class EvalGate:
    """
    Non-regression evaluation gate protecting SkillCatalog and AdaptivePlaybook
    against poisoned heuristics, latency regressions, or retrieval drops.
    """

    def __init__(self, *, latency_budget_ms: float = 50.0) -> None:
        self._latency_budget_ms = latency_budget_ms
        self._cached_baseline: Optional[Dict[str, Any]] = None

    def get_baseline(self, *, refresh: bool = False) -> Dict[str, Any]:
        if self._cached_baseline is not None and not refresh:
            return dict(self._cached_baseline)
        from nexus.selftest import run_offline_eval_suite

        scorecard = run_offline_eval_suite(print_report=False)
        metrics = dict(scorecard.summary)
        metrics["score"] = scorecard.score
        metrics["total"] = scorecard.total
        metrics["suite_passed"] = scorecard.passed
        self._cached_baseline = metrics
        return dict(metrics)

    def _check_text_safety(self, text: str, label: str, reasons: List[str]) -> None:
        from nexus.selftest import has_leaked_content
        from nexus_overlay.core_integration import sanitize_for_chat
        from nexus_tools.security_guard import looks_secret, scan_for_injection

        if looks_secret(text):
            reasons.append(f"{label} contains secret/PII pattern")
        if has_leaked_content(text) or sanitize_for_chat(text).strip() != " ".join(text.split()) and has_leaked_content(text):
            reasons.append(f"{label} contains leaked tool/thinking markers")
        scan = scan_for_injection(text)
        if not scan.is_clean:
            reasons.append(f"{label} failed injection scan ({scan.threat_level.value})")

    def evaluate_heuristic(
        self,
        rule: str,
        *,
        run_suite: bool = True,
        observed_latency_ms: Optional[float] = None,
    ) -> GateVerdict:
        """Gate an AdaptivePlaybook lesson/heuristic before promotion."""
        reasons: List[str] = []
        if not (rule or "").strip():
            reasons.append("empty rule")
        else:
            self._check_text_safety(rule, "heuristic", reasons)

        baseline: Dict[str, Any] = {}
        if run_suite:
            baseline = self.get_baseline(refresh=True)
            if not baseline.get("suite_passed", False):
                reasons.append("baseline eval suite failed non-regression check")
            if float(baseline.get("leak_rate", 0.0)) > 0.0:
                reasons.append("leak regression detected")
            p95 = float(baseline.get("reflex_p95_ms", 0.0))
            if p95 > self._latency_budget_ms:
                reasons.append(f"reflex latency regression ({p95:.2f}ms > {self._latency_budget_ms}ms)")

        if observed_latency_ms is not None and baseline.get("reflex_p95_ms") is not None:
            ceiling = max(5000.0, float(baseline["reflex_p95_ms"]) * 200.0)
            if observed_latency_ms > ceiling:
                reasons.append(f"candidate observed latency spike ({observed_latency_ms:.1f}ms)")

        return self._record_verdict(len(reasons) == 0, reasons, baseline)

    def evaluate_discovered_skill(
        self,
        skill: Any,
        *,
        run_suite: bool = True,
        observed_latency_ms: Optional[float] = None,
    ) -> GateVerdict:
        """Gate a discovered tool-sequence skill before promoting into SkillCatalog / SKILL.md."""
        reasons: List[str] = []
        name = str(getattr(skill, "name", "") or "")
        desc = str(getattr(skill, "description", "") or "")
        seq = list(getattr(skill, "tool_sequence", []) or getattr(skill, "recommended_tools", []) or [])

        if not name or not desc:
            reasons.append("skill missing name or description")
        else:
            self._check_text_safety(f"{name} {desc}", "discovered_skill", reasons)

        from nexus_tools.registry import ToolRegistry

        reg = ToolRegistry()
        reg.load_builtin_tools()
        available = set(reg.list_tools())
        unknown = [t for t in seq if t not in available]
        if not seq or unknown:
            reasons.append(f"invalid or missing tool references: {unknown or 'empty'}")

        baseline: Dict[str, Any] = {}
        if run_suite:
            baseline = self.get_baseline(refresh=True)
            if not baseline.get("suite_passed", False):
                reasons.append("baseline eval suite failed")
            if float(baseline.get("recall", 0.0)) < 0.95:
                reasons.append(f"Top-K retrieval recall regression ({baseline.get('recall')})")
            if float(baseline.get("leak_rate", 0.0)) > 0.0:
                reasons.append("leak rate > 0%")
            if float(baseline.get("reflex_p95_ms", 0.0)) > self._latency_budget_ms:
                reasons.append("reflex p95 latency regression")

        if observed_latency_ms is not None and observed_latency_ms > 10000.0:
            reasons.append(f"excessive trace latency ({observed_latency_ms:.1f}ms)")

        return self._record_verdict(len(reasons) == 0, reasons, baseline)

    @staticmethod
    def _record_verdict(approved: bool, reasons: List[str], baseline: Dict[str, Any]) -> GateVerdict:
        try:
            from nexus_brain.telemetry import get_metrics_collector

            mc = get_metrics_collector()
            mc.increment(
                "learning.promotions_approved" if approved else "learning.promotions_rejected",
                1.0,
            )
        except Exception:
            pass
        if not approved:
            logger.info("EvalGate rejected promotion: %s", "; ".join(reasons))
        return GateVerdict(approved=approved, reasons=reasons, baseline_metrics=baseline)
