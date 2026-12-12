"""
NEXUS AI v4.0 — Agent Loop Guard
Inspired by OpenJarvis LoopGuard.

Detects and breaks degenerate tool-calling loops:
  1. Identical-call repetition (SHA-256 of tool_name + arguments)
  2. Ping-pong cycling (A-B-A-B or A-B-C-A-B-C)
  3. Per-tool call budget cap
  4. Warn-before-block on first cycle detection
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import hashlib
from typing import Dict, Optional, Set


@dataclass(slots=True)
class LoopGuardConfig:
    enabled: bool = True
    max_identical_calls: int = 3
    ping_pong_window: int = 6
    per_tool_budget: int = 12
    warn_before_block: bool = True


@dataclass(slots=True)
class LoopVerdict:
    blocked: bool = False
    warned: bool = False
    reason: str = ""
    _warn_key: str = field(default="", repr=False, compare=False)


class LoopGuard:
    """Tracks tool calls within a single agent run to prevent infinite loops."""

    def __init__(self, config: Optional[LoopGuardConfig] = None) -> None:
        self._config = config or LoopGuardConfig()
        self._call_counts: Dict[str, int] = {}
        self._per_tool_counts: Dict[str, int] = {}
        self._tool_seq: deque[str] = deque(maxlen=self._config.ping_pong_window * 2)
        self._warned_keys: Set[str] = set()

    def check_call(self, tool_name: str, arguments: str = "") -> LoopVerdict:
        if not self._config.enabled:
            return LoopVerdict()

        call_hash = hashlib.sha256(f"{tool_name}:{arguments}".encode("utf-8", errors="ignore")).hexdigest()[:16]
        self._call_counts[call_hash] = self._call_counts.get(call_hash, 0) + 1
        if self._call_counts[call_hash] > self._config.max_identical_calls:
            verdict = LoopVerdict(
                blocked=True,
                reason=(
                    f"Identical call to '{tool_name}' repeated "
                    f"{self._call_counts[call_hash]} times (max {self._config.max_identical_calls}). "
                    f"Try a different tool or parameters."
                ),
                _warn_key=f"identical:{call_hash}",
            )
            return self._apply_warn_policy(verdict)

        self._per_tool_counts[tool_name] = self._per_tool_counts.get(tool_name, 0) + 1
        if self._per_tool_counts[tool_name] > self._config.per_tool_budget:
            verdict = LoopVerdict(
                blocked=True,
                reason=f"Tool '{tool_name}' exceeded per-run budget ({self._config.per_tool_budget}).",
                _warn_key=f"budget:{tool_name}",
            )
            return self._apply_warn_policy(verdict)

        self._tool_seq.append(tool_name)
        cycle_len = self._detect_ping_pong()
        if cycle_len:
            verdict = LoopVerdict(
                blocked=True,
                reason=f"Detected ping-pong tool loop of cycle length {cycle_len} ending at '{tool_name}'.",
                _warn_key=f"pingpong:{cycle_len}:{tool_name}",
            )
            return self._apply_warn_policy(verdict)

        return LoopVerdict()

    def _apply_warn_policy(self, verdict: LoopVerdict) -> LoopVerdict:
        if verdict.blocked and self._config.warn_before_block:
            key = verdict._warn_key or verdict.reason
            if key not in self._warned_keys:
                self._warned_keys.add(key)
                return LoopVerdict(blocked=False, warned=True, reason=verdict.reason)
        return verdict

    def _detect_ping_pong(self) -> int:
        seq = list(self._tool_seq)
        n = len(seq)
        for k in (2, 3):
            if n >= k * 2:
                tail = seq[-k:]
                prev = seq[-2 * k : -k]
                if tail == prev and len(set(tail)) > 1:
                    return k
        return 0
