"""State-diff observation compression for multi-step UI/DOM loops."""

from __future__ import annotations

import threading
from typing import Any, Dict, List


class ObservationDiffer:
    """Stores per-task snapshots of UIA/CDP elements and emits compact diffs."""

    def __init__(self, max_items: int = 80) -> None:
        self._snapshots: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._lock = threading.Lock()
        self._max_items = max_items

    @staticmethod
    def _item_key(item: Dict[str, Any], idx: int) -> str:
        eid = item.get("id") or item.get("uid") or item.get("automationId") or item.get("automation_id")
        if eid:
            return str(eid)
        role = str(item.get("role") or item.get("control_type") or item.get("type") or item.get("tag") or "el")
        name = str(item.get("name") or item.get("title") or item.get("text") or "")[:40]
        if name:
            return f"{role}:{name}"
        return f"{role}#{idx}"

    @staticmethod
    def _compact_item(item: Dict[str, Any]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for k in ("role", "control_type", "type", "automationId", "automation_id", "tag", "name", "title", "text", "value", "enabled", "focused", "cx", "cy", "width", "height", "x", "y"):
            if k in item and item[k] not in (None, ""):
                val = item[k]
                out[k] = str(val)[:80] if isinstance(val, str) else val
        return out

    def diff(self, task_id: str, current_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Return compact initial summary on step 1, or only +added / -removed / ~changed thereafter."""
        cur_map: Dict[str, Dict[str, Any]] = {}
        for idx, raw in enumerate(current_items[: self._max_items]):
            if not isinstance(raw, dict):
                continue
            key = self._item_key(raw, idx)
            cur_map[key] = self._compact_item(raw)

        with self._lock:
            prev_map = self._snapshots.get(task_id)
            self._snapshots[task_id] = cur_map

        if prev_map is None:
            return {
                "mode": "initial",
                "count": len(cur_map),
                "items": [{"key": k, **v} for k, v in list(cur_map.items())[:40]],
                "changed": True,
                "no_op": False,
            }

        added = [{"key": k, **v} for k, v in cur_map.items() if k not in prev_map]
        removed = [k for k in prev_map if k not in cur_map]
        changed: List[Dict[str, Any]] = []
        for k, v in cur_map.items():
            if k in prev_map and prev_map[k] != v:
                delta = {fk: fv for fk, fv in v.items() if prev_map[k].get(fk) != fv}
                if delta:
                    changed.append({"key": k, "delta": delta})

        return {
            "mode": "diff",
            "count": len(cur_map),
            "+added": added[:25],
            "-removed": removed[:25],
            "~changed": changed[:25],
            "changed": bool(added or removed or changed),
            "no_op": not (added or removed or changed),
        }

    def clear(self, task_id: str) -> None:
        with self._lock:
            self._snapshots.pop(task_id, None)
