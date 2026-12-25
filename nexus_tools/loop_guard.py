"""Duplicate-Failure Loop Breaker for NEXUS AI tool execution."""

from __future__ import annotations

import json
import threading
from typing import Any, Dict, Optional, Tuple


class DuplicateFailureLoopGuard:
    """Blocks consecutive identical failed/unverified tool calls within a turn."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_failed_fp: Optional[Tuple[str, str, str]] = None
        self._last_validation_error: str = ""

    def reset_turn(self) -> None:
        """Reset failure memory on a new user turn."""
        with self._lock:
            self._last_failed_fp = None
            self._last_validation_error = ""

    @staticmethod
    def compute_fingerprint(tool_name: str, tool_input: Dict[str, Any]) -> Tuple[str, str, str]:
        """Compute normalized (tool, action, target_or_24px_bucket) fingerprint."""
        name = str(tool_name or "").strip().lower()
        action = str(tool_input.get("action") or tool_input.get("operation") or "").strip().lower()

        if tool_input.get("mark_id") is not None:
            target_key = f"mark:{tool_input['mark_id']}"
        elif any(tool_input.get(k) for k in ("target", "window_title", "app", "path", "url", "command")):
            val = next(str(tool_input[k]).strip().lower() for k in ("target", "window_title", "app", "path", "url", "command") if tool_input.get(k))
            target_key = f"target:{val}"
        elif tool_input.get("x") is not None and tool_input.get("y") is not None:
            try:
                bx = int(float(tool_input["x"])) // 24
                by = int(float(tool_input["y"])) // 24
                cs = str(tool_input.get("coord_space") or "pixels").strip().lower()
                target_key = f"xy:{bx}:{by}:{cs}"
            except Exception:
                target_key = f"xy:{tool_input.get('x')}:{tool_input.get('y')}"
        else:
            target_key = ""
        return (name, action, target_key)

    def check_before_execute(self, tool_name: str, tool_input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Return a loop_blocked payload if this exact fingerprint just failed."""
        fp = self.compute_fingerprint(tool_name, tool_input)
        with self._lock:
            if self._last_failed_fp is not None and fp == self._last_failed_fp:
                if self._last_validation_error:
                    return {
                        "success": False,
                        "loop_blocked": True,
                        "verified": False,
                        "unverified_claim_guard": True,
                        "error": (
                            f"Blocked repeated click: the page rejected this with '{self._last_validation_error}'. "
                            "Read the error, fix the form field with clear_first=True, and only then resubmit."
                        ),
                    }
                summary = f"{fp[0]}:{fp[1]} {fp[2]}".strip()
                return {
                    "success": False,
                    "loop_blocked": True,
                    "verified": False,
                    "unverified_claim_guard": True,
                    "error": (
                        f"Repeated identical failed action blocked ({summary}). "
                        "Do NOT retry the same coordinates/target — switch strategy "
                        "(use screen_probe(action='set_of_mark') + click_mark, focus the window first, "
                        "or report honestly to the user)."
                    ),
                }
        return None

    def record_result(self, tool_name: str, tool_input: Dict[str, Any], result: Any) -> None:
        """Record tool outcome; reset on verified success, remember on failure/unverified."""
        parsed: Optional[Dict[str, Any]] = None
        if isinstance(result, dict):
            parsed = result
        elif isinstance(result, str):
            try:
                obj = json.loads(result)
                if isinstance(obj, dict):
                    parsed = obj
            except Exception:
                parsed = None
        if not parsed or parsed.get("loop_blocked"):
            return

        fp = self.compute_fingerprint(tool_name, tool_input)
        val_err = str(parsed.get("validation_error") or "").strip()
        ok = bool(parsed.get("success")) and (parsed.get("verified") is not False) and not val_err
        with self._lock:
            if ok:
                self._last_failed_fp = None
                self._last_validation_error = ""
            else:
                self._last_failed_fp = fp
                self._last_validation_error = val_err


_LOOP_GUARD = DuplicateFailureLoopGuard()


def get_loop_guard() -> DuplicateFailureLoopGuard:
    """Return the process-wide DuplicateFailureLoopGuard singleton."""
    return _LOOP_GUARD
