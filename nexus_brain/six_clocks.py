"""Six Clocks Action Telemetry & Replay (observation, transport, inference, dispatch, app_response, feedback)."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_config.settings import APP_ROOT


@dataclass
class ActionClockRecord:
    tool: str
    action: str = ""
    tier: int = 0
    provider_slot: str = "local"
    observation_ms: float = 0.0
    transport_ms: float = 0.0
    inference_ms: float = 0.0
    dispatch_ms: float = 0.0
    app_response_ms: float = 0.0
    feedback_ms: float = 0.0
    total_ms: float = 0.0
    verified: bool = True
    success: bool = True
    zero_llm: bool = False
    task_id: str = ""
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 3)


class SixClocksTracker:
    """Thread-safe append-only JSONL Six Clocks telemetry writer with size rotation."""

    def __init__(
        self,
        log_path: Optional[Path] = None,
        *,
        max_bytes: int = 5 * 1024 * 1024,
    ) -> None:
        self._path = Path(log_path) if log_path else (APP_ROOT / "logs" / "six_clocks.jsonl")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._max_bytes = max(1024, int(max_bytes))
        self._lock = threading.Lock()

    def _rotate_if_needed(self) -> None:
        try:
            if self._path.exists() and self._path.stat().st_size >= self._max_bytes:
                backup = Path(str(self._path) + ".1")
                if backup.exists():
                    backup.unlink()
                self._path.replace(backup)
        except OSError:
            pass

    def record(self, rec: ActionClockRecord) -> None:
        if rec.total_ms <= 0.0:
            rec.total_ms = round(
                rec.observation_ms
                + rec.transport_ms
                + rec.inference_ms
                + rec.dispatch_ms
                + rec.app_response_ms
                + rec.feedback_ms,
                3,
            )
        line = json.dumps(rec.to_dict(), ensure_ascii=False) + "\n"
        with self._lock:
            self._rotate_if_needed()
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(line)

    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            if not self._path.exists():
                return []
            try:
                lines = self._path.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                return []
        out: List[Dict[str, Any]] = []
        for raw in lines[-max(1, int(limit)) :]:
            raw = raw.strip()
            if not raw:
                continue
            try:
                out.append(json.loads(raw))
            except json.JSONDecodeError:
                continue
        return out

    def summarize(self, limit: int = 100) -> Dict[str, Any]:
        rows = self.get_recent(limit=limit)
        if not rows:
            return {
                "count": 0,
                "zero_llm_ratio": 0.0,
                "verified_ratio": 0.0,
                "clocks": {},
            }

        clock_names = (
            "observation_ms",
            "transport_ms",
            "inference_ms",
            "dispatch_ms",
            "app_response_ms",
            "feedback_ms",
            "total_ms",
        )
        clocks: Dict[str, Dict[str, float]] = {}
        for cname in clock_names:
            vals = sorted(float(r.get(cname, 0.0) or 0.0) for r in rows)
            clocks[cname] = {
                "avg": round(sum(vals) / len(vals), 3),
                "p50": _percentile(vals, 50),
                "p95": _percentile(vals, 95),
            }

        zero_cnt = sum(1 for r in rows if r.get("zero_llm"))
        ver_cnt = sum(1 for r in rows if r.get("verified"))
        return {
            "count": len(rows),
            "zero_llm_ratio": round(zero_cnt / len(rows), 3),
            "verified_ratio": round(ver_cnt / len(rows), 3),
            "clocks": clocks,
        }


_TRACKER: Optional[SixClocksTracker] = None


def get_six_clocks() -> SixClocksTracker:
    global _TRACKER
    if _TRACKER is None:
        _TRACKER = SixClocksTracker()
    return _TRACKER
