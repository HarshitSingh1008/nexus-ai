"""
NEXUS AI v4.0 — Tool 29: Unified Diff Patcher
Inspired by OpenJarvis apply_patch tool.
"""

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import List, Optional

_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass
class _Hunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: List[str] = field(default_factory=list)


def _parse_patch(patch_text: str):
    target_path: Optional[str] = None
    hunks: List[_Hunk] = []
    cur: Optional[_Hunk] = None
    is_new = False

    for raw in patch_text.splitlines():
        if raw.startswith("--- "):
            src = raw[4:].strip().split("\t")[0]
            if src in ("/dev/null", "dev/null"):
                is_new = True
            continue
        if raw.startswith("+++ "):
            dst = raw[4:].strip().split("\t")[0]
            if dst.startswith(("a/", "b/")):
                dst = dst[2:]
            if dst not in ("/dev/null", "dev/null"):
                target_path = dst
            continue
        m = _HUNK_RE.match(raw)
        if m:
            cur = _Hunk(
                old_start=int(m.group(1)),
                old_count=int(m.group(2)) if m.group(2) else 1,
                new_start=int(m.group(3)),
                new_count=int(m.group(4)) if m.group(4) else 1,
            )
            hunks.append(cur)
            continue
        if cur is not None:
            if raw.startswith((" ", "+", "-")):
                cur.lines.append(raw)
            elif raw == "":
                cur.lines.append(" ")
    if not hunks:
        raise ValueError("No valid unified diff hunks found")
    return target_path, hunks, is_new


def _apply_hunks(original: str, hunks: List[_Hunk]) -> str:
    eol = "\r\n" if "\r\n" in original else "\n"
    lines = original.splitlines()
    offset = 0

    for h in hunks:
        expected = [ln[1:] for ln in h.lines if ln.startswith((" ", "-"))]
        replacement = [ln[1:] for ln in h.lines if ln.startswith((" ", "+"))]

        idx = max(0, h.old_start - 1 + offset)
        if not expected:
            lines[idx:idx] = replacement
            offset += len(replacement)
            continue

        matched_at = None
        if lines[idx : idx + len(expected)] == expected:
            matched_at = idx
        else:
            for cand in range(len(lines) - len(expected) + 1):
                if lines[cand : cand + len(expected)] == expected:
                    matched_at = cand
                    break

        if matched_at is None:
            raise ValueError(f"Hunk at line {h.old_start} did not match file content")

        lines[matched_at : matched_at + len(expected)] = replacement
        offset += len(replacement) - len(expected)

    trailing_nl = original.endswith(("\n", "\r")) or not original
    return eol.join(lines) + (eol if trailing_nl and lines else "")


def apply_patch(patch_text: str, file_path: str = "", base_dir: str = ".") -> str:
    """
    Apply a unified diff patch to a file cleanly without rewriting the whole file.

    Args:
        patch_text: Unified diff string with ---/+++ headers and @@ hunks.
        file_path: Optional override target path (otherwise read from +++ header).
        base_dir: Base directory for resolving relative paths.

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        parsed_path, hunks, is_new = _parse_patch(patch_text)
        rel = file_path.strip() or parsed_path
        if not rel:
            return json.dumps({"success": False, "result": None, "error": "Target file path missing"})

        target = Path(rel)
        if not target.is_absolute():
            target = (Path(base_dir) / target).resolve()

        if is_new or not target.exists():
            if not is_new and not target.exists():
                return json.dumps({"success": False, "result": None, "error": f"File not found: {target}"})
            target.parent.mkdir(parents=True, exist_ok=True)
            original = ""
        else:
            original = target.read_text(encoding="utf-8")

        updated = _apply_hunks(original, hunks)
        target.write_text(updated, encoding="utf-8")
        return json.dumps({
            "success": True,
            "result": f"Applied {len(hunks)} hunk(s) to {target}",
            "error": None,
        })
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
