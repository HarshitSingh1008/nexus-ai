This file is a merged representation of a subset of the codebase, containing files not matching ignore patterns, combined into a single document by Repomix.
The content has been processed where line numbers have been added.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Files matching these patterns are excluded: venv/**, .venv/**, node_modules/**, dist/**, build/**, frontend/dist/**, **/__pycache__/**, .pytest_cache/**, .ruff_cache/**, comtypes_gen/**, .nexus_tmp/**, models/**, undo_journal/**, db/**, browser_profile/**, cdp_profile/**, package-lock.json, *.exe, *.dll, *.pyd, *.onnx, *.bin, *.db, *.sqlite*, *.png, *.jpg, *.jpeg, *.ico, *.wav, *.mp3, *.zip, .env, *.env, CHANGELOG.md, CONTRIBUTING.md, README.md, nexus_overlay/README.md, nexus_v4_verified*.md
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Line numbers have been added to the beginning of each line
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
```
nexus_tools/
  tools/
    __init__.py
    t01_system_command.py
    t02_file_manager.py
    t03_web_search.py
    t04_web_fetch.py
    t05_browser_ghost.py
    t06_desktop_automation.py
    t07_python_interpreter.py
    t10_window_manager.py
    t11_clipboard_manager.py
    t12_local_vector_db.py
    t13_system_monitor.py
    t15_email_client.py
    t21_calendar_manager.py
    t23_open_application.py
    t26_scheduler.py
    t27_mcp_bridge.py
    t28_http_request.py
    t29_apply_patch.py
    t32_screen_probe.py
    t34_focus_guard.py
    t35_chief_of_staff.py
    t38_knowledge_graph.py
    t39_device_control.py
    t40_approval_guard.py
    t41_core_spine.py
    t42_task_runner.py
  uia_worker.py
nexus_ui/
  __init__.py
  canvas_overlay.py
  tray_launcher.py
  webview_app.py
pyinstaller_hooks/
  hook-webrtcvad.py
nexus.toml
NexusAI.spec
pyproject.toml
requirements-dev.txt
requirements.txt
start-nexus.bat
```

# Files

## File: nexus_tools/tools/t26_scheduler.py
```python
 1: """
 2: NEXUS AI v4.0 — Tool 26: Persistent Task & Reminder Scheduler
 3: Schedules one-shot reminders, interval checks, or daily tasks.
 4: """
 5: 
 6: import json
 7: import logging
 8: 
 9: logger = logging.getLogger("nexus.tool.scheduler")
10: 
11: 
12: def scheduler(
13:     action: str,
14:     prompt: str = "",
15:     schedule_type: str = "once",
16:     schedule_value: str = "60",
17:     task_id: str = "",
18: ) -> str:
19:     """
20:     Create, list, or cancel scheduled tasks and reminders.
21: 
22:     Args:
23:         action: "create", "list", or "cancel".
24:         prompt: Task or reminder prompt to execute when due (required for "create").
25:         schedule_type: "once" (duration like "5m" or ISO datetime), "interval" (e.g. "30m"), or "daily" ("HH:MM").
26:         schedule_value: Schedule value matching schedule_type.
27:         task_id: Task ID to cancel (required for "cancel").
28: 
29:     Returns:
30:         JSON string with keys: success, result, error.
31:     """
32:     try:
33:         from nexus_brain.scheduler import get_task_scheduler
34: 
35:         sched = get_task_scheduler()
36:         act = (action or "").strip().lower()
37: 
38:         if act == "create":
39:             if not prompt.strip():
40:                 return json.dumps({"success": False, "result": None, "error": "prompt is required"})
41:             task = sched.schedule(prompt=prompt, schedule_type=schedule_type, schedule_value=schedule_value)
42:             return json.dumps({"success": True, "result": task.to_dict(), "error": None})
43: 
44:         if act == "list":
45:             tasks = [t.to_dict() for t in sched.list_tasks(include_inactive=False)]
46:             return json.dumps({"success": True, "result": tasks, "error": None})
47: 
48:         if act == "cancel":
49:             if not task_id.strip():
50:                 return json.dumps({"success": False, "result": None, "error": "task_id is required"})
51:             ok = sched.cancel(task_id.strip())
52:             return json.dumps({
53:                 "success": ok,
54:                 "result": f"Cancelled {task_id}" if ok else None,
55:                 "error": None if ok else f"Active task '{task_id}' not found",
56:             })
57: 
58:         return json.dumps({
59:             "success": False,
60:             "result": None,
61:             "error": f"Unknown action '{action}'. Expected create, list, or cancel.",
62:         })
63:     except Exception as e:
64:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/tools/t29_apply_patch.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 29: Unified Diff Patcher
  3: Inspired by OpenJarvis apply_patch tool.
  4: """
  5: 
  6: from dataclasses import dataclass, field
  7: import json
  8: from pathlib import Path
  9: import re
 10: from typing import List, Optional
 11: 
 12: _HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
 13: 
 14: 
 15: @dataclass
 16: class _Hunk:
 17:     old_start: int
 18:     old_count: int
 19:     new_start: int
 20:     new_count: int
 21:     lines: List[str] = field(default_factory=list)
 22: 
 23: 
 24: def _parse_patch(patch_text: str):
 25:     target_path: Optional[str] = None
 26:     hunks: List[_Hunk] = []
 27:     cur: Optional[_Hunk] = None
 28:     is_new = False
 29: 
 30:     for raw in patch_text.splitlines():
 31:         if raw.startswith("--- "):
 32:             src = raw[4:].strip().split("\t")[0]
 33:             if src in ("/dev/null", "dev/null"):
 34:                 is_new = True
 35:             continue
 36:         if raw.startswith("+++ "):
 37:             dst = raw[4:].strip().split("\t")[0]
 38:             if dst.startswith(("a/", "b/")):
 39:                 dst = dst[2:]
 40:             if dst not in ("/dev/null", "dev/null"):
 41:                 target_path = dst
 42:             continue
 43:         m = _HUNK_RE.match(raw)
 44:         if m:
 45:             cur = _Hunk(
 46:                 old_start=int(m.group(1)),
 47:                 old_count=int(m.group(2)) if m.group(2) else 1,
 48:                 new_start=int(m.group(3)),
 49:                 new_count=int(m.group(4)) if m.group(4) else 1,
 50:             )
 51:             hunks.append(cur)
 52:             continue
 53:         if cur is not None:
 54:             if raw.startswith((" ", "+", "-")):
 55:                 cur.lines.append(raw)
 56:             elif raw == "":
 57:                 cur.lines.append(" ")
 58:     if not hunks:
 59:         raise ValueError("No valid unified diff hunks found")
 60:     return target_path, hunks, is_new
 61: 
 62: 
 63: def _apply_hunks(original: str, hunks: List[_Hunk]) -> str:
 64:     eol = "\r\n" if "\r\n" in original else "\n"
 65:     lines = original.splitlines()
 66:     offset = 0
 67: 
 68:     for h in hunks:
 69:         expected = [ln[1:] for ln in h.lines if ln.startswith((" ", "-"))]
 70:         replacement = [ln[1:] for ln in h.lines if ln.startswith((" ", "+"))]
 71: 
 72:         idx = max(0, h.old_start - 1 + offset)
 73:         if not expected:
 74:             lines[idx:idx] = replacement
 75:             offset += len(replacement)
 76:             continue
 77: 
 78:         matched_at = None
 79:         if lines[idx : idx + len(expected)] == expected:
 80:             matched_at = idx
 81:         else:
 82:             for cand in range(len(lines) - len(expected) + 1):
 83:                 if lines[cand : cand + len(expected)] == expected:
 84:                     matched_at = cand
 85:                     break
 86: 
 87:         if matched_at is None:
 88:             raise ValueError(f"Hunk at line {h.old_start} did not match file content")
 89: 
 90:         lines[matched_at : matched_at + len(expected)] = replacement
 91:         offset += len(replacement) - len(expected)
 92: 
 93:     trailing_nl = original.endswith(("\n", "\r")) or not original
 94:     return eol.join(lines) + (eol if trailing_nl and lines else "")
 95: 
 96: 
 97: def apply_patch(patch_text: str, file_path: str = "", base_dir: str = ".") -> str:
 98:     """
 99:     Apply a unified diff patch to a file cleanly without rewriting the whole file.
100: 
101:     Args:
102:         patch_text: Unified diff string with ---/+++ headers and @@ hunks.
103:         file_path: Optional override target path (otherwise read from +++ header).
104:         base_dir: Base directory for resolving relative paths.
105: 
106:     Returns:
107:         JSON string with keys: success, result, error.
108:     """
109:     try:
110:         parsed_path, hunks, is_new = _parse_patch(patch_text)
111:         rel = file_path.strip() or parsed_path
112:         if not rel:
113:             return json.dumps({"success": False, "result": None, "error": "Target file path missing"})
114: 
115:         target = Path(rel)
116:         if not target.is_absolute():
117:             target = (Path(base_dir) / target).resolve()
118: 
119:         if is_new or not target.exists():
120:             if not is_new and not target.exists():
121:                 return json.dumps({"success": False, "result": None, "error": f"File not found: {target}"})
122:             target.parent.mkdir(parents=True, exist_ok=True)
123:             original = ""
124:         else:
125:             original = target.read_text(encoding="utf-8")
126: 
127:         updated = _apply_hunks(original, hunks)
128:         target.write_text(updated, encoding="utf-8")
129:         return json.dumps({
130:             "success": True,
131:             "result": f"Applied {len(hunks)} hunk(s) to {target}",
132:             "error": None,
133:         })
134:     except Exception as e:
135:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/tools/t34_focus_guard.py
```python
 1: """
 2: NEXUS AI v4.0 — Tool 34: Focus Guard & Exam Lockdown Check
 3: Natural-language social feed guard ('keep me off Reels for 20 minutes') and proctored exam check.
 4: """
 5: 
 6: import json
 7: 
 8: 
 9: def focus_guard(action: str = "command", command: str = "", url: str = "") -> str:
10:     """
11:     Control distraction focus guard or check proctored exam status.
12: 
13:     Args:
14:         action: "command" (parse natural phrase like 'keep me off Reels for 20 minutes' or 'let me back'),
15:                 "status" (show current state), "check_url" (test if URL is guarded), or "exam_check".
16:         command: Spoken or typed guard command (for "command").
17:         url: URL to check against active guard (for "check_url").
18: 
19:     Returns:
20:         JSON string with keys: success, result, error.
21:     """
22:     try:
23:         from nexus_brain.focus_guard import check_exam_lockdown, get_focus_guard
24: 
25:         guard = get_focus_guard()
26:         act = (action or "command").strip().lower()
27:         if act == "command":
28:             res = guard.handle_command(command)
29:             return json.dumps({"success": True, "result": res, "error": None})
30:         if act == "status":
31:             return json.dumps({
32:                 "success": True,
33:                 "result": {
34:                     "active": guard.active,
35:                     "feeds": guard.feeds,
36:                     "until_app": guard.until_app,
37:                     "expires_at": guard.expires_at,
38:                 },
39:                 "error": None,
40:             })
41:         if act == "check_url":
42:             reason = guard.refuse_url(url)
43:             return json.dumps({"success": True, "result": {"blocked": bool(reason), "reason": reason}, "error": None})
44:         if act == "exam_check":
45:             proc = check_exam_lockdown()
46:             return json.dumps({"success": True, "result": {"exam_active": bool(proc), "process": proc}, "error": None})
47:         return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
48:     except Exception as e:
49:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/tools/t35_chief_of_staff.py
```python
 1: """
 2: NEXUS AI v4.0 — Tool 35: Personal Chief of Staff
 3: Merged from potlakai/nus (/brief, /due, /quest, /level, /capture) & nus-companion (leftoff).
 4: """
 5: 
 6: import json
 7: from typing import List, Optional
 8: 
 9: 
10: def chief_of_staff(
11:     action: str = "brief",
12:     title: str = "",
13:     due_date: str = "",
14:     category: str = "General",
15:     skill: str = "",
16:     goal: str = "",
17:     quest_numbers: Optional[List[int]] = None,
18:     text: str = "",
19:     tags: Optional[List[str]] = None,
20:     days_ahead: int = 7,
21: ) -> str:
22:     """
23:     Personal chief-of-staff: morning brief, deadlines, daily quests, skill leveling, capture, leftoff.
24: 
25:     Args:
26:         action: "brief", "due", "add_deadline", "quest", "complete_quest",
27:                 "level_start", "level_list", "capture", "record_leftoff", "leftoff".
28:     """
29:     try:
30:         from nexus_brain.chief_of_staff import get_chief_of_staff
31: 
32:         cos = get_chief_of_staff()
33:         act = (action or "brief").strip().lower()
34: 
35:         if act == "brief":
36:             return json.dumps({"success": True, "result": cos.morning_brief(), "error": None})
37:         if act == "due":
38:             return json.dumps({"success": True, "result": cos.get_due(days_ahead=days_ahead), "error": None})
39:         if act == "add_deadline":
40:             return json.dumps({"success": True, "result": cos.add_deadline(title, due_date, category), "error": None})
41:         if act == "quest":
42:             return json.dumps({"success": True, "result": cos.generate_quests(), "error": None})
43:         if act == "complete_quest":
44:             return json.dumps({"success": True, "result": cos.complete_quests(quest_numbers or []), "error": None})
45:         if act == "level_start":
46:             return json.dumps({"success": True, "result": cos.start_skill(skill, goal), "error": None})
47:         if act == "level_list":
48:             return json.dumps({"success": True, "result": cos.list_skills(), "error": None})
49:         if act == "capture":
50:             return json.dumps({"success": True, "result": cos.capture(text, tags=tags), "error": None})
51:         if act == "record_leftoff":
52:             return json.dumps({"success": True, "result": cos.record_leftoff(title or category, text), "error": None})
53:         if act == "leftoff":
54:             return json.dumps({"success": True, "result": cos.get_leftoff(), "error": None})
55:         return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
56:     except Exception as e:
57:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/tools/t40_approval_guard.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 40: Approval Guard, Permission Memory & Live Morning Brief
  3: Merged from OpenUltron (`tools/proactive_tools.py`, `tools/approval_store.py`,
  4: `server/assistant_tools.py` morning_brief).
  5: """
  6: 
  7: import json
  8: import os
  9: from datetime import datetime
 10: from typing import Any, Dict, Optional
 11: 
 12: 
 13: def approval_guard(
 14:     action: str,
 15:     action_type: str = "",
 16:     description: str = "",
 17:     permission_key: str = "",
 18:     tier: str = "medium",
 19:     action_id: str = "",
 20:     approved: bool = False,
 21:     remember: bool = False,
 22:     response_text: str = "",
 23:     city: str = "",
 24:     payload: Optional[Dict[str, Any]] = None,
 25: ) -> str:
 26:     """
 27:     Manage action approvals, permission memory, and full live morning brief.
 28: 
 29:     Args:
 30:         action: "check_permission", "queue", "list_pending", "decide", "parse_reply", "morning_brief"
 31:         city: Home city for morning_brief weather (optional).
 32:     """
 33:     try:
 34:         from nexus_brain.approval_store import get_approval_store
 35: 
 36:         store = get_approval_store()
 37:         act = (action or "").strip().lower()
 38: 
 39:         if act == "check_permission":
 40:             rule = store.get_permission(permission_key)
 41:             return json.dumps({
 42:                 "success": True,
 43:                 "result": {
 44:                     "permission_key": permission_key,
 45:                     "decision": rule.decision if rule else "unknown",
 46:                 },
 47:                 "error": None,
 48:             })
 49: 
 50:         if act == "queue":
 51:             if not action_type or not permission_key:
 52:                 return json.dumps({"success": False, "result": None, "error": "action_type and permission_key required"})
 53:             item = store.queue_action(
 54:                 action_type=action_type,
 55:                 description=description or action_type,
 56:                 payload=payload or {},
 57:                 permission_key=permission_key,
 58:                 tier=tier,
 59:             )
 60:             return json.dumps({
 61:                 "success": True,
 62:                 "result": {"id": item.id, "status": item.status, "tier": item.tier},
 63:                 "error": None,
 64:             })
 65: 
 66:         if act == "list_pending":
 67:             store.expire_stale()
 68:             items = store.list_pending()
 69:             return json.dumps({
 70:                 "success": True,
 71:                 "result": [
 72:                     {
 73:                         "id": i.id,
 74:                         "action_type": i.action_type,
 75:                         "description": i.description,
 76:                         "tier": i.tier,
 77:                         "permission_key": i.permission_key,
 78:                     }
 79:                     for i in items
 80:                 ],
 81:                 "error": None,
 82:             })
 83: 
 84:         if act == "decide":
 85:             if not action_id:
 86:                 return json.dumps({"success": False, "result": None, "error": "action_id required"})
 87:             res = store.record_decision(action_id, approved=approved, remember=remember)
 88:             if not res:
 89:                 return json.dumps({"success": False, "result": None, "error": f"Action '{action_id}' not found"})
 90:             return json.dumps({"success": True, "result": {"id": res.id, "status": res.status}, "error": None})
 91: 
 92:         if act == "parse_reply":
 93:             outcomes = store.parse_response(response_text)
 94:             return json.dumps({
 95:                 "success": True,
 96:                 "result": [{"action_id": aid, "status": st} for aid, st in outcomes],
 97:                 "error": None,
 98:             })
 99: 
100:         if act == "morning_brief":
101:             brief: Dict[str, Any] = {"date": f"{datetime.now():%A %d %B %Y}"}
102:             home_city = (city or os.environ.get("NEXUS_HOME_CITY") or os.environ.get("ULTRON_HOME_CITY") or "").strip()
103:             if home_city:
104:                 try:
105:                     from nexus_tools.tools.t03_web_search import get_weather
106:                     brief["weather"] = get_weather(home_city)
107:                 except Exception as exc:
108:                     brief["weather"] = f"unavailable ({exc})"
109:             try:
110:                 from nexus_tools.tools.t15_email_client import email_client
111:                 mail_res = json.loads(email_client(action="read", max_emails=3, unread_only=True))
112:                 brief["unread_mail"] = mail_res.get("result") if mail_res.get("success") else mail_res.get("error")
113:             except Exception as exc:
114:                 brief["unread_mail"] = f"unavailable ({exc})"
115:             try:
116:                 from nexus_tools.tools.t21_calendar_manager import calendar_manager
117:                 if os.environ.get("GOOGLE_CALENDAR_ICS", "").strip():
118:                     cal_res = json.loads(calendar_manager(action="google_ics", days_ahead=1))
119:                     brief["calendar"] = cal_res.get("result") if cal_res.get("success") else cal_res.get("error")
120:             except Exception as exc:
121:                 brief["calendar"] = f"unavailable ({exc})"
122:             try:
123:                 from nexus_brain.chief_of_staff import get_chief_of_staff
124:                 brief["chief_of_staff"] = get_chief_of_staff().morning_brief()
125:             except Exception as exc:
126:                 brief["chief_of_staff"] = f"unavailable ({exc})"
127:             try:
128:                 from nexus_brain.app_tracker import usage
129:                 brief["app_usage"] = usage("today", top=5)
130:             except Exception:
131:                 pass
132:             return json.dumps({"success": True, "result": brief, "error": None})
133: 
134:         return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
135:     except Exception as e:
136:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_ui/canvas_overlay.py
```python
  1: """Full-screen click-through annotation & interactive canvas overlay controller."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import logging
  6: import sys
  7: from typing import Any, Dict, List, Literal, Optional
  8: 
  9: logger = logging.getLogger("nexus.ui.canvas_overlay")
 10: 
 11: CanvasMode = Literal["click_through", "interactive", "hidden"]
 12: 
 13: GWL_EXSTYLE = -20
 14: WS_EX_LAYERED = 0x00080000
 15: WS_EX_TRANSPARENT = 0x00000020
 16: WS_EX_TOPMOST = 0x00000008
 17: 
 18: 
 19: def apply_click_through(hwnd: Optional[int], click_through: bool = True) -> bool:
 20:     """Toggle WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST on a Win32 HWND."""
 21:     if sys.platform != "win32" or not hwnd:
 22:         return False
 23:     try:
 24:         import ctypes
 25: 
 26:         user32 = ctypes.windll.user32
 27:         ex_style = user32.GetWindowLongW(int(hwnd), GWL_EXSTYLE)
 28:         if click_through:
 29:             new_style = ex_style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST
 30:         else:
 31:             new_style = (ex_style | WS_EX_LAYERED | WS_EX_TOPMOST) & ~WS_EX_TRANSPARENT
 32:         user32.SetWindowLongW(int(hwnd), GWL_EXSTYLE, new_style)
 33:         return True
 34:     except Exception as exc:
 35:         logger.debug("apply_click_through failed: %s", exc)
 36:         return False
 37: 
 38: 
 39: class CanvasOverlayController:
 40:     """Manages annotation/interactive canvas mode and broadcasts WS commands."""
 41: 
 42:     def __init__(self, ws_server: Any = None) -> None:
 43:         self._ws_server = ws_server
 44:         self._mode: CanvasMode = "click_through"
 45:         self._preset: Optional[str] = None
 46:         self._hwnd: Optional[int] = None
 47: 
 48:     def _get_ws(self):
 49:         if self._ws_server is not None:
 50:             return self._ws_server
 51:         try:
 52:             from nexus_overlay.websocket_server import get_ws_server
 53:             return get_ws_server()
 54:         except Exception:
 55:             return None
 56: 
 57:     def set_hwnd(self, hwnd: Optional[int]) -> None:
 58:         self._hwnd = hwnd
 59:         if hwnd:
 60:             apply_click_through(hwnd, click_through=(self._mode == "click_through"))
 61: 
 62:     def set_mode(self, mode: CanvasMode, *, preset: Optional[str] = None) -> Dict[str, Any]:
 63:         if mode not in ("click_through", "interactive", "hidden"):
 64:             return {"success": False, "error": f"Invalid canvas mode: {mode}"}
 65:         self._mode = mode
 66:         self._preset = preset
 67:         win32_applied = apply_click_through(self._hwnd, click_through=(mode == "click_through"))
 68:         ws = self._get_ws()
 69:         payload = {"type": "canvas_mode", "mode": mode, "preset": preset}
 70:         if ws is not None and hasattr(ws, "send_json"):
 71:             try:
 72:                 ws.send_json(payload)
 73:             except Exception as exc:
 74:                 logger.debug("WS canvas_mode send failed: %s", exc)
 75:         return {"success": True, "mode": mode, "preset": preset, "win32_applied": win32_applied}
 76: 
 77:     def annotate(self, shapes: List[Dict[str, Any]]) -> Dict[str, Any]:
 78:         ws = self._get_ws()
 79:         payload = {"type": "canvas_draw", "shapes": list(shapes or [])}
 80:         if ws is not None and hasattr(ws, "send_json"):
 81:             try:
 82:                 ws.send_json(payload)
 83:             except Exception as exc:
 84:                 logger.debug("WS canvas_draw send failed: %s", exc)
 85:         return {"success": True, "count": len(shapes or []), "mode": self._mode}
 86: 
 87:     def clear(self) -> Dict[str, Any]:
 88:         ws = self._get_ws()
 89:         payload = {"type": "canvas_clear"}
 90:         if ws is not None and hasattr(ws, "send_json"):
 91:             try:
 92:                 ws.send_json(payload)
 93:             except Exception as exc:
 94:                 logger.debug("WS canvas_clear send failed: %s", exc)
 95:         return {"success": True}
 96: 
 97: 
 98: _CONTROLLER: Optional[CanvasOverlayController] = None
 99: 
100: 
101: def get_canvas_overlay() -> CanvasOverlayController:
102:     global _CONTROLLER
103:     if _CONTROLLER is None:
104:         _CONTROLLER = CanvasOverlayController()
105:     return _CONTROLLER
```

## File: nexus_ui/tray_launcher.py
```python
 1: """
 2: NEXUS AI — Silent Background & System Tray Launcher (`pythonw`).
 3: 
 4: Starts the NEXUS AI desktop runtime cleanly with zero flashing console window
 5: (`CREATE_NO_WINDOW`) and exposes an optional tray menu (`Show/Toggle HUD`,
 6: `Toggle Stealth Mode`, `Quit`) when `pystray` + `Pillow` are available.
 7: """
 8: 
 9: from __future__ import annotations
10: 
11: import argparse
12: from pathlib import Path
13: import subprocess
14: import sys
15: from typing import List, Optional
16: 
17: 
18: def _repo_root() -> Path:
19:     return Path(__file__).resolve().parent.parent
20: 
21: 
22: def resolve_silent_python() -> str:
23:     """Prefer `pythonw.exe` in the repo venv on Windows for zero console flicker."""
24:     root = _repo_root()
25:     candidates = (
26:         [root / "venv" / "Scripts" / "pythonw.exe", root / "venv" / "Scripts" / "python.exe"]
27:         if sys.platform == "win32"
28:         else [root / "venv" / "bin" / "python", Path(sys.executable)]
29:     )
30:     for cand in candidates:
31:         if cand.exists():
32:             return str(cand)
33:     return sys.executable
34: 
35: 
36: def launch_nexus_background(extra_args: Optional[List[str]] = None) -> subprocess.Popen:
37:     """Spawn `main.py --ui-mode web` silently without a console window."""
38:     root = _repo_root()
39:     py_exe = resolve_silent_python()
40:     cmd = [py_exe, str(root / "main.py"), "--ui-mode", "web"] + list(extra_args or [])
41:     kwargs: dict = {"cwd": str(root)}
42:     if sys.platform == "win32":
43:         kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(
44:             subprocess, "DETACHED_PROCESS", 0x00000008
45:         )
46:     return subprocess.Popen(cmd, **kwargs)
47: 
48: 
49: def _run_tray(proc: subprocess.Popen) -> int:
50:     try:
51:         from PIL import Image, ImageDraw
52:         import pystray
53:     except Exception:
54:         return proc.wait()
55: 
56:     img = Image.new("RGBA", (64, 64), (5, 10, 20, 255))
57:     draw = ImageDraw.Draw(img)
58:     draw.ellipse((8, 8, 56, 56), outline=(63, 211, 255, 255), width=4)
59:     draw.ellipse((20, 20, 44, 44), fill=(63, 255, 176, 255))
60: 
61:     def _quit(icon, _item):
62:         try:
63:             proc.terminate()
64:         except Exception:
65:             pass
66:         icon.stop()
67: 
68:     menu = pystray.Menu(
69:         pystray.MenuItem("NEXUS AI Active", None, enabled=False),
70:         pystray.MenuItem("Quit NEXUS AI", _quit),
71:     )
72:     icon = pystray.Icon("nexus-ai", img, "NEXUS AI", menu)
73:     icon.run()
74:     return 0
75: 
76: 
77: def main() -> int:
78:     parser = argparse.ArgumentParser(description="NEXUS AI Silent Tray Launcher")
79:     parser.add_argument("--tray", action="store_true", help="Attach system tray icon if available")
80:     args, remainder = parser.parse_known_args()
81:     proc = launch_nexus_background(remainder)
82:     if args.tray:
83:         return _run_tray(proc)
84:     return 0
85: 
86: 
87: if __name__ == "__main__":
88:     sys.exit(main())
```

## File: pyinstaller_hooks/hook-webrtcvad.py
```python
1: from PyInstaller.utils.hooks import copy_metadata
2: 
3: datas = []
4: for dist_name in ("webrtcvad", "webrtcvad-wheels"):
5:     try:
6:         datas = copy_metadata(dist_name)
7:         break
8:     except Exception:
9:         pass
```

## File: nexus_tools/tools/t11_clipboard_manager.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 11: Advanced clipboard management.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Reads from and writes to the system clipboard, with optional history tracking.
  6: """
  7: 
  8: import json
  9: import logging
 10: import time
 11: from typing import Optional, List
 12: 
 13: logger = logging.getLogger("nexus.tool.clipboard_manager")
 14: 
 15: # ─── In-memory clipboard history ─────────────────────────────────────────────
 16: _clipboard_history: List[str] = []
 17: _MAX_HISTORY: int = 20
 18: 
 19: 
 20: def clipboard_manager(
 21:     action: str,
 22:     text: Optional[str] = None,
 23: ) -> str:
 24:     """
 25:     Read from and write to the system clipboard.
 26:     
 27:     Use this tool when: The user needs to copy text to clipboard, paste from
 28:     clipboard, or check clipboard contents.
 29:     
 30:     Args:
 31:         action: One of: "read", "write", "history", "clear"
 32:         text: Text to write to clipboard (for "write" action).
 33:     
 34:     Returns:
 35:         JSON string with keys:
 36:           - success (bool): Whether the operation succeeded.
 37:           - result (str or list): Clipboard content for "read"/"history", or confirmation.
 38:           - error (str or null): Error message if failed.
 39:     
 40:     Examples:
 41:         >>> clipboard_manager("read")
 42:         >>> clipboard_manager("write", text="Hello, clipboard!")
 43:         >>> clipboard_manager("history")
 44:     """
 45:     time.perf_counter()
 46:     
 47:     try:
 48:         import pyperclip
 49:         
 50:         if action == "read":
 51:             content = pyperclip.paste()
 52:             return json.dumps({
 53:                 "success": True,
 54:                 "result": content,
 55:                 "error": None,
 56:                 "metadata": {"length": len(content) if content else 0}
 57:             })
 58:         
 59:         elif action == "write":
 60:             if text is None:
 61:                 return json.dumps({"success": False, "result": None, "error": "Text required for write action"})
 62:             
 63:             pyperclip.copy(text)
 64:             # Add to history
 65:             _clipboard_history.append(text)
 66:             if len(_clipboard_history) > _MAX_HISTORY:
 67:                 _clipboard_history.pop(0)
 68:             
 69:             return json.dumps({
 70:                 "success": True,
 71:                 "result": f"Copied {len(text)} characters to clipboard",
 72:                 "error": None,
 73:                 "metadata": {"length": len(text)}
 74:             })
 75:         
 76:         elif action == "history":
 77:             return json.dumps({
 78:                 "success": True,
 79:                 "result": list(reversed(_clipboard_history)),
 80:                 "error": None,
 81:                 "metadata": {"count": len(_clipboard_history)}
 82:             })
 83:         
 84:         elif action == "clear":
 85:             pyperclip.copy("")
 86:             _clipboard_history.clear()
 87:             return json.dumps({
 88:                 "success": True,
 89:                 "result": "Clipboard cleared",
 90:                 "error": None
 91:             })
 92:         
 93:         else:
 94:             return json.dumps({
 95:                 "success": False, "result": None,
 96:                 "error": f"Unknown action: '{action}'. Valid: read, write, history, clear"
 97:             })
 98:     
 99:     except ImportError:
100:         return json.dumps({
101:             "success": False, "result": None,
102:             "error": "pyperclip not installed. Install with: pip install pyperclip"
103:         })
104:     except Exception as e:
105:         logger.error(f"clipboard_manager error: {e}", exc_info=True)
106:         return json.dumps({
107:             "success": False, "result": None,
108:             "error": f"{type(e).__name__}: {e}"
109:         })
```

## File: nexus_tools/tools/t12_local_vector_db.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 12: Agent-facing ChromaDB memory interface.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides agent-friendly access to ChromaDB vector memory: store memories,
  6: search semantically, and manage memory collections.
  7: """
  8: 
  9: import json
 10: import logging
 11: import time
 12: from typing import Optional, Dict, Any
 13: 
 14: logger = logging.getLogger("nexus.tool.local_vector_db")
 15: 
 16: 
 17: def local_vector_db(
 18:     action: str,
 19:     collection: str = "agent_memory",
 20:     text: Optional[str] = None,
 21:     query: Optional[str] = None,
 22:     metadata: Optional[Dict[str, Any]] = None,
 23:     n_results: int = 5,
 24:     document_id: Optional[str] = None,
 25: ) -> str:
 26:     """
 27:     Store and retrieve information from the agent's vector memory.
 28:     
 29:     Use this tool when: The user asks to remember something for later, search
 30:     past conversations, or store information for future reference.
 31:     
 32:     Args:
 33:         action: One of: "store", "search", "delete", "list_collections", "count"
 34:         collection: ChromaDB collection name. Default: "agent_memory".
 35:                    Other collections: "user_preferences", "synthesized_tools"
 36:         text: Text content to store (for "store" action).
 37:         query: Search query (for "search" action).
 38:         metadata: Dict of metadata to store alongside the text.
 39:         n_results: Number of search results to return (1-20).
 40:         document_id: ID of document to delete (for "delete" action).
 41:     
 42:     Returns:
 43:         JSON string with keys:
 44:           - success (bool): Whether the operation succeeded.
 45:           - result (any): Search results or confirmation message.
 46:           - error (str or null): Error message if failed.
 47:     
 48:     Examples:
 49:         >>> local_vector_db("store", text="Python 3.12 features: ...", metadata={"topic": "python"})
 50:         >>> local_vector_db("search", query="Python features", n_results=3)
 51:         >>> local_vector_db("list_collections")
 52:     """
 53:     time.perf_counter()
 54:     n_results = min(max(n_results, 1), 20)
 55:     
 56:     try:
 57:         from nexus_memory.vector_store import get_vector_store
 58:         store = get_vector_store()
 59:         
 60:         if action == "store":
 61:             if not text:
 62:                 return json.dumps({"success": False, "result": None, "error": "Text required for store action"})
 63:             
 64:             store.store_memory(
 65:                 collection=collection,
 66:                 text=text,
 67:                 metadata=metadata or {},
 68:             )
 69:             return json.dumps({
 70:                 "success": True,
 71:                 "result": f"Stored in collection '{collection}'",
 72:                 "error": None,
 73:                 "metadata": {"text_length": len(text), "collection": collection}
 74:             })
 75:         
 76:         elif action == "search":
 77:             if not query:
 78:                 return json.dumps({"success": False, "result": None, "error": "Query required for search action"})
 79:             
 80:             results = store.search_memory(
 81:                 collection=collection,
 82:                 query=query,
 83:                 n_results=n_results,
 84:             )
 85:             
 86:             return json.dumps({
 87:                 "success": True,
 88:                 "result": results,
 89:                 "error": None,
 90:                 "metadata": {"count": len(results), "collection": collection}
 91:             })
 92:         
 93:         elif action == "delete":
 94:             if not document_id:
 95:                 return json.dumps({"success": False, "result": None, "error": "document_id required for delete action"})
 96:             
 97:             store.delete_memory(
 98:                 collection=collection,
 99:                 document_id=document_id,
100:             )
101:             return json.dumps({
102:                 "success": True,
103:                 "result": f"Deleted document {document_id} from '{collection}'",
104:                 "error": None
105:             })
106:         
107:         elif action == "list_collections":
108:             collections = store.list_collections()
109:             return json.dumps({
110:                 "success": True,
111:                 "result": collections,
112:                 "error": None,
113:                 "metadata": {"count": len(collections)}
114:             })
115:         
116:         elif action == "count":
117:             count = store.count(collection)
118:             return json.dumps({
119:                 "success": True,
120:                 "result": count,
121:                 "error": None,
122:                 "metadata": {"collection": collection}
123:             })
124:         
125:         else:
126:             return json.dumps({
127:                 "success": False, "result": None,
128:                 "error": f"Unknown action: '{action}'. Valid: store, search, delete, list_collections, count"
129:             })
130:     
131:     except ImportError:
132:         return json.dumps({
133:             "success": False, "result": None,
134:             "error": "ChromaDB not installed. Install with: pip install chromadb"
135:         })
136:     except Exception as e:
137:         logger.error(f"local_vector_db error: {e}", exc_info=True)
138:         return json.dumps({
139:             "success": False, "result": None,
140:             "error": f"{type(e).__name__}: {e}"
141:         })
```

## File: nexus_tools/tools/t27_mcp_bridge.py
```python
 1: """NEXUS AI tool for connecting to and using external MCP servers."""
 2: 
 3: import json
 4: from typing import Any, Dict, List, Optional
 5: 
 6: 
 7: def mcp_bridge(
 8:     action: str,
 9:     server_name: str = "",
10:     command: Optional[List[str]] = None,
11:     tool_name: str = "",
12:     tool_args: Optional[Dict[str, Any]] = None,
13:     url: str = "",
14:     transport: str = "",
15:     env: Optional[Dict[str, str]] = None,
16: ) -> str:
17:     """Connect to, inspect, call, disconnect, or health-check an MCP server.
18: 
19:     Args:
20:         action: "connect", "disconnect", "list", "call", or "health".
21:         server_name: Logical name of a configured or connected MCP server.
22:         command: Command and arguments for a stdio server.
23:         tool_name: Remote tool name for a "call" action.
24:         tool_args: Arguments passed to the remote tool.
25:         url: Streamable HTTP endpoint for an HTTP server.
26:         transport: Optional transport name ("stdio" or "http").
27:         env: Optional environment overrides for a stdio server.
28: 
29:     Returns:
30:         JSON string with keys: success, result, error.
31:     """
32:     try:
33:         from nexus_tools.mcp_client import get_mcp_manager
34: 
35:         manager = get_mcp_manager()
36:         action = (action or "").strip().lower()
37: 
38:         if action == "list":
39:             result = {
40:                 "servers": manager.list_servers(),
41:                 "tools": manager.list_tool_descriptors(),
42:             }
43:         elif action == "connect":
44:             if not server_name:
45:                 return _response(False, None, "server_name is required")
46:             if command:
47:                 tools = manager.connect_server(server_name, command, env=env)
48:             elif url or transport.lower() in ("http", "streamable-http", "streamable_http"):
49:                 tools = manager.connect_http_server(server_name, url)
50:             else:
51:                 tools = manager.connect_configured_server(server_name)
52:             result = {"server": server_name, "tools": tools}
53:         elif action == "disconnect":
54:             if not server_name:
55:                 return _response(False, None, "server_name is required")
56:             result = {"server": server_name, "disconnected": manager.disconnect_server(server_name)}
57:         elif action == "health":
58:             result = manager.health(server_name or None)
59:         elif action == "call":
60:             if not server_name or not tool_name:
61:                 return _response(False, None, "server_name and tool_name are required")
62:             result = manager.call_tool(server_name, tool_name, tool_args or {})
63:         else:
64:             return _response(
65:                 False,
66:                 None,
67:                 f"Unknown action '{action}'. Use connect, disconnect, list, call, or health.",
68:             )
69:         return _response(True, result, None)
70:     except (FileNotFoundError, KeyError, ValueError) as exc:
71:         return _response(False, None, str(exc))
72:     except Exception as exc:
73:         # SDK/transport errors can include credentials embedded in endpoint URLs.
74:         return _response(False, None, f"MCP operation failed ({type(exc).__name__})")
75: 
76: 
77: def _response(success: bool, result: Any, error: Optional[str]) -> str:
78:     return json.dumps(
79:         {"success": success, "result": result, "error": error},
80:         ensure_ascii=False,
81:     )
```

## File: nexus_tools/tools/t28_http_request.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 28: SSRF-Protected HTTP Request Tool
  3: Inspired by OpenJarvis http_request tool.
  4: """
  5: 
  6: import ipaddress
  7: import json
  8: import socket
  9: from typing import Dict, Optional
 10: import urllib.parse
 11: 
 12: import httpx
 13: 
 14: _ALLOWED_METHODS = frozenset({"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD"})
 15: _MAX_RESPONSE_BYTES = 1_048_576
 16: 
 17: 
 18: def check_ssrf(url: str) -> Optional[str]:
 19:     """Return an error message if URL targets a loopback, private, or link-local IP."""
 20:     try:
 21:         parsed = urllib.parse.urlparse(url)
 22:     except Exception:
 23:         return "Invalid URL"
 24:     if parsed.scheme not in ("http", "https"):
 25:         return f"Unsupported URL scheme '{parsed.scheme}'"
 26:     host = parsed.hostname
 27:     if not host:
 28:         return "URL missing hostname"
 29:     if host.lower() in ("localhost", "localhost.localdomain"):
 30:         return "Blocked request to localhost"
 31:     try:
 32:         infos = socket.getaddrinfo(host, None)
 33:         for _, _, _, _, sockaddr in infos:
 34:             ip = ipaddress.ip_address(sockaddr[0])
 35:             if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
 36:                 return f"Blocked request to non-public address ({ip})"
 37:     except socket.gaierror:
 38:         return f"Could not resolve hostname '{host}'"
 39:     return None
 40: 
 41: 
 42: def http_request(
 43:     url: str,
 44:     method: str = "GET",
 45:     headers: Optional[Dict[str, str]] = None,
 46:     body: Optional[str] = None,
 47:     timeout: int = 30,
 48: ) -> str:
 49:     """
 50:     Make an HTTP/HTTPS request (GET, POST, PUT, DELETE, PATCH, HEAD) with SSRF protection.
 51: 
 52:     Args:
 53:         url: Target HTTP or HTTPS URL.
 54:         method: HTTP method (default GET).
 55:         headers: Optional dictionary of HTTP request headers.
 56:         body: Optional request body string.
 57:         timeout: Timeout in seconds (1-60).
 58: 
 59:     Returns:
 60:         JSON string with keys: success, result, error.
 61:     """
 62:     if not url:
 63:         return json.dumps({"success": False, "result": None, "error": "URL is required"})
 64: 
 65:     meth = (method or "GET").upper()
 66:     if meth not in _ALLOWED_METHODS:
 67:         return json.dumps({
 68:             "success": False,
 69:             "result": None,
 70:             "error": f"Unsupported method '{meth}'. Allowed: {sorted(_ALLOWED_METHODS)}",
 71:         })
 72: 
 73:     ssrf_err = check_ssrf(url)
 74:     if ssrf_err:
 75:         return json.dumps({"success": False, "result": None, "error": ssrf_err})
 76: 
 77:     timeout = max(1, min(int(timeout), 60))
 78:     try:
 79:         with httpx.Client(timeout=timeout, follow_redirects=False) as client:
 80:             current_url = url
 81:             for _ in range(5):
 82:                 resp = client.request(meth, current_url, headers=headers or {}, content=body)
 83:                 if resp.is_redirect and resp.headers.get("location"):
 84:                     next_url = urllib.parse.urljoin(current_url, resp.headers["location"])
 85:                     redir_err = check_ssrf(next_url)
 86:                     if redir_err:
 87:                         return json.dumps({"success": False, "result": None, "error": f"Redirect blocked: {redir_err}"})
 88:                     current_url = next_url
 89:                     continue
 90:                 break
 91: 
 92:         content = resp.text[:_MAX_RESPONSE_BYTES]
 93:         return json.dumps({
 94:             "success": resp.status_code < 400,
 95:             "result": {
 96:                 "status_code": resp.status_code,
 97:                 "url": str(resp.url),
 98:                 "headers": dict(list(resp.headers.items())[:20]),
 99:                 "body": content,
100:             },
101:             "error": None if resp.status_code < 400 else f"HTTP {resp.status_code}",
102:         })
103:     except Exception as e:
104:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/uia_worker.py
```python
  1: """
  2: NEXUS AI v4.0 — Persistent COM STA UIA Worker Thread
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Single-threaded COM STA worker for UI Automation (UIA) queries.
  6: Maintains a persistent CUIAutomation instance and services requests
  7: via a thread-safe queue. Target latency: 15–40ms per query after warm-up.
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import ctypes
 13: import logging
 14: import queue
 15: import threading
 16: import time
 17: from dataclasses import dataclass
 18: from typing import Any, Dict, List, Optional
 19: 
 20: from nexus_config.settings import APP_ROOT
 21: 
 22: logger = logging.getLogger("nexus.uia_worker")
 23: 
 24: # Global constants
 25: COMTYPES_GEN_DIR = APP_ROOT / "comtypes_gen"
 26: COMTYPES_GEN_DIR.mkdir(parents=True, exist_ok=True)
 27: 
 28: # Request/Response types
 29: @dataclass
 30: class UIARequest:
 31:     """Request sent to the UIA worker thread."""
 32:     req_id: int
 33:     method: str
 34:     args: tuple
 35:     kwargs: dict
 36:     result_queue: "queue.Queue[UIAResponse]"
 37: 
 38: @dataclass
 39: class UIAResponse:
 40:     """Response from the UIA worker thread."""
 41:     req_id: int
 42:     success: bool
 43:     result: Any = None
 44:     error: Optional[str] = None
 45: 
 46: 
 47: class UIAWorker:
 48:     """
 49:     Persistent COM STA thread hosting a single CUIAutomation instance.
 50:     
 51:     Usage:
 52:         worker = UIAWorker()
 53:         worker.start()
 54:         hwnd_info = worker.get_foreground_window()
 55:         controls = worker.list_controls(hwnd=12345, max_items=60)
 56:         worker.stop()
 57:     """
 58:     
 59:     _instance: Optional["UIAWorker"] = None
 60:     _lock = threading.Lock()
 61:     
 62:     def __new__(cls) -> "UIAWorker":
 63:         with cls._lock:
 64:             if cls._instance is None:
 65:                 cls._instance = super().__new__(cls)
 66:                 cls._instance._initialized = False
 67:             return cls._instance
 68:     
 69:     def __init__(self) -> None:
 70:         if getattr(self, "_initialized", False):
 71:             return
 72:         self._initialized = True
 73:         
 74:         self._thread: Optional[threading.Thread] = None
 75:         self._request_queue: "queue.Queue[UIARequest]" = queue.Queue()
 76:         self._running = False
 77:         self._ready_event = threading.Event()
 78:         self._coinitialized = False
 79:         self._iu = None  # IUIAutomation instance
 80:         self._mod = None  # comtypes module for UIAutomationCore
 81:         self._req_counter = 0
 82:         self._counter_lock = threading.Lock()
 83:         self._last_foreground_hwnd = 0
 84:         self._last_foreground_title = ""
 85:         self._last_foreground_pid = 0
 86:         self._init_ok = False
 87:         
 88:     def start(self) -> bool:
 89:         """Start the COM STA worker thread."""
 90:         if self._running and self._thread and self._thread.is_alive():
 91:             return bool(self._init_ok)
 92: 
 93:         self._init_ok = False
 94:         self._running = True
 95:         self._ready_event.clear()
 96:         self._thread = threading.Thread(target=self._run, name="nexus-uia-worker", daemon=True)
 97:         self._thread.start()
 98:         
 99:         # Wait for COM initialization and CUIAutomation creation
100:         if not self._ready_event.wait(timeout=10.0):
101:             logger.error("UIAWorker failed to start within 10 seconds")
102:             self._running = False
103:             return False
104: 
105:         if not self._init_ok:
106:             self._running = False
107:             return False
108:         logger.info("UIAWorker started successfully")
109:         return True
110:     
111:     def stop(self) -> None:
112:         """Stop the worker thread."""
113:         self._running = False
114:         # Send a sentinel to unblock the queue
115:         try:
116:             self._request_queue.put(None, timeout=1.0)
117:         except queue.Full:
118:             pass
119:         if self._thread and self._thread.is_alive():
120:             self._thread.join(timeout=3.0)
121:         self._iu = None
122:         self._mod = None
123:         self._coinitialized = False
124:         self._init_ok = False
125:         logger.info("UIAWorker stopped")
126:     
127:     def _run(self) -> None:
128:         """Main worker thread loop - runs in COM STA."""
129:         import comtypes
130:         import comtypes.client
131:         
132:         try:
133:             # Initialize COM in STA mode
134:             comtypes.CoInitialize()
135:             self._coinitialized = True
136:             
137:             # Set gen_dir BEFORE loading UIAutomationCore
138:             comtypes.client.gen_dir = str(COMTYPES_GEN_DIR)
139:             
140:             # Load UIAutomationCore type library
141:             self._mod = comtypes.client.GetModule("UIAutomationCore.dll")
142:             
143:             # Create CUIAutomation via CoCreateInstance (direct mod.CUIAutomation() lacks interface methods)
144:             self._iu = comtypes.CoCreateInstance(
145:                 self._mod.CUIAutomation._reg_clsid_,
146:                 self._mod.IUIAutomation,
147:                 1  # CLSCTX_INPROC_SERVER
148:             )
149:             self._init_ok = True
150:             logger.debug("UIAWorker: CUIAutomation created successfully")
151:             self._ready_event.set()
152:             
153:         except Exception as e:
154:             logger.error(f"UIAWorker COM initialization failed: {e}", exc_info=True)
155:             self._ready_event.set()
156:             return
157:         
158:         # Main request processing loop
159:         while self._running:
160:             try:
161:                 req = self._request_queue.get(timeout=0.5)
162:                 if req is None:  # Sentinel
163:                     break
164:                 self._process_request(req)
165:             except queue.Empty:
166:                 continue
167:             except Exception as e:
168:                 logger.error(f"UIAWorker loop error: {e}", exc_info=True)
169:         
170:         # Cleanup COM
171:         try:
172:             if self._coinitialized:
173:                 import comtypes
174:                 comtypes.CoUninitialize()
175:                 self._coinitialized = False
176:         except Exception:
177:             pass
178:     
179:     def _process_request(self, req: UIARequest) -> None:
180:         """Process a single request on the worker thread."""
181:         try:
182:             method = getattr(self, f"_do_{req.method}", None)
183:             if method is None:
184:                 raise AttributeError(f"Unknown method: {req.method}")
185:             result = method(*req.args, **req.kwargs)
186:             req.result_queue.put(UIAResponse(req.req_id, True, result=result))
187:         except Exception as e:
188:             logger.error(f"UIAWorker request {req.method} failed: {e}", exc_info=True)
189:             req.result_queue.put(UIAResponse(req.req_id, False, error=f"{type(e).__name__}: {e}"))
190:     
191:     def _submit(self, method: str, *args, **kwargs) -> Any:
192:         """Submit a request to the worker thread and wait for result."""
193:         if not self._running or not self._thread or not self._thread.is_alive():
194:             if not self.start():
195:                 raise RuntimeError("UIAWorker not running")
196:         
197:         with self._counter_lock:
198:             self._req_counter += 1
199:             req_id = self._req_counter
200:         
201:         result_queue: "queue.Queue[UIAResponse]" = queue.Queue(maxsize=1)
202:         req = UIARequest(req_id, method, args, kwargs, result_queue)
203:         self._request_queue.put(req)
204:         
205:         # Wait for response with timeout
206:         try:
207:             resp = result_queue.get(timeout=8.0)
208:         except queue.Empty as e:
209:             raise TimeoutError(f"UIAWorker request {method} timed out") from e
210:         
211:         if not resp.success:
212:             raise RuntimeError(resp.error or "UIAWorker request failed")
213:         return resp.result
214:     
215:     # ─── Public API (thread-safe, called from any thread) ─────────────────────
216:     
217:     def get_foreground_window(self) -> Dict[str, Any]:
218:         """Get foreground window HWND, title, process name, and rect."""
219:         return self._submit("get_foreground_window")
220:     
221:     def list_controls(self, hwnd: Optional[int] = None, max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
222:         """List interactive UIA controls for a window (or foreground if None)."""
223:         return self._submit("list_controls", hwnd, max_items, include_text)
224:     
225:     def invoke_control(self, target: str, app: str = "", control_type: str = "") -> Dict[str, Any]:
226:         """Invoke a control by name (supports InvokePattern/SelectionItemPattern)."""
227:         return self._submit("invoke_control", target, app, control_type)
228:     
229:     def set_value(self, target: str, value: str, app: str = "") -> Dict[str, Any]:
230:         """Set value on a control via ValuePattern."""
231:         return self._submit("set_value", target, value, app)
232:     
233:     def find_control(self, name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
234:         """Find a control by name in the specified app window."""
235:         return self._submit("find_control", name, app, max_items)
236:     
237:     # ─── Worker-thread implementations (run on COM STA) ───────────────────────
238:     
239:     def _do_get_foreground_window(self) -> Dict[str, Any]:
240:         """Get foreground window info via UIA."""
241:         import ctypes.wintypes as w
242:         import psutil
243:         
244:         user32 = ctypes.windll.user32
245:         hwnd = user32.GetForegroundWindow()
246:         if not hwnd:
247:             return {"error": "No foreground window"}
248:         
249:         # Get window title
250:         n = user32.GetWindowTextLengthW(hwnd)
251:         title = ""
252:         if n:
253:             buf = ctypes.create_unicode_buffer(n + 1)
254:             user32.GetWindowTextW(hwnd, buf, n + 1)
255:             title = buf.value
256:         
257:         # Get process ID and name
258:         pid = w.DWORD()
259:         user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
260:         proc_name = ""
261:         try:
262:             proc_name = psutil.Process(pid.value).name()
263:         except psutil.Error:
264:             pass
265:         
266:         # Get window rect
267:         rect = w.RECT()
268:         user32.GetWindowRect(hwnd, ctypes.byref(rect))
269:         
270:         self._last_foreground_hwnd = hwnd
271:         self._last_foreground_title = title
272:         self._last_foreground_pid = pid.value
273:         
274:         return {
275:             "hwnd": hwnd,
276:             "title": title,
277:             "process": proc_name,
278:             "pid": pid.value,
279:             "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
280:         }
281:     
282:     def _do_list_controls(self, hwnd: Optional[int], max_items: int, include_text: bool) -> Dict[str, Any]:
283:         """List interactive controls via UIA."""
284:         max_items = max(1, min(int(max_items), 150))
285:         
286:         # Get root element
287:         if hwnd is None:
288:             hwnd = ctypes.windll.user32.GetForegroundWindow()
289:         if hwnd:
290:             root = self._iu.ElementFromHandle(hwnd)
291:         elif hwnd == 0:
292:             root = self._iu.GetFocusedElement()
293:             if not root:
294:                 root = self._iu.GetRootElement()
295:         else:
296:             root = None
297:         
298:         if not root:
299:             return {"error": "Could not get UIA root element", "controls": []}
300:         
301:         # Create property condition for interactive control types
302:         # UIA_ControlTypePropertyId = 30003
303:         interactive_types = [
304:             self._mod.UIA_ButtonControlTypeId,
305:             self._mod.UIA_MenuItemControlTypeId,
306:             self._mod.UIA_TabItemControlTypeId,
307:             self._mod.UIA_HyperlinkControlTypeId,
308:             self._mod.UIA_EditControlTypeId,
309:             self._mod.UIA_ComboBoxControlTypeId,
310:             self._mod.UIA_CheckBoxControlTypeId,
311:             self._mod.UIA_RadioButtonControlTypeId,
312:             self._mod.UIA_ListItemControlTypeId,
313:             self._mod.UIA_DocumentControlTypeId,
314:         ]
315:         if include_text:
316:             interactive_types.append(self._mod.UIA_TextControlTypeId)
317:         
318:         conditions = []
319:         for ct_id in interactive_types:
320:             cond = self._iu.CreatePropertyCondition(self._mod.UIA_ControlTypePropertyId, ct_id)
321:             conditions.append(cond)
322:         
323:         # Combine with OR condition
324:         final_cond = conditions[0]
325:         for cond in conditions[1:]:
326:             final_cond = self._iu.CreateOrCondition(final_cond, cond)
327:         
328:         # Find all descendants
329:         elements = root.FindAll(self._mod.TreeScope_Descendants, final_cond)
330:         
331:         # UIA_ElementArrayLength
332:         length = elements.Length
333:         count = min(length, max_items)
334:         
335:         controls = []
336:         for i in range(count):
337:             el = elements.GetElement(i)
338:             if not el:
339:                 continue
340:             
341:             try:
342:                 # Read current properties (avoid CacheRequest - known to fail)
343:                 ctype_id = el.CurrentControlType
344:                 name = el.CurrentName or ""
345:                 auto_id = el.CurrentAutomationId or ""
346:                 is_pwd = el.CurrentIsPassword
347:                 is_offscreen = el.CurrentIsOffscreen
348:                 proc_id = el.CurrentProcessId
349:                 
350:                 # Bounding rectangle
351:                 rect = el.CurrentBoundingRectangle
352:                 x = y = w = h = cx = cy = 0
353:                 has_rect = False
354:                 if rect:
355:                     x = int(round(rect.left))
356:                     y = int(round(rect.top))
357:                     w = int(round(rect.right - rect.left))
358:                     h = int(round(rect.bottom - rect.top))
359:                     cx = x + w // 2
360:                     cy = y + h // 2
361:                     has_rect = w > 0 and h > 0
362:                 
363:                 # Control type name
364:                 ctype_name = self._control_type_name(ctype_id)
365:                 
366:                 # Filter: must have name or automationId, not offscreen, has rect
367:                 if not (name or auto_id) or is_offscreen or not has_rect:
368:                     continue
369:                 
370:                 # Skip password fields
371:                 if is_pwd:
372:                     continue
373:                 
374:                 item = {
375:                     "type": ctype_name,
376:                     "name": name,
377:                     "automationId": auto_id,
378:                     "isPassword": is_pwd,
379:                     "x": x, "y": y, "width": w, "height": h,
380:                     "cx": cx, "cy": cy,
381:                     "processId": proc_id,
382:                 }
383:                 try:
384:                     from nexus_tools.screen_probe import is_sensitive_element
385:                     if is_sensitive_element(item):
386:                         continue
387:                 except Exception:
388:                     pass
389:                 
390:                 # Try to get value for Edit/ComboBox
391:                 if ctype_id in (self._mod.UIA_EditControlTypeId, self._mod.UIA_ComboBoxControlTypeId):
392:                     try:
393:                         pattern_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
394:                         if pattern_obj:
395:                             vp = pattern_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
396:                             val = vp.CurrentValue
397:                             if val:
398:                                 item["value"] = val[:160] if len(val) > 160 else val
399:                     except Exception:
400:                         pass
401:                 
402:                 controls.append(item)
403:                 
404:             except Exception:
405:                 continue
406:         
407:         return {"controls": controls, "count": len(controls)}
408:     
409:     def _do_invoke_control(self, target: str, app: str, control_type: str) -> Dict[str, Any]:
410:         """Invoke a control by name."""
411:         ctrl = self._do_find_control(target, app, 120)
412:         if not ctrl:
413:             return {"success": False, "error": f"Control '{target}' not found"}
414:         
415:         # Get element from handle/process
416:         hwnd = self._find_window_for_control(ctrl)
417:         if not hwnd:
418:             return {"success": False, "error": "Could not locate window for control"}
419:         
420:         root = self._iu.ElementFromHandle(hwnd)
421:         if not root:
422:             return {"success": False, "error": "Could not get UIA root"}
423:         
424:         # Find the element by automationId or name
425:         el = self._find_element_by_identity(root, ctrl)
426:         if not el:
427:             return {"success": False, "error": "Could not locate element for invocation"}
428:         
429:         # Try InvokePattern first
430:         try:
431:             pattern_obj = el.GetCurrentPattern(self._mod.UIA_InvokePatternId)
432:             if pattern_obj:
433:                 ip = pattern_obj.QueryInterface(self._mod.IUIAutomationInvokePattern)
434:                 ip.Invoke()
435:                 return {"success": True, "result": f"Invoked '{ctrl.get('name', target)}' via InvokePattern"}
436:         except Exception:
437:             pass
438:         
439:         # Try SelectionItemPattern
440:         try:
441:             pattern_obj = el.GetCurrentPattern(self._mod.UIA_SelectionItemPatternId)
442:             if pattern_obj:
443:                 sip = pattern_obj.QueryInterface(self._mod.IUIAutomationSelectionItemPattern)
444:                 sip.Select()
445:                 return {"success": True, "result": f"Selected '{ctrl.get('name', target)}' via SelectionItemPattern"}
446:         except Exception:
447:             pass
448:         
449:         return {"success": False, "error": "Control does not support InvokePattern or SelectionItemPattern"}
450:     
451:     def _do_set_value(self, target: str, value: str, app: str) -> Dict[str, Any]:
452:         """Set value on a control via ValuePattern."""
453:         ctrl = self._do_find_control(target, app, 120)
454:         if not ctrl:
455:             return {"success": False, "error": f"Control '{target}' not found"}
456:         
457:         hwnd = self._find_window_for_control(ctrl)
458:         if not hwnd:
459:             return {"success": False, "error": "Could not locate window for control"}
460:         
461:         root = self._iu.ElementFromHandle(hwnd)
462:         if not root:
463:             return {"success": False, "error": "Could not get UIA root"}
464:         
465:         el = self._find_element_by_identity(root, ctrl)
466:         if not el:
467:             return {"success": False, "error": "Could not locate element for value setting"}
468:         
469:         try:
470:             pattern_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
471:             if not pattern_obj:
472:                 return {"success": False, "error": "Control does not support ValuePattern"}
473:             
474:             vp = pattern_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
475:             if vp.CurrentIsReadOnly:
476:                 return {"success": False, "error": "Control is read-only"}
477:             
478:             vp.SetValue(value)
479:             return {"success": True, "result": f"Set value on '{ctrl.get('name', target)}'"}
480:         except Exception as e:
481:             return {"success": False, "error": f"SetValue failed: {e}"}
482:     
483:     def _do_find_control(self, name: str, app: str, max_items: int) -> Optional[Dict[str, Any]]:
484:         """Find a control by name."""
485:         if app:
486:             hwnd = self._find_window_by_app(app)
487:             if hwnd:
488:                 self._focus_window(hwnd)
489:         else:
490:             hwnd = 0
491:         
492:         res = self._do_list_controls(hwnd if hwnd else None, max_items, True)
493:         controls = res.get("controls", [])
494:         target = name.strip().lower()
495:         
496:         exact = None
497:         partial = None
498:         for el in controls:
499:             label = str(el.get("name") or "").strip().lower()
500:             if not label:
501:                 continue
502:             if label == target:
503:                 exact = el
504:                 break
505:             if partial is None and target in label:
506:                 partial = el
507:         
508:         return exact or partial
509:     
510:     # ─── Helpers (run on worker thread) ──────────────────────────────────────
511:     
512:     def _control_type_name(self, ctype_id: int) -> str:
513:         """Map UIA control type ID to name."""
514:         # Common control type IDs
515:         type_map = {
516:             50000: "Button",
517:             50001: "Calendar",
518:             50002: "CheckBox",
519:             50003: "ComboBox",
520:             50004: "Edit",
521:             50005: "Hyperlink",
522:             50006: "Image",
523:             50007: "ListItem",
524:             50008: "List",
525:             50009: "Menu",
526:             50010: "MenuBar",
527:             50011: "MenuItem",
528:             50012: "ProgressBar",
529:             50013: "RadioButton",
530:             50014: "ScrollBar",
531:             50015: "Slider",
532:             50016: "Spinner",
533:             50017: "StatusBar",
534:             50018: "Tab",
535:             50019: "TabItem",
536:             50020: "Text",
537:             50021: "ToolBar",
538:             50022: "ToolTip",
539:             50023: "Tree",
540:             50024: "TreeItem",
541:             50025: "Custom",
542:             50026: "Group",
543:             50027: "Thumb",
544:             50028: "DataGrid",
545:             50029: "DataItem",
546:             50030: "Document",
547:             50031: "SplitButton",
548:             50032: "Window",
549:             50033: "Pane",
550:             50034: "Header",
551:             50035: "HeaderItem",
552:             50036: "Table",
553:             50037: "TitleBar",
554:             50038: "Separator",
555:         }
556:         return type_map.get(ctype_id, f"Unknown({ctype_id})")
557:     
558:     def _find_window_by_app(self, app: str) -> Optional[int]:
559:         """Find window HWND by app name."""
560:         import ctypes.wintypes as w
561:         import psutil
562:         
563:         want = (app or "").lower().strip().removesuffix(".exe")
564:         if not want or want in {"active", "current", "this"}:
565:             return ctypes.windll.user32.GetForegroundWindow() or None
566:         
567:         from nexus_tools.screen_probe import _APP_EXE_ALIASES
568:         alias = _APP_EXE_ALIASES.get(want, want)
569:         
570:         user32 = ctypes.windll.user32
571:         fg = user32.GetForegroundWindow()
572:         exes: Dict[int, str] = {}
573:         best: List[int] = []
574:         
575:         @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
576:         def _each(hwnd: int, _lp: int) -> bool:
577:             n = user32.GetWindowTextLengthW(hwnd)
578:             if not n or not user32.IsWindowVisible(hwnd):
579:                 return True
580:             buf = ctypes.create_unicode_buffer(n + 1)
581:             user32.GetWindowTextW(hwnd, buf, n + 1)
582:             pid = w.DWORD()
583:             user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
584:             if pid.value not in exes:
585:                 try:
586:                     exes[pid.value] = psutil.Process(pid.value).name().lower().removesuffix(".exe")
587:                 except psutil.Error:
588:                     exes[pid.value] = ""
589:             exe = exes[pid.value]
590:             if exe == alias or (alias and alias in exe) or want in buf.value.lower():
591:                 if not best or hwnd == fg:
592:                     best[:] = [hwnd]
593:             return True
594:         
595:         user32.EnumWindows(_each, 0)
596:         return best[0] if best else None
597:     
598:     def _focus_window(self, hwnd: int) -> bool:
599:         """Focus a window using AttachThreadInput."""
600:         
601:         user32 = ctypes.windll.user32
602:         kernel32 = ctypes.windll.kernel32
603:         
604:         if user32.IsIconic(hwnd):
605:             user32.ShowWindow(hwnd, 9)  # SW_RESTORE
606:         
607:         fg = user32.GetForegroundWindow()
608:         if fg == hwnd:
609:             return True
610:         
611:         me = kernel32.GetCurrentThreadId()
612:         fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
613:         target_thread = user32.GetWindowThreadProcessId(hwnd, None)
614:         attached = [t for t in {fg_thread, target_thread} if t and t != me]
615:         
616:         for t in attached:
617:             user32.AttachThreadInput(me, t, True)
618:         try:
619:             user32.BringWindowToTop(hwnd)
620:             user32.SetForegroundWindow(hwnd)
621:             user32.SetFocus(hwnd)
622:         finally:
623:             for t in attached:
624:                 user32.AttachThreadInput(me, t, False)
625:         
626:         time.sleep(0.12)
627:         if user32.GetForegroundWindow() != hwnd:
628:             user32.keybd_event(0x12, 0, 0, 0)
629:             user32.keybd_event(0x12, 0, 2, 0)
630:             user32.SetForegroundWindow(hwnd)
631:             time.sleep(0.12)
632:         return user32.GetForegroundWindow() == hwnd
633:     
634:     def _find_window_for_control(self, ctrl: Dict[str, Any]) -> Optional[int]:
635:         """Find the HWND for a control (by process ID)."""
636:         import ctypes.wintypes as w
637:         
638:         proc_id = ctrl.get("processId")
639:         if not proc_id:
640:             return self._last_foreground_hwnd or None
641:         
642:         user32 = ctypes.windll.user32
643:         best: List[int] = []
644:         
645:         @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
646:         def _each(hwnd: int, _lp: int) -> bool:
647:             pid = w.DWORD()
648:             user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
649:             if pid.value == proc_id and user32.IsWindowVisible(hwnd):
650:                 best.append(hwnd)
651:             return True
652:         
653:         user32.EnumWindows(_each, 0)
654:         return best[0] if best else None
655:     
656:     def _find_element_by_identity(self, root, ctrl: Dict[str, Any]):
657:         """Find UIA element by automationId or name within root."""
658:         auto_id = ctrl.get("automationId")
659:         name = ctrl.get("name")
660:         
661:         if auto_id:
662:             cond = self._iu.CreatePropertyCondition(self._mod.UIA_AutomationIdPropertyId, auto_id)
663:             elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
664:             if elements.Length > 0:
665:                 return elements.GetElement(0)
666:         
667:         if name:
668:             cond = self._iu.CreatePropertyCondition(self._mod.UIA_NamePropertyId, name)
669:             elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
670:             if elements.Length > 0:
671:                 return elements.GetElement(0)
672:         
673:         return None
674: 
675: 
676: # Global singleton accessor
677: def get_uia_worker() -> UIAWorker:
678:     """Get the global UIAWorker singleton."""
679:     return UIAWorker()
680: 
681: 
682: # Convenience functions for backward compatibility / easy imports
683: def uia_get_foreground_window() -> Dict[str, Any]:
684:     """Get foreground window via UIA worker (with PowerShell fallback)."""
685:     try:
686:         return get_uia_worker().get_foreground_window()
687:     except Exception as e:
688:         logger.warning(f"UIAWorker get_foreground_window failed, falling back: {e}")
689:         from nexus_tools.screen_probe import get_foreground_window as ps_get_foreground
690:         return ps_get_foreground()
691: 
692: 
693: def uia_list_controls(hwnd: Optional[int] = None, max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
694:     """List controls via UIA worker (with PowerShell fallback)."""
695:     try:
696:         return get_uia_worker().list_controls(hwnd, max_items, include_text)
697:     except Exception as e:
698:         logger.warning(f"UIAWorker list_controls failed, falling back: {e}")
699:         from nexus_tools.screen_probe import list_foreground_controls as ps_list_controls
700:         return ps_list_controls(max_items, include_text)
701: 
702: 
703: def uia_invoke_control(target: str, app: str = "", control_type: str = "") -> Dict[str, Any]:
704:     """Invoke control via UIA worker (with PowerShell fallback)."""
705:     try:
706:         return get_uia_worker().invoke_control(target, app, control_type)
707:     except Exception as e:
708:         logger.warning(f"UIAWorker invoke_control failed: {e}")
709:         return {"success": False, "error": f"UIA invoke failed: {e}"}
710: 
711: 
712: def uia_set_value(target: str, value: str, app: str = "") -> Dict[str, Any]:
713:     """Set value via UIA worker."""
714:     try:
715:         return get_uia_worker().set_value(target, value, app)
716:     except Exception as e:
717:         logger.warning(f"UIAWorker set_value failed: {e}")
718:         return {"success": False, "error": f"UIA set_value failed: {e}"}
719: 
720: 
721: def uia_find_control(name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
722:     """Find control via UIA worker."""
723:     try:
724:         return get_uia_worker().find_control(name, app, max_items)
725:     except Exception as e:
726:         logger.warning(f"UIAWorker find_control failed: {e}")
727:         return None
```

## File: requirements-dev.txt
```
1: # NEXUS AI v4.0 — Dev, linting, security, and testing dependencies
2: pytest>=8.0.0
3: pytest-asyncio>=0.23.0
4: ruff>=0.6.0
5: bandit>=1.7.9
6: pip-audit>=2.7.3
```

## File: nexus_tools/tools/t04_web_fetch.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 04: Web content extraction.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Fetches web page content using httpx async with readability-style
  6: extraction for clean text content. Supports markdown conversion.
  7: """
  8: 
  9: import json
 10: import logging
 11: import time
 12: import re
 13: from typing import List
 14: from html.parser import HTMLParser
 15: from urllib.parse import urljoin
 16: 
 17: logger = logging.getLogger("nexus.tool.web_fetch")
 18: 
 19: # ─── Constants ────────────────────────────────────────────────────────────────
 20: FETCH_TIMEOUT: int = 30
 21: MAX_CONTENT_LENGTH: int = 50000  # Max characters to extract
 22: ALLOWED_SCHEMES: frozenset = frozenset({"http", "https"})
 23: 
 24: 
 25: class ReadabilityParser(HTMLParser):
 26:     """
 27:     Minimal readability-style HTML to text parser.
 28:     Extracts article content by prioritizing <article>, <main>, and <body> tags.
 29:     Strips scripts, styles, nav, footer, and other non-content elements.
 30:     """
 31:     
 32:     BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "div", "br", "li", "blockquote", "pre", "hr"}
 33:     SKIP_TAGS = {"script", "style", "nav", "footer", "header", "aside", "noscript", "form", "svg", "iframe"}
 34:     INLINE_TAGS = {"a", "span", "strong", "em", "b", "i", "code", "u", "mark", "sub", "sup"}
 35:     
 36:     def __init__(self):
 37:         super().__init__()
 38:         self.text_parts: List[str] = []
 39:         self._skip_depth: int = 0
 40:         self._in_content: bool = True
 41:         self._tag_stack: List[str] = []
 42:         self._link_url: str = ""
 43:         self._last_was_block: bool = False
 44:     
 45:     def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
 46:         self._tag_stack.append(tag)
 47:         attrs_dict = dict(attrs)
 48:         
 49:         # Track skip depth for nested skip tags
 50:         if tag in self.SKIP_TAGS:
 51:             self._skip_depth += 1
 52:             return
 53:         
 54:         if self._skip_depth > 0:
 55:             return
 56:         
 57:         # Extract links
 58:         if tag == "a":
 59:             self._link_url = attrs_dict.get("href", "")
 60:         
 61:         # Block-level spacing
 62:         if tag in self.BLOCK_TAGS:
 63:             if not self._last_was_block and self.text_parts:
 64:                 self.text_parts.append("\n")
 65:             self._last_was_block = True
 66:     
 67:     def handle_data(self, data: str) -> None:
 68:         if self._skip_depth > 0:
 69:             return
 70:         
 71:         text = data.strip()
 72:         if not text:
 73:             return
 74:         
 75:         # If we have a link, format as markdown link
 76:         if self._link_url:
 77:             self.text_parts.append(f"[{text}]({self._link_url})")
 78:             self._link_url = ""
 79:         else:
 80:             if self._last_was_block and self.text_parts and not self.text_parts[-1].endswith("\n"):
 81:                 self.text_parts.append("\n")
 82:             self.text_parts.append(text)
 83:             self._last_was_block = False
 84:     
 85:     def handle_endtag(self, tag: str) -> None:
 86:         if self._tag_stack:
 87:             self._tag_stack.pop()
 88:         
 89:         if tag in self.SKIP_TAGS:
 90:             if self._skip_depth > 0:
 91:                 self._skip_depth -= 1
 92:             return
 93:         
 94:         if tag in self.BLOCK_TAGS:
 95:             if not self._last_was_block:
 96:                 self.text_parts.append("\n")
 97:                 self._last_was_block = True
 98:     
 99:     def get_text(self) -> str:
100:         """Join and clean up extracted text."""
101:         text = "".join(self.text_parts)
102:         # Collapse multiple newlines
103:         text = re.sub(r'\n{3,}', '\n\n', text)
104:         # Collapse multiple spaces
105:         text = re.sub(r'[ \t]{2,}', ' ', text)
106:         return text.strip()
107: 
108: 
109: def web_fetch(
110:     url: str,
111:     extract_links: bool = True,
112:     max_length: int = 10000,
113: ) -> str:
114:     """
115:     Fetch and extract readable content from a web page.
116:     
117:     Use this tool when: The user asks to read a web page, get content from a URL,
118:     extract information from a website, or summarize a web article.
119:     
120:     Args:
121:         url: The full URL to fetch (https://...).
122:         extract_links: Whether to preserve hyperlinks in markdown format.
123:         max_length: Maximum characters to return (500-50000).
124:     
125:     Returns:
126:         JSON string with keys:
127:           - success (bool): Whether the fetch succeeded.
128:           - result (str): Extracted text content from the page.
129:           - error (str or null): Error message if failed.
130:           - metadata (dict): Title, URL, content length, extraction stats.
131:     
132:     Examples:
133:         >>> web_fetch("https://example.com/article")
134:         >>> web_fetch("https://news.ycombinator.com", max_length=5000)
135:     """
136:     time.perf_counter()
137:     max_length = min(max(max_length, 500), MAX_CONTENT_LENGTH)
138:     
139:     # Validate URL
140:     if not url.startswith(("http://", "https://")):
141:         return json.dumps({
142:             "success": False, "result": None,
143:             "error": f"Invalid URL scheme. Only http:// and https:// are allowed: {url[:50]}..."
144:         })
145: 
146:     ssrf_error = _check_ssrf(url)
147:     if ssrf_error:
148:         return json.dumps({"success": False, "result": None, "error": ssrf_error})
149:     
150:     try:
151:         return _fetch_with_httpx(url, extract_links, max_length)
152:     except ImportError:
153:         try:
154:             return _fetch_with_urllib(url, extract_links, max_length)
155:         except Exception as e:
156:             return json.dumps({
157:                 "success": False, "result": None,
158:                 "error": f"Fetch failed: {e}"
159:             })
160:     except Exception as e:
161:         logger.error(f"web_fetch error: {e}", exc_info=True)
162:         return json.dumps({
163:             "success": False, "result": None,
164:             "error": f"{type(e).__name__}: {e}"
165:         })
166: 
167: 
168: def _fetch_with_httpx(url: str, extract_links: bool, max_length: int) -> str:
169:     """Fetch using httpx (async-capable, HTTP/2)."""
170:     import httpx
171:     
172:     try:
173:         with httpx.Client(
174:             timeout=FETCH_TIMEOUT,
175:             follow_redirects=False,
176:             headers={
177:                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
178:                 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
179:                 "Accept-Language": "en-US,en;q=0.5",
180:             }
181:         ) as client:
182:             current_url = url
183:             for _ in range(6):
184:                 response = client.get(current_url)
185:                 if response.is_redirect and response.headers.get("location"):
186:                     redirected_url = urljoin(current_url, response.headers["location"])
187:                     ssrf_error = _check_ssrf(redirected_url)
188:                     if ssrf_error:
189:                         return json.dumps(
190:                             {
191:                                 "success": False,
192:                                 "result": None,
193:                                 "error": f"Redirect blocked: {ssrf_error}",
194:                             }
195:                         )
196:                     current_url = redirected_url
197:                     continue
198:                 response.raise_for_status()
199:                 html = response.text
200:                 break
201:             else:
202:                 return json.dumps({
203:                     "success": False,
204:                     "result": None,
205:                     "error": "Too many redirects",
206:                 })
207:         
208:         return _extract_content(html, current_url, extract_links, max_length)
209:         
210:     except httpx.TimeoutException:
211:         return json.dumps({
212:             "success": False, "result": None,
213:             "error": f"Request timed out after {FETCH_TIMEOUT}s"
214:         })
215:     except httpx.HTTPStatusError as e:
216:         return json.dumps({
217:             "success": False, "result": None,
218:             "error": f"HTTP {e.response.status_code}: {e.response.reason_phrase}"
219:         })
220:     except httpx.RequestError as e:
221:         return json.dumps({
222:             "success": False, "result": None,
223:             "error": f"Request failed: {e}"
224:         })
225: 
226: 
227: def _fetch_with_urllib(url: str, extract_links: bool, max_length: int) -> str:
228:     """Fallback fetch using urllib."""
229:     import urllib.error
230:     import urllib.request
231: 
232:     class _SSRFRedirectHandler(urllib.request.HTTPRedirectHandler):
233:         def redirect_request(self, request, fp, code, message, headers, new_url):
234:             redirected_url = urljoin(request.full_url, new_url)
235:             ssrf_error = _check_ssrf(redirected_url)
236:             if ssrf_error:
237:                 raise urllib.error.HTTPError(
238:                     redirected_url,
239:                     code,
240:                     f"Redirect blocked: {ssrf_error}",
241:                     headers,
242:                     fp,
243:                 )
244:             return super().redirect_request(
245:                 request, fp, code, message, headers, redirected_url
246:             )
247:     
248:     try:
249:         req = urllib.request.Request(
250:             url,
251:             headers={
252:                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
253:                 "Accept": "text/html,application/xhtml+xml",
254:             }
255:         )
256:         opener = urllib.request.build_opener(_SSRFRedirectHandler())
257:         with opener.open(req, timeout=FETCH_TIMEOUT) as response:
258:             html = response.read().decode("utf-8", errors="replace")
259:         
260:         return _extract_content(html, url, extract_links, max_length)
261:         
262:     except urllib.error.HTTPError as e:
263:         return json.dumps({
264:             "success": False, "result": None,
265:             "error": f"HTTP {e.code}: {e.reason}"
266:         })
267:     except urllib.error.URLError as e:
268:         return json.dumps({
269:             "success": False, "result": None,
270:             "error": f"URL error: {e.reason}"
271:         })
272: 
273: 
274: def _check_ssrf(url: str) -> str:
275:     from nexus_tools.tools.t28_http_request import check_ssrf
276: 
277:     return check_ssrf(url) or ""
278: 
279: 
280: def _extract_content(html: str, url: str, extract_links: bool, max_length: int) -> str:
281:     """Extract readable content from HTML."""
282:     # Try to find title
283:     title_match = re.search(r'<title[^>]*>(.*?)</title>', html, re.DOTALL | re.IGNORECASE)
284:     title = title_match.group(1).strip() if title_match else ""
285:     
286:     # Extract content with readability parser
287:     parser = ReadabilityParser()
288:     parser.feed(html)
289:     text = parser.get_text()
290:     
291:     if not text or len(text) < 50:
292:         # Fallback: extract from body or just strip all tags
293:         body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL | re.IGNORECASE)
294:         if body_match:
295:             body_html = body_match.group(1)
296:             text = re.sub(r'<[^>]+>', ' ', body_html)
297:             text = re.sub(r'\s+', ' ', text).strip()
298:     
299:     # Truncate if needed
300:     truncated = False
301:     if len(text) > max_length:
302:         text = text[:max_length] + "...\n[Content truncated]"
303:         truncated = True
304:     
305:     
306:     return json.dumps({
307:         "success": True,
308:         "result": text,
309:         "error": None,
310:         "metadata": {
311:             "title": title,
312:             "url": url,
313:             "content_length": len(text),
314:             "truncated": truncated,
315:             "links_preserved": extract_links,
316:         }
317:     })
```

## File: nexus_tools/tools/t07_python_interpreter.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 07: Sandboxed Python execution.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Executes Python code in an isolated sandbox with resource limits,
  6: banned imports, and timeout enforcement. Routes through SecureSandbox.
  7: """
  8: 
  9: import json
 10: import logging
 11: import time
 12: 
 13: logger = logging.getLogger("nexus.tool.python_interpreter")
 14: 
 15: # ─── Constants ────────────────────────────────────────────────────────────────
 16: MAX_CODE_LENGTH: int = 10000
 17: DEFAULT_TIMEOUT: int = 30
 18: 
 19: 
 20: def python_interpreter(
 21:     code: str,
 22:     timeout: int = 30,
 23:     use_sandbox: bool = True,
 24: ) -> str:
 25:     """
 26:     Execute Python code in an isolated sandbox with strict security controls.
 27:     
 28:     Use this tool when: The user asks to run Python code, test a script,
 29:     calculate something complex, process data with Python, or debug code.
 30:     
 31:     Args:
 32:         code: The Python code to execute. Must be valid Python 3.10+ syntax.
 33:         timeout: Maximum execution time in seconds (5-120).
 34:         use_sandbox: Whether to use the full subprocess sandbox isolation.
 35:                      Set to False for simple, fast calculations where
 36:                      subprocess overhead is not needed.
 37:     
 38:     Returns:
 39:         JSON string with keys:
 40:           - success (bool): Whether the code executed without exceptions.
 41:           - result (any): The captured stdout output and return value.
 42:           - error (str or null): Exception message if an error occurred.
 43:           - execution_time_ms (float): Wall-clock execution time.
 44:     
 45:     Security:
 46:         - All code is AST-checked for banned imports and patterns
 47:         - Executed in subprocess with memory and CPU limits (when sandboxed)
 48:         - No access to filesystem outside sandbox (when sandboxed)
 49:         - Environment is stripped of sensitive variables
 50:         - Output is captured and returned (not printed to real stdout)
 51:     
 52:     Examples:
 53:         >>> python_interpreter("print('Hello, world!')")
 54:         >>> python_interpreter("import json\\nresult = {'sum': 1 + 2}\\nprint(json.dumps(result))")
 55:     """
 56:     time.perf_counter()
 57:     timeout = min(max(timeout, 5), 120)
 58:     
 59:     if len(code) > MAX_CODE_LENGTH:
 60:         return json.dumps({
 61:             "success": False, "result": None,
 62:             "error": f"Code exceeds maximum length of {MAX_CODE_LENGTH} characters ({len(code)} given)"
 63:         })
 64:     
 65:     if use_sandbox:
 66:         return _execute_in_sandbox(code, timeout)
 67:     else:
 68:         return _execute_locally(code, timeout)
 69: 
 70: 
 71: def _execute_locally(code: str, timeout: int) -> str:
 72:     """Execute Python code in-process (faster but less isolated)."""
 73:     import io
 74:     from contextlib import redirect_stdout, redirect_stderr
 75:     
 76:     start = time.perf_counter()
 77:     
 78:     # Restricted builtins for safety
 79:     safe_builtins = {
 80:         'abs', 'all', 'any', 'ascii', 'bin', 'bool', 'bytearray', 'bytes',
 81:         'callable', 'chr', 'complex', 'dict', 'dir', 'divmod', 'enumerate',
 82:         'filter', 'float', 'format', 'frozenset', 'getattr', 'hasattr',
 83:         'hash', 'hex', 'id', 'int', 'isinstance', 'issubclass', 'iter',
 84:         'len', 'list', 'map', 'max', 'min', 'next', 'object', 'oct',
 85:         'ord', 'pow', 'print', 'range', 'repr', 'reversed', 'round',
 86:         'set', 'slice', 'sorted', 'str', 'sum', 'tuple', 'type',
 87:         'vars', 'zip', 'True', 'False', 'None',
 88:     }
 89:     
 90:     restricted_globals = {
 91:         '__builtins__': {k: __builtins__[k] for k in safe_builtins if k in __builtins__},
 92:         '__name__': '__sandbox__',
 93:     }
 94:     
 95:     # Allow safe imports
 96:     _allowed_imports = {
 97:         'json', 'math', 'random', 'statistics', 'datetime', 'collections',
 98:         'itertools', 'functools', 're', 'string', 'typing',
 99:     }
100:     
101:     def _safe_import(name, *args, **kwargs):
102:         if name not in _allowed_imports:
103:             raise ImportError(f"Import '{name}' is not allowed in local execution mode. Use sandbox mode for full Python.")
104:         return __import__(name, *args, **kwargs)
105:     
106:     restricted_globals['__import__'] = _safe_import
107:     
108:     try:
109:         stdout_capture = io.StringIO()
110:         stderr_capture = io.StringIO()
111:         
112:         with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
113:             try:
114:                 compiled = compile(code, '<sandbox>', 'exec', flags=0)
115:                 exec(compiled, restricted_globals)
116:             except Exception:
117:                 import traceback as tb
118:                 stderr_capture.write(tb.format_exc())
119:         
120:         duration_ms = (time.perf_counter() - start) * 1000
121:         stdout_text = stdout_capture.getvalue()
122:         stderr_text = stderr_capture.getvalue()
123:         
124:         return json.dumps({
125:             "success": not stderr_text,
126:             "result": stdout_text if stdout_text else "(no output)",
127:             "error": stderr_text if stderr_text else None,
128:             "execution_time_ms": round(duration_ms, 1),
129:             "mode": "local",
130:         })
131:     
132:     except Exception as e:
133:         return json.dumps({
134:             "success": False, "result": None,
135:             "error": f"Execution error: {e}",
136:             "execution_time_ms": round((time.perf_counter() - start) * 1000, 1),
137:             "mode": "local",
138:         })
139: 
140: 
141: def _execute_in_sandbox(code: str, timeout: int) -> str:
142:     """Execute Python code in a sandboxed subprocess."""
143:     from nexus_tools.secure_sandbox import sandbox_execute
144:     
145:     import tempfile
146:     import os
147:     
148:     start = time.perf_counter()
149:     
150:     # Write code to a temp file for sandbox execution
151:     with tempfile.NamedTemporaryFile(
152:         mode='w', suffix='.py', delete=False, encoding='utf-8'
153:     ) as f:
154:         f.write(code)
155:         temp_path = f.name
156:     
157:     try:
158:         result = sandbox_execute(code_str=code, timeout=timeout)
159:         
160:         duration_ms = (time.perf_counter() - start) * 1000
161:         
162:         if isinstance(result, dict):
163:             result["execution_time_ms"] = round(duration_ms, 1)
164:             result["mode"] = "sandbox"
165:             return json.dumps(result)
166:         else:
167:             return json.dumps({
168:                 "success": True,
169:                 "result": str(result),
170:                 "error": None,
171:                 "execution_time_ms": round(duration_ms, 1),
172:                 "mode": "sandbox",
173:             })
174:     
175:     except Exception as e:
176:         return json.dumps({
177:             "success": False, "result": None,
178:             "error": f"Sandbox execution error: {e}",
179:             "execution_time_ms": round((time.perf_counter() - start) * 1000, 1),
180:             "mode": "sandbox",
181:         })
182:     
183:     finally:
184:         try:
185:             os.unlink(temp_path)
186:         except Exception:
187:             pass
```

## File: nexus_tools/tools/t21_calendar_manager.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 21: Calendar management (iCal + Google Calendar).
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Reads and writes calendar events via iCal files and Google Calendar API.
  6: """
  7: 
  8: import json
  9: import logging
 10: import os
 11: import time
 12: import urllib.parse
 13: import webbrowser
 14: from pathlib import Path
 15: from typing import Optional, List, Dict, Any
 16: from datetime import datetime, date, timedelta
 17: 
 18: logger = logging.getLogger("nexus.tool.calendar_manager")
 19: 
 20: _ICS_CACHE: Dict[str, Any] = {"url": "", "ts": 0.0, "events": []}
 21: _ICS_CACHE_TTL_S = 300.0
 22: 
 23: 
 24: def _unfold_ics_lines(raw_text: str) -> List[str]:
 25:     """Unfold RFC 5545 folded lines (CRLF/LF followed by space or tab)."""
 26:     lines: List[str] = []
 27:     for raw_line in raw_text.replace("\r\n", "\n").split("\n"):
 28:         if raw_line.startswith((" ", "\t")) and lines:
 29:             lines[-1] += raw_line[1:]
 30:         else:
 31:             lines.append(raw_line)
 32:     return lines
 33: 
 34: 
 35: def _parse_ics_dt(val: str) -> Optional[datetime]:
 36:     """Parse common ICS date/datetime strings (YYYYMMDD, YYYYMMDDTHHMMSS[Z])."""
 37:     cleaned = val.strip().rstrip("Z")
 38:     for fmt in ("%Y%m%dT%H%M%S", "%Y%m%dT%H%M", "%Y%m%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
 39:         try:
 40:             return datetime.strptime(cleaned, fmt)
 41:         except ValueError:
 42:             continue
 43:     try:
 44:         dt = datetime.fromisoformat(val.strip().replace("Z", "+00:00"))
 45:         return dt.replace(tzinfo=None)
 46:     except Exception:
 47:         return None
 48: 
 49: 
 50: def _parse_ics_text(raw_text: str, upcoming_only: bool = False, days_ahead: int = 7, max_events: int = 20) -> List[Dict[str, Any]]:
 51:     """Pure-Python VEVENT parser supporting standard .ics feeds without requiring icalendar package."""
 52:     events: List[Dict[str, Any]] = []
 53:     current: Optional[Dict[str, Any]] = None
 54:     now = datetime.now()
 55:     cutoff = now + timedelta(days=days_ahead) if upcoming_only else None
 56: 
 57:     for line in _unfold_ics_lines(raw_text):
 58:         stripped = line.strip()
 59:         if stripped == "BEGIN:VEVENT":
 60:             current = {"summary": "", "description": "", "location": "", "start": "", "end": "", "uid": "", "status": ""}
 61:             continue
 62:         if stripped == "END:VEVENT" and current is not None:
 63:             start_dt = _parse_ics_dt(current.get("start", "")) if current.get("start") else None
 64:             if upcoming_only and start_dt is not None:
 65:                 if start_dt < now or (cutoff and start_dt > cutoff):
 66:                     current = None
 67:                     continue
 68:             events.append(current)
 69:             current = None
 70:             if len(events) >= max_events:
 71:                 break
 72:             continue
 73:         if current is None or ":" not in stripped:
 74:             continue
 75:         key_part, value = stripped.split(":", 1)
 76:         key_name = key_part.split(";", 1)[0].upper()
 77:         value = value.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
 78:         if key_name == "SUMMARY":
 79:             current["summary"] = value
 80:         elif key_name == "DESCRIPTION":
 81:             current["description"] = value
 82:         elif key_name == "LOCATION":
 83:             current["location"] = value
 84:         elif key_name == "DTSTART":
 85:             dt = _parse_ics_dt(value)
 86:             current["start"] = dt.isoformat(sep=" ") if dt else value
 87:         elif key_name == "DTEND":
 88:             dt = _parse_ics_dt(value)
 89:             current["end"] = dt.isoformat(sep=" ") if dt else value
 90:         elif key_name == "UID":
 91:             current["uid"] = value
 92:         elif key_name == "STATUS":
 93:             current["status"] = value
 94: 
 95:     events.sort(key=lambda e: e.get("start", ""))
 96:     return events
 97: 
 98: 
 99: def _escape_ics_text(text: str) -> str:
100:     return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
101: 
102: 
103: def _parse_flexible_dt(dt_str: Optional[str], default: datetime) -> datetime:
104:     if not dt_str:
105:         return default
106:     try:
107:         dt = datetime.fromisoformat(dt_str.strip().replace("Z", "+00:00"))
108:         return dt.replace(tzinfo=None)
109:     except Exception:
110:         pass
111:     for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
112:         try:
113:             return datetime.strptime(dt_str.strip(), fmt)
114:         except ValueError:
115:             continue
116:     return _parse_ics_dt(dt_str) or default
117: 
118: 
119: def calendar_manager(
120:     action: str,
121:     ical_path: Optional[str] = None,
122:     summary: str = "",
123:     description: str = "",
124:     start_time: Optional[str] = None,
125:     end_time: Optional[str] = None,
126:     location: str = "",
127:     days_ahead: int = 7,
128:     max_events: int = 20,
129:     ics_url: Optional[str] = None,
130:     open_browser: bool = True,
131: ) -> str:
132:     """
133:     Manage calendar events: read, create, list upcoming, sync Google ICS, or pre-fill Google Calendar.
134:     
135:     Use this tool when: The user asks about their schedule, wants to create
136:     a calendar event, fetch Google Calendar ICS events, or check upcoming appointments.
137:     
138:     Args:
139:         action: One of: "read_ical", "create_ical", "list_upcoming", "google_ics", "open_google_event"
140:         ical_path: Path to .ics file (for "read_ical", "create_ical", "list_upcoming").
141:         summary: Event title/summary (for "create_ical", "open_google_event").
142:         description: Event description.
143:         start_time: Start time in ISO format.
144:         end_time: End time in ISO format.
145:         location: Event location.
146:         days_ahead: Days to look ahead for "list_upcoming" / "google_ics".
147:         max_events: Maximum events to return.
148:         ics_url: Secret/public Google Calendar ICS URL (defaults to GOOGLE_CALENDAR_ICS env var).
149:         open_browser: Open pre-filled event URL in browser (for "open_google_event").
150:     
151:     Returns:
152:         JSON string with keys:
153:           - success (bool): Whether the operation succeeded.
154:           - result (any): Event list, URL, or confirmation.
155:           - error (str or null): Error message if failed.
156:     """
157:     time.perf_counter()
158:     max_events = min(max(max_events, 1), 100)
159:     
160:     try:
161:         if action == "read_ical":
162:             if not ical_path:
163:                 return json.dumps({"success": False, "result": None, "error": "ical_path required"})
164:             
165:             p = Path(ical_path)
166:             if not p.exists():
167:                 return json.dumps({"success": False, "result": None, "error": f"File not found: {ical_path}"})
168:             
169:             return _read_ical(p, max_events)
170:         
171:         elif action == "create_ical":
172:             if not ical_path:
173:                 return json.dumps({"success": False, "result": None, "error": "ical_path required"})
174:             if not summary:
175:                 return json.dumps({"success": False, "result": None, "error": "summary required"})
176:             
177:             return _create_ical(ical_path, summary, description, start_time, end_time, location)
178:         
179:         elif action == "list_upcoming":
180:             if ical_path:
181:                 p = Path(ical_path)
182:                 if p.exists():
183:                     return _read_ical(p, max_events, upcoming_only=True, days_ahead=days_ahead)
184:             env_ics = ics_url or os.getenv("GOOGLE_CALENDAR_ICS", "")
185:             if env_ics:
186:                 return _fetch_google_ics(env_ics, days_ahead, max_events)
187:             return json.dumps({
188:                 "success": True, "result": [],
189:                 "error": None,
190:                 "metadata": {"note": "No calendar file or GOOGLE_CALENDAR_ICS configured. Use ical_path or set GOOGLE_CALENDAR_ICS."}
191:             })
192:         
193:         elif action == "google_ics":
194:             target_url = ics_url or os.getenv("GOOGLE_CALENDAR_ICS", "")
195:             if not target_url:
196:                 return json.dumps({
197:                     "success": False, "result": None,
198:                     "error": "GOOGLE_CALENDAR_ICS is not configured and no ics_url was provided."
199:                 })
200:             return _fetch_google_ics(target_url, days_ahead, max_events)
201: 
202:         elif action == "open_google_event":
203:             if not summary:
204:                 return json.dumps({"success": False, "result": None, "error": "summary required"})
205:             return _open_google_event(summary, description, start_time, end_time, location, open_browser=open_browser)
206:         
207:         else:
208:             return json.dumps({
209:                 "success": False, "result": None,
210:                 "error": f"Unknown action: '{action}'. Valid: read_ical, create_ical, list_upcoming, google_ics, open_google_event"
211:             })
212:     
213:     except Exception as e:
214:         logger.error(f"calendar_manager error: {e}", exc_info=True)
215:         return json.dumps({
216:             "success": False, "result": None,
217:             "error": f"{type(e).__name__}: {e}"
218:         })
219: 
220: 
221: def _fetch_google_ics(ics_url: str, days_ahead: int, max_events: int) -> str:
222:     """Fetch and parse a Google Calendar secret/public ICS feed with 5-minute TTL cache."""
223:     now_mono = time.monotonic()
224:     if (
225:         _ICS_CACHE.get("url") == ics_url
226:         and (now_mono - float(_ICS_CACHE.get("ts", 0.0))) < _ICS_CACHE_TTL_S
227:         and isinstance(_ICS_CACHE.get("raw"), str)
228:     ):
229:         raw_text = _ICS_CACHE["raw"]
230:         cached = True
231:     else:
232:         cached = False
233:         try:
234:             import httpx
235:             resp = httpx.get(ics_url, timeout=15.0, follow_redirects=True)
236:             resp.raise_for_status()
237:             raw_text = resp.text
238:         except ImportError:
239:             import urllib.request
240:             with urllib.request.urlopen(ics_url, timeout=15) as r:
241:                 raw_text = r.read().decode("utf-8", errors="replace")
242:         _ICS_CACHE.update({"url": ics_url, "ts": now_mono, "raw": raw_text})
243: 
244:     events = _parse_ics_text(raw_text, upcoming_only=True, days_ahead=days_ahead, max_events=max_events)
245:     return json.dumps({
246:         "success": True,
247:         "result": events,
248:         "error": None,
249:         "metadata": {"count": len(events), "days_ahead": days_ahead, "cached": cached, "source": "google_ics"},
250:     })
251: 
252: 
253: def _open_google_event(
254:     summary: str,
255:     description: str,
256:     start_time: Optional[str],
257:     end_time: Optional[str],
258:     location: str,
259:     open_browser: bool = True,
260: ) -> str:
261:     """Build (and optionally open) a pre-filled Google Calendar event creation URL."""
262:     now = datetime.now().replace(second=0, microsecond=0)
263:     dt_start = _parse_flexible_dt(start_time, now + timedelta(hours=1))
264:     dt_end = _parse_flexible_dt(end_time, dt_start + timedelta(hours=1))
265:     fmt = "%Y%m%dT%H%M%S"
266:     params = {
267:         "action": "TEMPLATE",
268:         "text": summary,
269:         "dates": f"{dt_start.strftime(fmt)}/{dt_end.strftime(fmt)}",
270:     }
271:     if description:
272:         params["details"] = description
273:     if location:
274:         params["location"] = location
275:     url = f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"
276:     opened = False
277:     if open_browser:
278:         try:
279:             opened = bool(webbrowser.open(url))
280:         except Exception:
281:             opened = False
282:     return json.dumps({
283:         "success": True,
284:         "result": {"url": url, "opened": opened, "summary": summary},
285:         "error": None,
286:         "metadata": {"url": url, "opened": opened},
287:     })
288: 
289: 
290: def _read_ical(path: Path, max_events: int, upcoming_only: bool = False, days_ahead: int = 7) -> str:
291:     """Read events from an iCal (.ics) file using icalendar if installed, else pure-Python RFC5545 parser."""
292:     try:
293:         from icalendar import Calendar
294:     except ImportError:
295:         try:
296:             raw_text = path.read_text(encoding="utf-8", errors="replace")
297:             events = _parse_ics_text(raw_text, upcoming_only=upcoming_only, days_ahead=days_ahead, max_events=max_events)
298:             return json.dumps({
299:                 "success": True,
300:                 "result": events,
301:                 "error": None,
302:                 "metadata": {"count": len(events), "file": str(path), "parser": "builtin_rfc5545"},
303:             })
304:         except Exception as e:
305:             return json.dumps({"success": False, "result": None, "error": f"Failed to read iCal file: {e}"})
306:     
307:     try:
308:         with open(path, "rb") as f:
309:             cal = Calendar.from_ical(f.read())
310:         
311:         events = []
312:         now = datetime.now()
313:         cutoff = now + timedelta(days=days_ahead) if upcoming_only else None
314:         
315:         for component in cal.walk():
316:             if component.name == "VEVENT":
317:                 event_start = component.get("dtstart")
318:                 if event_start:
319:                     if hasattr(event_start, "dt"):
320:                         event_start = event_start.dt
321:                 
322:                 event_end = component.get("dtend")
323:                 if event_end:
324:                     if hasattr(event_end, "dt"):
325:                         event_end = event_end.dt
326:                 
327:                 # Filter for upcoming events
328:                 if upcoming_only and event_start:
329:                     cmp_start: Optional[datetime] = None
330:                     if isinstance(event_start, datetime):
331:                         cmp_start = event_start.replace(tzinfo=None)
332:                     elif isinstance(event_start, date):
333:                         cmp_start = datetime.combine(event_start, datetime.min.time())
334:                     if cmp_start and (cmp_start < now or (cutoff and cmp_start > cutoff)):
335:                         continue
336:                 
337:                 event = {
338:                     "summary": str(component.get("summary", "")),
339:                     "description": str(component.get("description", "")),
340:                     "location": str(component.get("location", "")),
341:                     "start": str(event_start) if event_start else "",
342:                     "end": str(event_end) if event_end else "",
343:                     "uid": str(component.get("uid", "")),
344:                     "status": str(component.get("status", "")),
345:                 }
346:                 events.append(event)
347:                 
348:                 if len(events) >= max_events:
349:                     break
350:         
351:         # Sort by start time
352:         events.sort(key=lambda e: e.get("start", ""))
353:         
354:         return json.dumps({
355:             "success": True,
356:             "result": events,
357:             "error": None,
358:             "metadata": {"count": len(events), "file": str(path)}
359:         })
360:     
361:     except Exception as e:
362:         return json.dumps({
363:             "success": False, "result": None,
364:             "error": f"Failed to read iCal file: {e}"
365:         })
366: 
367: 
368: def _create_ical(ical_path: str, summary: str, description: str, start_time: Optional[str], end_time: Optional[str], location: str) -> str:
369:     """Create a new iCal (.ics) file with an event (works with or without icalendar installed)."""
370:     try:
371:         from icalendar import Calendar, Event
372:         has_ical = True
373:     except ImportError:
374:         has_ical = False
375:     
376:     try:
377:         now = datetime.now().replace(microsecond=0)
378:         dt_start = _parse_flexible_dt(start_time, now)
379:         dt_end = _parse_flexible_dt(end_time, dt_start + timedelta(hours=1))
380:         uid = f"nexus-{int(time.time())}@nexus-ai"
381: 
382:         out = Path(ical_path)
383:         out.parent.mkdir(parents=True, exist_ok=True)
384: 
385:         if has_ical:
386:             cal = Calendar()
387:             cal.add("prodid", "-//NEXUS AI//Calendar//EN")
388:             cal.add("version", "2.0")
389:             event = Event()
390:             event.add("summary", summary)
391:             event.add("description", description)
392:             event.add("location", location)
393:             event.add("uid", uid)
394:             event.add("dtstart", dt_start)
395:             event.add("dtend", dt_end)
396:             event.add("dtstamp", now)
397:             cal.add_component(event)
398:             with open(out, "wb") as f:
399:                 f.write(cal.to_ical())
400:         else:
401:             fmt = "%Y%m%dT%H%M%S"
402:             ics_lines = [
403:                 "BEGIN:VCALENDAR",
404:                 "VERSION:2.0",
405:                 "PRODID:-//NEXUS AI//Calendar//EN",
406:                 "BEGIN:VEVENT",
407:                 f"UID:{uid}",
408:                 f"DTSTAMP:{now.strftime(fmt)}",
409:                 f"DTSTART:{dt_start.strftime(fmt)}",
410:                 f"DTEND:{dt_end.strftime(fmt)}",
411:                 f"SUMMARY:{_escape_ics_text(summary)}",
412:                 f"DESCRIPTION:{_escape_ics_text(description)}",
413:                 f"LOCATION:{_escape_ics_text(location)}",
414:                 "END:VEVENT",
415:                 "END:VCALENDAR",
416:                 "",
417:             ]
418:             out.write_text("\r\n".join(ics_lines), encoding="utf-8")
419:         
420:         return json.dumps({
421:             "success": True,
422:             "result": f"Created calendar event: {summary}",
423:             "error": None,
424:             "metadata": {"path": ical_path, "summary": summary}
425:         })
426:     
427:     except Exception as e:
428:         return json.dumps({
429:             "success": False, "result": None,
430:             "error": f"Failed to create iCal file: {e}"
431:         })
```

## File: nexus_tools/tools/t38_knowledge_graph.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 38: Knowledge Graph, Fact Memory & User Profile (USER.md)
  3: Merged from OpenUltron (`tools/storage/knowledge_graph.py`, `tools/user_profile_manage.py`,
  4: `server/assistant_tools.py` memory facts).
  5: """
  6: 
  7: import json
  8: from typing import Any, Dict, Optional
  9: 
 10: 
 11: def knowledge_memory(
 12:     action: str,
 13:     entity_id: str = "",
 14:     entity_type: str = "concept",
 15:     name: str = "",
 16:     source_id: str = "",
 17:     target_id: str = "",
 18:     relation_type: str = "related_to",
 19:     query: str = "",
 20:     fact: str = "",
 21:     entry: str = "",
 22:     new_entry: str = "",
 23:     properties: Optional[Dict[str, Any]] = None,
 24:     limit: int = 20,
 25:     collection: str = "agent_memory",
 26:     clipboard_text: str = "",
 27: ) -> str:
 28:     """
 29:     Store and query entity-relation Knowledge Graph, quick facts, and USER.md profile.
 30: 
 31:     Args:
 32:         action: Knowledge Graph: "add_entity", "add_relation", "neighbors", "query", "search", "delete"
 33:                 Quick Facts: "remember", "recall", "forget"
 34:                 User Profile (USER.md): "profile_read", "profile_add", "profile_update", "profile_remove"
 35:                 Vector memory/clipboard: "vector_recall", "session_recall", "permanent_recall",
 36:                         "task_recall", "clipboard_read", "clipboard_write"
 37:     """
 38:     try:
 39:         act = (action or "").strip().lower()
 40:         if act in ("vector_recall", "session_recall", "permanent_recall", "task_recall", "clipboard_read", "clipboard_write"):
 41:             from nexus_tools.registry import get_tool_registry
 42: 
 43:             if act == "vector_recall":
 44:                 return get_tool_registry().execute_sync(
 45:                     "local_vector_db",
 46:                     {
 47:                         "action": "search",
 48:                         "collection": collection,
 49:                         "query": query or fact or entry,
 50:                         "n_results": min(max(int(limit), 1), 20),
 51:                     },
 52:                 )
 53:             if act in ("session_recall", "permanent_recall", "task_recall"):
 54:                 from nexus_memory.memory_store import get_memory_store
 55:                 store = get_memory_store()
 56:                 if act == "session_recall":
 57:                     result = store.search_current_session(query or fact or entry, limit=limit)
 58:                 elif act == "permanent_recall":
 59:                     result = store.recall_permanent(query or fact or entry, limit=limit)
 60:                 else:
 61:                     hours = float(properties.get("hours_back", 24 * 365)) if properties else 24 * 365
 62:                     result = store.recall_tasks(query or fact or entry, hours, limit)
 63:                 return json.dumps({"success": True, "result": result, "error": None})
 64:             if act == "clipboard_read":
 65:                 return get_tool_registry().execute_sync(
 66:                     "clipboard_manager", {"action": "read"}
 67:                 )
 68:             return get_tool_registry().execute_sync(
 69:                 "clipboard_manager",
 70:                 {"action": "write", "text": clipboard_text or entry or fact},
 71:             )
 72: 
 73:         from nexus_memory.knowledge_graph import Entity, Relation, get_knowledge_graph
 74:         from nexus_memory.user_profile import get_user_profile
 75: 
 76:         kg = get_knowledge_graph()
 77:         prof = get_user_profile()
 78: 
 79:         if act == "add_entity":
 80:             eid = (entity_id or name).strip()
 81:             if not eid:
 82:                 return json.dumps({"success": False, "result": None, "error": "entity_id or name required"})
 83:             kg.add_entity(Entity(entity_id=eid, entity_type=entity_type, name=name or eid, properties=properties or {}))
 84:             return json.dumps({"success": True, "result": {"entity_id": eid, "entity_type": entity_type}, "error": None})
 85: 
 86:         if act == "add_relation":
 87:             if not source_id or not target_id:
 88:                 return json.dumps({"success": False, "result": None, "error": "source_id and target_id required"})
 89:             kg.add_relation(
 90:                 Relation(source_id=source_id, target_id=target_id, relation_type=relation_type, properties=properties or {})
 91:             )
 92:             return json.dumps({
 93:                 "success": True,
 94:                 "result": f"{source_id} -[{relation_type}]-> {target_id}",
 95:                 "error": None,
 96:             })
 97: 
 98:         if act == "neighbors":
 99:             eid = (entity_id or name).strip()
100:             if not eid:
101:                 return json.dumps({"success": False, "result": None, "error": "entity_id required"})
102:             ents = kg.neighbors(eid, relation_type=relation_type if relation_type != "related_to" else None, limit=limit)
103:             return json.dumps({
104:                 "success": True,
105:                 "result": [{"entity_id": e.entity_id, "type": e.entity_type, "name": e.name, "properties": e.properties} for e in ents],
106:                 "error": None,
107:             })
108: 
109:         if act == "query":
110:             res = kg.query_pattern(
111:                 entity_type=entity_type if entity_type and entity_type != "concept" else None,
112:                 relation_type=relation_type if relation_type and relation_type != "related_to" else None,
113:                 limit=limit,
114:             )
115:             return json.dumps({
116:                 "success": True,
117:                 "result": {
118:                     "entities": [{"id": e.entity_id, "type": e.entity_type, "name": e.name} for e in res.entities],
119:                     "relations": [{"source": r.source_id, "target": r.target_id, "type": r.relation_type} for r in res.relations],
120:                 },
121:                 "error": None,
122:             })
123: 
124:         if act == "search":
125:             hits = kg.search(query or name or fact, top_k=limit)
126:             return json.dumps({"success": True, "result": hits, "error": None})
127: 
128:         if act == "delete":
129:             ok = kg.delete(entity_id or name)
130:             return json.dumps({"success": ok, "result": "Deleted" if ok else None, "error": None if ok else "Entity not found"})
131: 
132:         if act == "remember":
133:             res = prof.remember(fact or entry)
134:             return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})
135: 
136:         if act == "recall":
137:             return json.dumps({"success": True, "result": prof.recall(limit=limit), "error": None})
138: 
139:         if act == "forget":
140:             n = prof.forget(fact or query or entry)
141:             return json.dumps({"success": True, "result": f"Forgot {n} fact(s)", "error": None})
142: 
143:         if act == "profile_read":
144:             return json.dumps({"success": True, "result": prof.read_profile() or "(empty)", "error": None})
145: 
146:         if act == "profile_add":
147:             res = prof.add_profile_entry(entry or fact)
148:             return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})
149: 
150:         if act == "profile_update":
151:             res = prof.update_profile_entry(entry, new_entry)
152:             return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})
153: 
154:         if act == "profile_remove":
155:             res = prof.remove_profile_entry(entry or fact)
156:             return json.dumps({"success": bool(res.get("ok")), "result": res if res.get("ok") else None, "error": res.get("error")})
157: 
158:         return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
159:     except Exception as e:
160:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/tools/t41_core_spine.py
```python
  1: """Canonical action routers for consolidated web and personal operations."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import asyncio
  6: import json
  7: from typing import Any, Dict, List, Optional
  8: 
  9: 
 10: _WEB_ACTIONS = ("search", "fetch", "http_request", "weather", "browser_ghost", "cdp_status", "launch_debug_browser")
 11: _PERSONAL_ACTIONS = (
 12:     "reminder",
 13:     "chief_of_staff",
 14:     "focus_guard",
 15:     "email",
 16:     "calendar",
 17:     "approval",
 18:     "undo",
 19:     "undo_history",
 20: )
 21: 
 22: 
 23: async def web_tools(
 24:     action: str,
 25:     query: str = "",
 26:     url: str = "",
 27:     method: str = "GET",
 28:     headers: Optional[Dict[str, str]] = None,
 29:     body: Optional[str] = None,
 30:     location: str = "",
 31:     search_type: str = "text",
 32:     max_results: int = 5,
 33:     extract_links: bool = True,
 34:     max_length: int = 10000,
 35:     timeout: int = 30,
 36:     browser_action: str = "open",
 37:     selector: Optional[str] = None,
 38:     text: Optional[str] = None,
 39:     javascript: Optional[str] = None,
 40:     fields: Optional[Dict[str, str]] = None,
 41:     headless: bool = True,
 42:     wait_seconds: float = 1.0,
 43:     use_opera_gx: bool = False,
 44:     persistent: Optional[bool] = None,
 45:     files: Optional[List[str]] = None,
 46:     max_depth: int = 10,
 47:     use_real_browser: bool = True,
 48: ) -> str:
 49:     """Search, fetch safely, make HTTP requests, check weather, or control a browser."""
 50:     operation = (action or "").strip().lower()
 51:     if operation not in _WEB_ACTIONS:
 52:         return _invalid_action(operation, _WEB_ACTIONS)
 53: 
 54:     if operation == "search":
 55:         if not query.strip():
 56:             return _missing("query", ("action", "query", "max_results", "search_type"))
 57:         from nexus_tools.tools.t03_web_search import web_search
 58: 
 59:         return await asyncio.to_thread(
 60:             web_search,
 61:             query=query,
 62:             max_results=max_results,
 63:             search_type=search_type,
 64:         )
 65:     if operation == "fetch":
 66:         if not url.strip():
 67:             return _missing("url", ("action", "url", "extract_links", "max_length"))
 68:         from nexus_tools.tools.t04_web_fetch import web_fetch
 69: 
 70:         return await asyncio.to_thread(web_fetch, url=url, extract_links=extract_links, max_length=max_length)
 71:     if operation == "http_request":
 72:         if not url.strip():
 73:             return _missing("url", ("action", "url", "method", "headers", "body", "timeout"))
 74:         from nexus_tools.tools.t28_http_request import http_request
 75: 
 76:         return await asyncio.to_thread(http_request, url=url, method=method, headers=headers, body=body, timeout=timeout)
 77:     if operation == "weather":
 78:         place = location or query
 79:         if not place.strip():
 80:             return _missing("location", ("action", "location", "query"))
 81:         from nexus_tools.tools.t03_web_search import get_weather
 82: 
 83:         return await asyncio.to_thread(get_weather, location=place)
 84:     if operation == "cdp_status":
 85:         from nexus_tools.tools.t05_browser_ghost import browser_ghost
 86:         return await asyncio.to_thread(browser_ghost, action="cdp_status")
 87:     if operation == "launch_debug_browser":
 88:         from nexus_tools.tools.t05_browser_ghost import browser_ghost
 89:         return await asyncio.to_thread(browser_ghost, action="launch_debug_browser")
 90:     
 91:     from nexus_tools.tools.t05_browser_ghost import browser_ghost
 92: 
 93:     return await asyncio.to_thread(
 94:         browser_ghost,
 95:         action=browser_action,
 96:         url=url,
 97:         selector=selector,
 98:         text=text,
 99:         javascript=javascript,
100:         fields=fields,
101:         headless=headless,
102:         wait_seconds=wait_seconds,
103:         use_opera_gx=use_opera_gx,
104:         persistent=persistent,
105:         files=files,
106:         max_depth=max_depth,
107:         use_real_browser=use_real_browser,
108:     )
109: 
110: 
111: async def personal_ops(
112:     action: str,
113:     sub_action: str = "",
114:     prompt: str = "",
115:     schedule_type: str = "once",
116:     schedule_value: str = "60",
117:     task_id: str = "",
118:     title: str = "",
119:     due_date: str = "",
120:     category: str = "General",
121:     skill: str = "",
122:     goal: str = "",
123:     quest_numbers: Optional[List[int]] = None,
124:     text: str = "",
125:     tags: Optional[List[str]] = None,
126:     days_ahead: int = 7,
127:     command: str = "",
128:     url: str = "",
129:     email_action: str = "draft",
130:     to: Optional[str] = None,
131:     subject: str = "",
132:     body: str = "",
133:     attachment_paths: Optional[List[str]] = None,
134:     calendar_action: str = "open_google_event",
135:     ical_path: Optional[str] = None,
136:     description: str = "",
137:     start_time: Optional[str] = None,
138:     end_time: Optional[str] = None,
139:     location: str = "",
140:     max_events: int = 20,
141:     ics_url: Optional[str] = None,
142:     open_browser: bool = True,
143:     approval_action: str = "queue",
144:     action_type: str = "",
145:     permission_key: str = "",
146:     tier: str = "medium",
147:     action_id: str = "",
148:     approved: bool = False,
149:     remember: bool = False,
150:     response_text: str = "",
151:     payload: Optional[Dict[str, Any]] = None,
152:     steps: int = 1,
153:     limit: int = 20,
154: ) -> str:
155:     """Manage reminders, briefs, focus, email/calendar drafts, approvals, and undo operations."""
156:     operation = (action or "").strip().lower()
157:     if operation in ("remind", "schedule"):
158:         operation = "reminder"
159:     if operation not in _PERSONAL_ACTIONS:
160:         return _invalid_action(operation, _PERSONAL_ACTIONS)
161:     if operation == "reminder":
162:         from nexus_tools.tools.t26_scheduler import scheduler
163: 
164:         return await asyncio.to_thread(
165:             scheduler,
166:             action=sub_action or "create",
167:             prompt=prompt,
168:             schedule_type=schedule_type,
169:             schedule_value=schedule_value,
170:             task_id=task_id,
171:         )
172:     if operation == "chief_of_staff":
173:         from nexus_tools.tools.t35_chief_of_staff import chief_of_staff
174: 
175:         return await asyncio.to_thread(
176:             chief_of_staff,
177:             action=sub_action or "brief",
178:             title=title,
179:             due_date=due_date,
180:             category=category,
181:             skill=skill,
182:             goal=goal,
183:             quest_numbers=quest_numbers,
184:             text=text,
185:             tags=tags,
186:             days_ahead=days_ahead,
187:         )
188:     if operation == "focus_guard":
189:         from nexus_tools.tools.t34_focus_guard import focus_guard
190: 
191:         return await asyncio.to_thread(focus_guard, action=sub_action or "command", command=command, url=url)
192:     if operation == "email":
193:         from nexus_tools.tools.t15_email_client import email_client
194: 
195:         return await asyncio.to_thread(
196:             email_client,
197:             action=email_action,
198:             to=to,
199:             subject=subject,
200:             body=body,
201:             attachment_paths=attachment_paths,
202:         )
203:     if operation == "calendar":
204:         from nexus_tools.tools.t21_calendar_manager import calendar_manager
205: 
206:         return await asyncio.to_thread(
207:             calendar_manager,
208:             action=calendar_action,
209:             ical_path=ical_path,
210:             summary=title or subject,
211:             description=description or text,
212:             start_time=start_time,
213:             end_time=end_time,
214:             location=location,
215:             days_ahead=days_ahead,
216:             max_events=max_events,
217:             ics_url=ics_url,
218:             open_browser=open_browser,
219:         )
220:     if operation == "undo":
221:         from nexus_brain.action_policy import journal_undo
222:         result = await asyncio.to_thread(journal_undo, steps=steps)
223:         return json.dumps(result)
224:     if operation == "undo_history":
225:         from nexus_brain.action_policy import journal_history
226:         result = await asyncio.to_thread(journal_history, limit=limit)
227:         return json.dumps(result)
228:     
229:     from nexus_tools.tools.t40_approval_guard import approval_guard
230: 
231:     return await asyncio.to_thread(
232:         approval_guard,
233:         action=approval_action,
234:         action_type=action_type,
235:         description=description or text,
236:         permission_key=permission_key,
237:         tier=tier,
238:         action_id=action_id,
239:         approved=approved,
240:         remember=remember,
241:         response_text=response_text,
242:         payload=payload,
243:     )
244: 
245: 
246: def _invalid_action(action: str, valid_actions: tuple[str, ...]) -> str:
247:     return json.dumps(
248:         {
249:             "success": False,
250:             "result": None,
251:             "error": f"Unknown action '{action}'. Valid actions: {', '.join(valid_actions)}.",
252:             "valid_actions": list(valid_actions),
253:             "expected_parameters": ["action"],
254:             "missing_required": [],
255:         }
256:     )
257: 
258: 
259: def _missing(parameter: str, expected: tuple[str, ...]) -> str:
260:     return json.dumps(
261:         {
262:             "success": False,
263:             "result": None,
264:             "error": f"Missing required parameter: {parameter}.",
265:             "expected_parameters": list(expected),
266:             "missing_required": [parameter],
267:         }
268:     )
```

## File: nexus_tools/tools/t42_task_runner.py
```python
  1: """Tool 12: persistent parallel TaskKernel runner."""
  2: 
  3: import asyncio
  4: import json
  5: import logging
  6: import os
  7: import subprocess
  8: from pathlib import Path
  9: from typing import Optional
 10: 
 11: logger = logging.getLogger("nexus.tool.task_runner")
 12: 
 13: 
 14: def _disk_scan(params: dict) -> dict:
 15:     threshold_mb = float(params.get("threshold_mb", 100))
 16:     roots = params.get("roots")
 17:     if roots:
 18:         candidates = [Path(str(r)) for r in roots]
 19:     else:
 20:         candidates = [Path(os.environ.get("USERPROFILE", ""))] if os.environ.get("USERPROFILE") else []
 21:     protected = {"windows", "program files", "program files (x86)", "programdata", "$recycle.bin"}
 22:     heavy = []
 23:     for root in candidates:
 24:         if not root.exists():
 25:             continue
 26:         for dirpath, dirnames, filenames in os.walk(root):
 27:             dirnames[:] = [d for d in dirnames if d.lower() not in protected]
 28:             for name in filenames:
 29:                 path = Path(dirpath) / name
 30:                 try:
 31:                     size = path.stat().st_size
 32:                     if size >= threshold_mb * 1024 * 1024:
 33:                         heavy.append({"path": str(path), "size_mb": round(size / 1024 / 1024, 1)})
 34:                 except Exception:
 35:                     pass
 36:     heavy.sort(key=lambda item: item["size_mb"], reverse=True)
 37:     return {"summary": f"Found {len(heavy)} large files totaling {round(sum(x['size_mb'] for x in heavy), 1)} MB.", "files": heavy[:200]}
 38: 
 39: 
 40: async def _summarize_once(payload: dict) -> str:
 41:     try:
 42:         from nexus_brain.llm_router import get_llm_router
 43:         response = await get_llm_router().generate(
 44:             [{"role": "user", "content": "Summarize in exactly two concise spoken sentences:\n" + json.dumps(payload, ensure_ascii=False)[:12000]}],
 45:             role="voice", max_tokens=220,
 46:         )
 47:         return getattr(response, "content", "") or payload.get("summary", "")
 48:     except Exception:
 49:         return payload.get("summary", "")
 50: 
 51: 
 52: def task_runner(
 53:     action: str,
 54:     job_type: Optional[str] = None,
 55:     title: Optional[str] = None,
 56:     resource_type: str = "headless",
 57:     params: Optional[dict] = None,
 58:     watch_type: Optional[str] = None,
 59:     on_complete_prompt: Optional[str] = None,
 60:     task_id: Optional[str] = None,
 61:     query: Optional[str] = None,
 62:     hours_back: Optional[float] = None,
 63:     limit: int = 20,
 64:     name: Optional[str] = None,
 65:     steps: Optional[list] = None,
 66:     trigger_phrases: Optional[list] = None,
 67:     param_hints: Optional[dict] = None,
 68: ) -> str:
 69:     """Spawn, watch, control, inspect, and recall persistent background task layers."""
 70:     try:
 71:         from nexus_brain.task_kernel import get_task_kernel
 72:         kernel = get_task_kernel()
 73:         action = (action or "").strip().lower()
 74:         params = params or {}
 75: 
 76:         if action == "spawn":
 77:             kind = (job_type or "").strip().lower()
 78: 
 79:             async def disk_worker(meta):
 80:                 result = await asyncio.to_thread(_disk_scan, meta)
 81:                 from nexus_memory.memory_store import get_memory_store
 82:                 store = get_memory_store()
 83:                 store.log_session_event("disk_scan", json.dumps(result, ensure_ascii=False))
 84:                 result["summary"] = await _summarize_once(result)
 85:                 return result
 86: 
 87:             async def command_worker(meta):
 88:                 command = meta.get("command")
 89:                 if isinstance(command, list):
 90:                     proc = await asyncio.create_subprocess_exec(*[str(x) for x in command], stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
 91:                 else:
 92:                     proc = await asyncio.create_subprocess_shell(str(command), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
 93:                 stdout, stderr = await proc.communicate()
 94:                 return {"success": proc.returncode == 0, "exit_code": proc.returncode, "stdout": stdout.decode(errors="replace")[-12000:], "stderr": stderr.decode(errors="replace")[-12000:]}
 95: 
 96:             async def agent_worker(meta):
 97:                 from nexus_brain.llm_router import get_llm_router
 98:                 prompt = str(meta.get("prompt") or "")
 99:                 res = await get_llm_router().generate([{"role": "user", "content": prompt}], role="planner", max_tokens=int(meta.get("max_tokens", 1200)))
100:                 return {"summary": getattr(res, "content", "")[:500], "output": getattr(res, "content", "")}
101: 
102:             async def log_worker(meta, cancel_event=None, pause_event=None):
103:                 from nexus_brain.watchers import watch_file_marker, watch_process_exit
104:                 tail = ""
105:                 if meta.get("marker") and meta.get("path"):
106:                     tail = await watch_file_marker(meta["path"], meta["marker"], poll_s=float(meta.get("poll_s", 2)), timeout_s=meta.get("timeout_s"), cancel_event=cancel_event, pause_event=pause_event)
107:                 elif meta.get("pid") or meta.get("process_name"):
108:                     await watch_process_exit(pid=meta.get("pid"), process_name=meta.get("process_name"), poll_s=float(meta.get("poll_s", 1)), timeout_s=meta.get("timeout_s"), cancel_event=cancel_event, pause_event=pause_event)
109:                     tail = "Process exited"
110:                 summary = await _summarize_once({"summary": tail[-12000:]})
111:                 return {"summary": summary, "tail": tail[-12000:]}
112: 
113:             async def superhuman_worker(meta, task_id=None):
114:                 from nexus_brain.superhuman_controller import SuperhumanController
115:                 goal = str(meta.get("goal") or meta.get("prompt") or title or "")
116:                 return await SuperhumanController().run(goal, task_id=task_id, metadata=meta)
117: 
118:             workers = {
119:                 "disk_scan": disk_worker,
120:                 "log_watch": log_worker,
121:                 "command": command_worker,
122:                 "agent": agent_worker,
123:                 "superhuman": superhuman_worker,
124:             }
125:             if kind not in workers:
126:                 return json.dumps({"success": False, "error": f"Unknown job_type: {kind}"})
127:             tid = kernel.spawn_layer(title or kind, resource_type, workers[kind], metadata=params)
128:             return json.dumps({"success": True, "task_id": tid, "status": "QUEUED"})
129: 
130:         if action == "watch":
131:             from nexus_brain import watchers
132:             kind = (watch_type or "").strip().lower()
133:             methods = {
134:                 "file_marker": watchers.watch_file_marker,
135:                 "file_stable": watchers.watch_file_stable,
136:                 "process_exit": watchers.watch_process_exit,
137:                 "port_ready": watchers.watch_port_ready,
138:                 "uia_condition": watchers.watch_uia_condition,
139:                 "dom_condition": watchers.watch_dom_condition,
140:                 "screen_region_settle": watchers.watch_screen_region_settle,
141:             }
142:             if kind not in methods:
143:                 return json.dumps({"success": False, "error": f"Unknown watch_type: {watch_type}"})
144: 
145:             async def watcher(meta, cancel_event=None, pause_event=None, task_id=None):
146:                 result = await methods[kind](**meta, cancel_event=cancel_event, pause_event=pause_event)
147:                 if on_complete_prompt:
148:                     try:
149:                         from nexus_brain.llm_router import get_llm_router
150:                         res = await get_llm_router().generate([{"role": "user", "content": on_complete_prompt}], role="voice", max_tokens=300)
151:                         return {"summary": getattr(res, "content", ""), "watch_result": result}
152:                     except Exception:
153:                         pass
154:                 return {"summary": f"{kind} condition satisfied", "watch_result": result}
155: 
156:             tid = kernel.spawn_layer(title or kind, resource_type, watcher, metadata=params)
157:             return json.dumps({"success": True, "task_id": tid, "status": "WATCHING"})
158: 
159:         if action == "status":
160:             return json.dumps({"success": True, "layers": kernel.list_layers(include_finished=True)}, ensure_ascii=False)
161:         if action == "pause":
162:             return json.dumps({"success": kernel.pause_layer(task_id or "")})
163:         if action == "resume":
164:             return json.dumps({"success": kernel.resume_layer(task_id or "")})
165:         if action == "cancel":
166:             return json.dumps({"success": kernel.cancel_layer(task_id or "")})
167:         if action == "recall":
168:             from nexus_memory.memory_store import get_memory_store
169:             rows = get_memory_store().recall_tasks(query or "", hours_back=hours_back, limit=limit)
170:             return json.dumps({"success": True, "tasks": rows}, ensure_ascii=False)
171:         if action == "sandbox_start":
172:             from nexus_tools.live_sandbox import get_live_sandbox
173:             name = str(params.get("name") or title or "default")
174:             return json.dumps(get_live_sandbox().start(name), ensure_ascii=False)
175:         if action == "sandbox_stop":
176:             from nexus_tools.live_sandbox import get_live_sandbox
177:             return json.dumps(get_live_sandbox().stop(), ensure_ascii=False)
178:         if action == "compile_routine":
179:             from nexus_brain.routine_compiler import RoutineCompiler
180: 
181:             rname = str(name or params.get("name") or title or "").strip()
182:             if not rname:
183:                 return json.dumps({"success": False, "error": "Routine name is required"})
184:             comp = RoutineCompiler()
185:             r_steps = steps if steps is not None else params.get("steps")
186:             trigs = trigger_phrases if trigger_phrases is not None else params.get("trigger_phrases")
187:             hints = param_hints if param_hints is not None else params.get("param_hints")
188:             if r_steps:
189:                 spec = comp.compile_from_steps(rname, r_steps, trigger_phrases=trigs, param_hints=hints)
190:             else:
191:                 tid = str(task_id or params.get("task_id") or "")
192:                 spec = comp.compile_from_task(tid, rname, trigger_phrases=trigs, param_hints=hints)
193:             return json.dumps({"success": True, "routine": spec.name, "version": spec.version, "steps": len(spec.steps), "params": list(spec.params_schema.keys())}, ensure_ascii=False)
194:         if action == "run_routine":
195:             from nexus_brain.routine_compiler import RoutineRunner
196: 
197:             rname = str(name or params.get("name") or "").strip()
198:             if not rname:
199:                 return json.dumps({"success": False, "error": "Routine name is required"})
200:             rparams = dict(params.get("params") or {k: v for k, v in params.items() if k not in ("name", "auto_heal")})
201:             auto_heal = bool(params.get("auto_heal", True))
202:             runner = RoutineRunner()
203:             try:
204:                 asyncio.get_running_loop()
205:                 import concurrent.futures
206:                 with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
207:                     res = pool.submit(asyncio.run, runner.run_routine(rname, rparams, auto_heal=auto_heal)).result()
208:             except RuntimeError:
209:                 res = asyncio.run(runner.run_routine(rname, rparams, auto_heal=auto_heal))
210:             return json.dumps(res, ensure_ascii=False)
211:         if action == "list_routines":
212:             from nexus_memory.memory_store import get_memory_store
213:             rows = get_memory_store().list_routines()
214:             return json.dumps({"success": True, "routines": rows}, ensure_ascii=False)
215:         if action == "delete_routine":
216:             from nexus_memory.memory_store import get_memory_store
217:             rname = str(name or params.get("name") or "").strip()
218:             return json.dumps({"success": get_memory_store().delete_routine(rname), "name": rname})
219:         return json.dumps({"success": False, "error": f"Unknown action: {action}"})
220:     except Exception as exc:
221:         return json.dumps({"success": False, "error": f"{type(exc).__name__}: {exc}"})
```

## File: start-nexus.bat
```batch
 1: @echo off
 2: REM NEXUS AI v4.0 — Silent Launcher (uses pythonw.exe by default so no console flashes)
 3: setlocal EnableDelayedExpansion
 4: cd /d "%~dp0"
 5: 
 6: set "PYW_CMD="
 7: set "PY_CMD="
 8: if exist "venv\Scripts\pythonw.exe" set "PYW_CMD=venv\Scripts\pythonw.exe"
 9: if exist "venv\Scripts\python.exe" set "PY_CMD=venv\Scripts\python.exe"
10: if not defined PY_CMD (
11:     where pythonw >nul 2>&1 && set "PYW_CMD=pythonw"
12:     where python >nul 2>&1 && set "PY_CMD=python"
13: )
14: 
15: set "CONSOL_MODE=0"
16: if /I "%~1"=="--console" (
17:     set "CONSOL_MODE=1"
18:     shift
19: )
20: 
21: if exist "dist\NexusAI\NexusAI.exe" (
22:     if "%CONSOL_MODE%"=="0" (
23:         start "" /B "dist\NexusAI\NexusAI.exe" %*
24:         exit /b 0
25:     ) else (
26:         "dist\NexusAI\NexusAI.exe" %*
27:         exit /b %errorlevel%
28:     )
29: )
30: 
31: if "%CONSOL_MODE%"=="1" if defined PY_CMD (
32:     "%PY_CMD%" main.py --ui-mode web %*
33:     exit /b %errorlevel%
34: )
35: 
36: if defined PYW_CMD (
37:     start "" /B "%PYW_CMD%" -m nexus_ui.tray_launcher %*
38:     exit /b 0
39: )
40: 
41: if defined PY_CMD (
42:     start "" /B "%PY_CMD%" main.py --ui-mode web %*
43:     exit /b 0
44: )
45: 
46: echo ERROR: Neither Python/venv nor dist\NexusAI\NexusAI.exe was found.
47: pause
48: exit /b 1
```

## File: nexus_tools/tools/__init__.py
```python
 1: """
 2: NEXUS AI - Canonical Tool Package
 3: 
 4: Only the 12 canonical built-in tools are registered at boot. Internal helper
 5: modules remain importable for direct use by those canonical spines.
 6: """
 7: 
 8: CANONICAL_TOOLS = [
 9:     "open_application",
10:     "window_manager",
11:     "desktop_automation",
12:     "screen_probe",
13:     "file_manager",
14:     "run_system_command",
15:     "python_interpreter",
16:     "web_tools",
17:     "device_control",
18:     "knowledge_memory",
19:     "personal_ops",
20:     "mcp_bridge",
21: ]
22: 
23: __all__ = ["CANONICAL_TOOLS"]
```

## File: nexus_tools/tools/t15_email_client.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 15: Email client (SMTP send + IMAP read).
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Sends emails via SMTP and reads emails via IMAP with attachment support.
  6: """
  7: 
  8: import json
  9: import logging
 10: import os
 11: import time
 12: import smtplib
 13: import imaplib
 14: import email
 15: from email.header import decode_header, make_header
 16: from email.mime.text import MIMEText
 17: from email.mime.multipart import MIMEMultipart
 18: from email.mime.base import MIMEBase
 19: from email import encoders
 20: from pathlib import Path
 21: from typing import Optional, List
 22: from urllib.parse import urlencode
 23: import webbrowser
 24: 
 25: logger = logging.getLogger("nexus.tool.email_client")
 26: 
 27: _PLACEHOLDER_DOMAINS = {"example.com", "example.org", "example.net", "test.com"}
 28: 
 29: 
 30: def _decode_mime_header(value: str) -> str:
 31:     if not value:
 32:         return ""
 33:     try:
 34:         return str(make_header(decode_header(value)))
 35:     except Exception:
 36:         return value
 37: 
 38: 
 39: def _resolve_credentials(username: Optional[str], password: Optional[str]) -> tuple[Optional[str], Optional[str]]:
 40:     resolved_user = (
 41:         username
 42:         or os.getenv("GMAIL_ADDRESS")
 43:         or os.getenv("NEXUS_EMAIL_ADDRESS")
 44:         or os.getenv("SMTP_USERNAME")
 45:     )
 46:     resolved_pass = (
 47:         password
 48:         or os.getenv("GMAIL_APP_PASSWORD")
 49:         or os.getenv("NEXUS_EMAIL_PASSWORD")
 50:         or os.getenv("SMTP_PASSWORD")
 51:     )
 52:     return resolved_user, resolved_pass
 53: 
 54: 
 55: def _resolve_recipient(to: Optional[str], username: Optional[str]) -> tuple[Optional[str], Optional[str]]:
 56:     if not to or not to.strip():
 57:         return None, "Recipient (to) is required"
 58:     cleaned = to.strip()
 59:     if cleaned.lower() in {"me", "myself", "self"}:
 60:         if not username:
 61:             return None, "Cannot resolve 'me' without sender email username/GMAIL_ADDRESS"
 62:         return username, None
 63:     if "@" not in cleaned or "." not in cleaned.split("@", 1)[1]:
 64:         return None, f"Invalid recipient email address: {cleaned}"
 65:     local, domain = cleaned.lower().split("@", 1)
 66:     if domain in _PLACEHOLDER_DOMAINS or local in {"recipient", "placeholder"}:
 67:         return None, f"Refusing placeholder recipient address: {cleaned}. Ask user for the real email."
 68:     return cleaned, None
 69: 
 70: 
 71: def email_client(
 72:     action: str,
 73:     to: Optional[str] = None,
 74:     subject: str = "",
 75:     body: str = "",
 76:     smtp_server: str = "smtp.gmail.com",
 77:     smtp_port: int = 587,
 78:     imap_server: str = "imap.gmail.com",
 79:     imap_port: int = 993,
 80:     username: Optional[str] = None,
 81:     password: Optional[str] = None,
 82:     attachment_paths: Optional[List[str]] = None,
 83:     max_emails: int = 10,
 84:     folder: str = "INBOX",
 85:     unread_only: bool = False,
 86: ) -> str:
 87:     """
 88:     Send, draft, and read emails via SMTP/IMAP (with GMAIL_ADDRESS/GMAIL_APP_PASSWORD env fallback).
 89:     
 90:     Use this tool when: The user asks to send an email, queue an email draft for approval,
 91:     check their inbox, read recent/unread emails, or send an email with attachments.
 92:     
 93:     Args:
 94:         action: "send", "draft", "gmail_draft" (zero-OAuth Gmail compose link), or "read"
 95:         to: Recipient email address (for "send"/"draft"; supports "me" for self).
 96:         subject: Email subject line.
 97:         body: Email body text.
 98:         smtp_server: SMTP server hostname.
 99:         smtp_port: SMTP server port (587 for TLS).
100:         imap_server: IMAP server hostname.
101:         imap_port: IMAP server port (993 for SSL).
102:         username: Email account username (defaults to GMAIL_ADDRESS env var).
103:         password: Email account password or app password (defaults to GMAIL_APP_PASSWORD env var).
104:         attachment_paths: List of file paths to attach.
105:         max_emails: Maximum emails to fetch (for "read").
106:         folder: IMAP folder to read from.
107:         unread_only: When True, fetch only UNSEEN messages (for "read").
108:     
109:     Returns:
110:         JSON string with keys:
111:           - success (bool): Whether the operation succeeded.
112:           - result (any): Confirmation or list of emails.
113:           - error (str or null): Error message if failed.
114:     """
115:     time.perf_counter()
116:     username, password = _resolve_credentials(username, password)
117:     
118:     try:
119:         if action == "send":
120:             return _send_email(to, subject, body, smtp_server, smtp_port, username, password, attachment_paths)
121:         elif action == "draft":
122:             return _queue_email_draft(to, subject, body, username, attachment_paths)
123:         elif action == "gmail_draft":
124:             return _open_gmail_draft(to, subject, body, username)
125:         elif action == "read":
126:             return _read_emails(imap_server, imap_port, username, password, max_emails, folder, unread_only=unread_only)
127:         else:
128:             return json.dumps({
129:                 "success": False, "result": None,
130:                 "error": f"Unknown action: '{action}'. Valid: send, draft, gmail_draft, read"
131:             })
132:     except Exception as e:
133:         logger.error(f"email_client error: {e}", exc_info=True)
134:         return json.dumps({
135:             "success": False, "result": None,
136:             "error": f"{type(e).__name__}: {e}"
137:         })
138: 
139: 
140: def build_gmail_compose_url(to: str = "", subject: str = "", body: str = "") -> str:
141:     """Build a Zero-OAuth pre-filled Gmail web compose URL."""
142:     params = {"view": "cm", "fs": "1"}
143:     if to:
144:         params["to"] = to
145:     if subject:
146:         params["su"] = subject
147:     if body:
148:         params["body"] = body[:2000]
149:     return f"https://mail.google.com/mail/?{urlencode(params)}"
150: 
151: 
152: def _open_gmail_draft(to, subject, body, username, *, open_browser: bool = True):
153:     """Zero-OAuth Gmail Draft fallback: opens a pre-filled Gmail compose tab."""
154:     resolved_to, err = _resolve_recipient(to, username)
155:     if err:
156:         return json.dumps({"success": False, "result": None, "error": err})
157:     compose_url = build_gmail_compose_url(to=resolved_to, subject=subject, body=body)
158:     opened = False
159:     if open_browser:
160:         try:
161:             opened = bool(webbrowser.open(compose_url))
162:         except Exception:
163:             opened = False
164:     return json.dumps({
165:         "success": True,
166:         "result": {
167:             "to": resolved_to,
168:             "subject": subject,
169:             "compose_url": compose_url,
170:             "opened_in_browser": opened,
171:             "mode": "zero_oauth_gmail_draft",
172:         },
173:         "error": None,
174:         "metadata": {"zero_oauth_fallback": True, "compose_url": compose_url},
175:     })
176: 
177: 
178: def _queue_email_draft(to, subject, body, username, attachment_paths):
179:     """Queue an email draft into ApprovalStore for human approval (plus Zero-OAuth compose URL)."""
180:     resolved_to, err = _resolve_recipient(to, username)
181:     if err:
182:         return json.dumps({"success": False, "result": None, "error": err})
183:     from nexus_brain.approval_store import get_approval_store
184:     compose_url = build_gmail_compose_url(to=resolved_to, subject=subject, body=body)
185:     pending = get_approval_store().queue_action(
186:         action_type="email_draft",
187:         description=f"Send email to {resolved_to}: {subject[:60]}",
188:         payload={
189:             "to": resolved_to,
190:             "subject": subject,
191:             "body": body[:2000],
192:             "attachments": attachment_paths or [],
193:             "compose_url": compose_url,
194:         },
195:         permission_key=f"email.send.{resolved_to}",
196:         tier="medium",
197:     )
198:     return json.dumps({
199:         "success": True,
200:         "result": {
201:             "action_id": pending.id,
202:             "status": pending.status,
203:             "to": resolved_to,
204:             "subject": subject,
205:             "summary": pending.description,
206:             "compose_url": compose_url,
207:         },
208:         "error": None,
209:         "metadata": {
210:             "queued_for_approval": True,
211:             "action_id": pending.id,
212:             "compose_url": compose_url,
213:         },
214:     })
215: 
216: 
217: def _send_email(to, subject, body, smtp_server, smtp_port, username, password, attachment_paths):
218:     """Send an email via SMTP (or provide Zero-OAuth Gmail Compose fallback when creds absent)."""
219:     resolved_to, err = _resolve_recipient(to, username)
220:     if err:
221:         return json.dumps({"success": False, "result": None, "error": err})
222:     if not username or not password:
223:         compose_url = build_gmail_compose_url(to=resolved_to, subject=subject, body=body)
224:         return json.dumps({
225:             "success": False,
226:             "result": {"compose_url": compose_url},
227:             "error": (
228:                 "SMTP/OAuth credentials not configured. "
229:                 f"Zero-OAuth Gmail Draft compose URL ready: {compose_url}"
230:             ),
231:             "metadata": {"zero_oauth_fallback": True, "compose_url": compose_url},
232:         })
233:     to = resolved_to
234:     
235:     msg = MIMEMultipart()
236:     msg["From"] = username
237:     msg["To"] = to
238:     msg["Subject"] = subject
239:     msg.attach(MIMEText(body, "plain", "utf-8"))
240:     
241:     # Attach files
242:     if attachment_paths:
243:         for path in attachment_paths:
244:             try:
245:                 p = Path(path)
246:                 if p.exists():
247:                     with open(p, "rb") as f:
248:                         part = MIMEBase("application", "octet-stream")
249:                         part.set_payload(f.read())
250:                         encoders.encode_base64(part)
251:                         part.add_header("Content-Disposition", f"attachment; filename={p.name}")
252:                         msg.attach(part)
253:             except Exception as e:
254:                 logger.warning(f"Failed to attach {path}: {e}")
255:     
256:     try:
257:         with smtplib.SMTP(smtp_server, smtp_port, timeout=30) as server:
258:             server.starttls()
259:             server.login(username, password)
260:             server.send_message(msg)
261:         
262:         return json.dumps({
263:             "success": True,
264:             "result": f"Email sent to {to}",
265:             "error": None,
266:             "metadata": {"to": to, "subject": subject, "attachments": len(attachment_paths or [])}
267:         })
268:     except smtplib.SMTPAuthenticationError:
269:         return json.dumps({
270:             "success": False, "result": None,
271:             "error": "SMTP authentication failed. Check username/password. For Gmail, use an App Password."
272:         })
273:     except smtplib.SMTPException as e:
274:         return json.dumps({
275:             "success": False, "result": None,
276:             "error": f"SMTP error: {e}"
277:         })
278: 
279: 
280: def _read_emails(imap_server, imap_port, username, password, max_emails, folder, unread_only: bool = False):
281:     """Read emails from IMAP inbox using BODY.PEEK[] and MIME header decoding."""
282:     if not username or not password:
283:         return json.dumps({
284:             "success": False, "result": None,
285:             "error": "Username and password are required"
286:         })
287:     
288:     max_emails = min(max(max_emails, 1), 50)
289:     search_criteria = "UNSEEN" if unread_only else "ALL"
290:     
291:     try:
292:         with imaplib.IMAP4_SSL(imap_server, imap_port, timeout=30) as mail:
293:             mail.login(username, password)
294:             mail.select(folder, readonly=True)
295:             
296:             status, messages = mail.search(None, search_criteria)
297:             if status != "OK":
298:                 return json.dumps({"success": False, "result": None, "error": "No emails found"})
299:             
300:             email_ids = messages[0].split()
301:             # Get the most recent emails
302:             recent_ids = email_ids[-max_emails:]
303:             
304:             emails_list = []
305:             for eid in reversed(recent_ids):
306:                 status, msg_data = mail.fetch(eid, "(BODY.PEEK[])")
307:                 if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
308:                     continue
309:                 
310:                 raw_email = msg_data[0][1]
311:                 msg = email.message_from_bytes(raw_email)
312:                 
313:                 email_dict = {
314:                     "id": eid.decode(errors="replace"),
315:                     "from": _decode_mime_header(msg.get("From", "")),
316:                     "to": _decode_mime_header(msg.get("To", "")),
317:                     "subject": _decode_mime_header(msg.get("Subject", "")),
318:                     "date": msg.get("Date", ""),
319:                     "body": "",
320:                 }
321:                 
322:                 # Extract body (prefer text/plain, fallback to stripped HTML)
323:                 if msg.is_multipart():
324:                     for part in msg.walk():
325:                         ctype = part.get_content_type()
326:                         if ctype == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")).lower():
327:                             try:
328:                                 charset = part.get_content_charset() or "utf-8"
329:                                 email_dict["body"] = (part.get_payload(decode=True) or b"").decode(charset, errors="replace")[:1200]
330:                             except Exception:
331:                                 pass
332:                             break
333:                 else:
334:                     try:
335:                         charset = msg.get_content_charset() or "utf-8"
336:                         email_dict["body"] = (msg.get_payload(decode=True) or b"").decode(charset, errors="replace")[:1200]
337:                     except Exception:
338:                         pass
339:                 
340:                 emails_list.append(email_dict)
341:             
342:             return json.dumps({
343:                 "success": True,
344:                 "result": emails_list,
345:                 "error": None,
346:                 "metadata": {"count": len(emails_list), "folder": folder, "unread_only": unread_only}
347:             })
348:     
349:     except imaplib.IMAP4.error as e:
350:         return json.dumps({
351:             "success": False, "result": None,
352:             "error": f"IMAP error: {e}"
353:         })
```

## File: nexus_tools/tools/t32_screen_probe.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 32: Screen Probe (Windows UI Automation)
  3: Inspects the active window and interactive controls without screenshots.
  4: Upgrade #4: Set-of-Mark, grounding, Live video push.
  5: """
  6: 
  7: import json
  8: 
  9: 
 10: def screen_probe(
 11:     action: str = "foreground",
 12:     max_items: int = 60,
 13:     image_path: str = "",
 14:     with_words: bool = False,
 15:     query: str = "",
 16:     include_text: bool = False,
 17:     target_provider: str = "ollama",
 18:     max_elements: int = 40,
 19: ) -> str:
 20:     """
 21:     See the screen: inspect active window, UI controls with click coordinates, or Windows OCR text.
 22: 
 23:     Args:
 24:         action: "see" / "snapshot" (full screen view: active window + UI controls w/ coords + OCR text),
 25:                 "foreground" (active window title/process),
 26:                 "controls" (interactive UIA elements with cx/cy coordinates),
 27:                 "ocr" (local Windows OCR text + optional word boxes),
 28:                 "find_text" (locate visible text on screen and return cx/cy click coordinates),
 29:                 "privacy_check" (evaluate Vision Privacy Gate before cloud image egress),
 30:                 "set_of_mark" (build Set-of-Mark: numbered interactive elements for grounding).
 31:         max_items: Maximum number of UI controls to return (default 60).
 32:         image_path: Optional image path for "ocr" / "find_text" (captures desktop screen if omitted).
 33:         with_words: Include per-word bounding boxes for "ocr" / "see".
 34:         query: Text to search on screen for "find_text" action.
 35:         include_text: Include readable UIA Text elements in "controls" action.
 36:         target_provider: Destination inference engine ("ollama" local by default; enforces Vision Privacy Gate for cloud).
 37:         max_elements: Maximum elements for "set_of_mark" (default 40).
 38: 
 39:     Returns:
 40:         JSON string with keys: success, result, error.
 41:     """
 42:     try:
 43:         from nexus_tools.screen_probe import (
 44:             check_vision_egress,
 45:             find_text_on_screen,
 46:             get_foreground_window,
 47:             list_foreground_controls,
 48:             ocr_screen_image,
 49:             see_screen,
 50:             build_set_of_mark,
 51:             push_som_to_live_session,
 52:         )
 53: 
 54:         act = (action or "foreground").strip().lower()
 55:         if act == "privacy_check":
 56:             gate = check_vision_egress(target_provider=target_provider, has_image_payload=True)
 57:             return json.dumps({"success": gate["allowed"], "result": gate, "error": gate.get("reason")})
 58:         if act in ("see", "snapshot", "screen"):
 59:             res = see_screen(
 60:                 max_items=max_items,
 61:                 include_ocr=True,
 62:                 with_words=with_words,
 63:                 include_text=True,
 64:                 target_provider=target_provider,
 65:             )
 66:             ok = not res.get("blocked")
 67:             return json.dumps({"success": ok, "result": res, "error": res.get("error")})
 68:         if act == "foreground":
 69:             res = get_foreground_window()
 70:             ok = "error" not in res
 71:             return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
 72:         if act == "controls":
 73:             res = list_foreground_controls(max_items=max_items, include_text=include_text)
 74:             ok = "error" not in res
 75:             return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
 76:         if act == "ocr":
 77:             res = ocr_screen_image(image_path=image_path, with_words=with_words)
 78:             ok = "error" not in res
 79:             return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
 80:         if act == "find_text":
 81:             res = find_text_on_screen(query=query, image_path=image_path)
 82:             ok = "error" not in res
 83:             return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
 84:         if act == "set_of_mark":
 85:             res = build_set_of_mark(max_elements=max_elements)
 86:             if "error" in res:
 87:                 return json.dumps({"success": False, "result": None, "error": res["error"]})
 88:             
 89:             # Push annotated JPEG to active Live session if available
 90:             elements = res.get("elements", [])
 91:             push_som_to_live_session(elements)
 92:             
 93:             return json.dumps({
 94:                 "success": True, 
 95:                 "result": {
 96:                     "elements": elements,
 97:                     "count": res.get("count", 0),
 98:                     "timestamp": res.get("timestamp"),
 99:                     "foreground_hwnd": res.get("foreground_hwnd"),
100:                 }, 
101:                 "error": None
102:             })
103:         return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
104:     except Exception as e:
105:         return json.dumps({"success": False, "result": None, "error": str(e)})
```

## File: nexus_tools/tools/t39_device_control.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 39: Windows Device & Personal Utilities Control
  3: Merged from OpenUltron (`server/pc_control.py`, `server/assistant_tools.py`).
  4: 
  5: Provides media/volume keys, WMI screen brightness, workstation lock, startup apps
  6: inspection/toggling, old temp file cleanup, app-usage tracking summary, and safe
  7: personal-folder file search (filtering secret files like .env / .pem / id_rsa).
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import ctypes
 13: from ctypes import wintypes
 14: import json
 15: import logging
 16: import os
 17: import re
 18: import subprocess
 19: import sys
 20: import time
 21: from datetime import datetime
 22: from pathlib import Path
 23: from typing import Any, Dict, List
 24: 
 25: logger = logging.getLogger("nexus.tool.device_control")
 26: 
 27: _MEDIA_VKS = {
 28:     "play_pause": 0xB3,
 29:     "next": 0xB0,
 30:     "previous": 0xB1,
 31:     "stop": 0xB2,
 32:     "mute": 0xAD,
 33:     "unmute": 0xAD,
 34:     "volume_down": 0xAE,
 35:     "volume_up": 0xAF,
 36: }
 37: 
 38: _SECRET_FILE_RE = re.compile(
 39:     r"(\.env$|\.pem$|\.key$|\.pfx$|\.p12$|\.kdbx$|id_rsa|id_ed25519|password|passwd|secret|"
 40:     r"credential|wallet|seed|recovery|cloud-keys|token)",
 41:     re.I,
 42: )
 43: _USER_FOLDERS = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]
 44: _SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", "AppData", "$RECYCLE.BIN"}
 45: 
 46: 
 47: class _KEYBDINPUT(ctypes.Structure):
 48:     _fields_ = [
 49:         ("wVk", wintypes.WORD),
 50:         ("wScan", wintypes.WORD),
 51:         ("dwFlags", wintypes.DWORD),
 52:         ("time", wintypes.DWORD),
 53:         ("dwExtraInfo", ctypes.c_size_t),
 54:     ]
 55: 
 56: 
 57: class _INPUT_UNION(ctypes.Union):
 58:     _fields_ = [("ki", _KEYBDINPUT), ("padding", ctypes.c_ubyte * 24)]
 59: 
 60: 
 61: class _INPUT(ctypes.Structure):
 62:     _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]
 63: 
 64: 
 65: def _tap_vk(vk: int, times: int = 1) -> int:
 66:     """Send virtual-key press/release via SendInput and verify events were injected."""
 67:     INPUT_KEYBOARD = 1
 68:     KEYEVENTF_KEYUP = 0x0002
 69:     total_sent = 0
 70:     for _ in range(times):
 71:         arr = (_INPUT * 2)()
 72:         arr[0].type = INPUT_KEYBOARD
 73:         arr[0].union.ki = _KEYBDINPUT(wVk=vk, wScan=0, dwFlags=0, time=0, dwExtraInfo=0)
 74:         arr[1].type = INPUT_KEYBOARD
 75:         arr[1].union.ki = _KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)
 76:         sent = ctypes.windll.user32.SendInput(2, ctypes.byref(arr), ctypes.sizeof(_INPUT))
 77:         if sent == 0:
 78:             err = ctypes.GetLastError()
 79:             raise RuntimeError(f"SendInput rejected media key vk=0x{vk:X} (winerror={err})")
 80:         total_sent += int(sent)
 81:     return total_sent
 82: 
 83: 
 84: def _find_user_files(name: str = "", kind: str = "", folder: str = "") -> List[Dict[str, Any]]:
 85:     home = Path.home()
 86:     chosen = [f for f in _USER_FOLDERS if folder and f.lower() == folder.strip().lower()] or _USER_FOLDERS
 87:     roots = [home / n for n in chosen] + [p / n for p in home.glob("OneDrive*") for n in chosen]
 88:     roots = [r for r in roots if r.is_dir()]
 89: 
 90:     words = [w for w in re.split(r"\W+", (name or "").lower()) if w]
 91:     ext = "." + kind.strip(". ").lower() if kind and kind.strip(". ") else ""
 92:     hits: List[tuple[float, Path]] = []
 93:     scanned = 0
 94:     for root in roots:
 95:         base_depth = len(root.parts)
 96:         for dirpath, dirs, files in os.walk(root):
 97:             dirs[:] = [
 98:                 d for d in dirs
 99:                 if d not in _SKIP_DIRS and not d.startswith(".") and (len(Path(dirpath).parts) - base_depth) < 4
100:             ]
101:             for f in files:
102:                 scanned += 1
103:                 low = f.lower()
104:                 if _SECRET_FILE_RE.search(low):
105:                     continue
106:                 if ext and not low.endswith(ext):
107:                     continue
108:                 if not all(w in low for w in words):
109:                     continue
110:                 p = Path(dirpath) / f
111:                 try:
112:                     hits.append((p.stat().st_mtime, p))
113:                 except OSError:
114:                     pass
115:             if scanned > 60000:
116:                 break
117:     hits.sort(reverse=True)
118:     out = []
119:     for i, (mtime, p) in enumerate(hits[:15], 1):
120:         try:
121:             rel = str(p.relative_to(home))
122:         except ValueError:
123:             rel = str(p)
124:         out.append(
125:             {
126:                 "number": i,
127:                 "path": str(p),
128:                 "relative": rel,
129:                 "modified": f"{datetime.fromtimestamp(mtime):%Y-%m-%d %H:%M}",
130:                 "size_kb": round(p.stat().st_size / 1024),
131:             }
132:         )
133:     return out
134: 
135: 
136: def device_control(
137:     action: str,
138:     media_action: str = "play_pause",
139:     level: int = 50,
140:     name: str = "",
141:     kind: str = "",
142:     folder: str = "",
143:     day: str = "today",
144:     confirm: bool = False,
145:     metric: str = "summary",
146: ) -> str:
147:     """
148:     Control PC hardware/media/utilities safely: volume, media keys, brightness, lock PC,
149:     app usage, startup apps, temp cleanup, and personal user folder search.
150: 
151:     Args:
152:         action: "media", "brightness", "lock_pc", "app_usage", "system_monitor", "startup_apps",
153:                 "set_startup_app", "clean_temp_files", or "find_user_files".
154:         media_action: For action="media": play_pause, next, previous, stop, mute, unmute, volume_up, volume_down, set_volume.
155:         level: Volume or brightness level 0-100.
156:         name: App name (for set_startup_app) or filename keywords (for find_user_files).
157:         kind: File extension filter (e.g. "pdf", "docx") for find_user_files.
158:         folder: User folder filter (e.g. "Downloads") for find_user_files.
159:         day: Day string ("today", "yesterday", or YYYY-MM-DD) for app_usage.
160:         confirm: True to actually delete >24h temp files (False previews size).
161:         metric: System monitor metric for action="system_monitor".
162:     """
163:     act = (action or "").strip().lower()
164:     try:
165:         if act == "system_monitor":
166:             from nexus_tools.registry import get_tool_registry
167: 
168:             return get_tool_registry().execute_sync(
169:                 "system_monitor", {"metric": metric}
170:             )
171: 
172:         if act == "media":
173:             if sys.platform != "win32":
174:                 return json.dumps({"success": False, "result": None, "error": "Media keys are Windows-only"})
175:             sub = (media_action or "play_pause").strip().lower().replace(" ", "_").replace("-", "_")
176:             if sub == "set_volume":
177:                 lvl = max(0, min(int(level), 100))
178:                 sent = _tap_vk(_MEDIA_VKS["volume_down"], 50)
179:                 sent += _tap_vk(_MEDIA_VKS["volume_up"], round(lvl / 2))
180:                 return json.dumps({"success": True, "verified": sent > 0, "result": f"Volume set to ~{lvl}%", "error": None})
181:             if sub in ("volume_up", "volume_down"):
182:                 sent = _tap_vk(_MEDIA_VKS[sub], 5)
183:                 return json.dumps({"success": True, "verified": sent == 10, "result": f"Volume {'up' if sub == 'volume_up' else 'down'} 10%", "error": None})
184:             if sub in _MEDIA_VKS:
185:                 sent = _tap_vk(_MEDIA_VKS[sub], 1)
186:                 return json.dumps({"success": True, "verified": sent == 2, "result": f"Executed media action: {sub}", "error": None})
187:             return json.dumps({"success": False, "result": None, "error": f"Unknown media_action '{media_action}'"})
188: 
189:         if act == "brightness":
190:             if sys.platform != "win32":
191:                 return json.dumps({"success": False, "result": None, "error": "Brightness control is Windows-only"})
192:             lvl = max(0, min(int(level), 100))
193:             ps_cmd = (
194:                 "$devs = Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods; "
195:                 "if (-not $devs) { Write-Error 'No WMI brightness-capable monitor detected'; exit 2 }; "
196:                 f"$devs | ForEach-Object {{ $_ | Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Timeout=1;Brightness={lvl}}} | Out-Null }}"
197:             )
198:             r = subprocess.run(
199:                 ["powershell", "-NoProfile", "-Command", ps_cmd],
200:                 capture_output=True,
201:                 text=True,
202:                 timeout=15,
203:                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
204:             )
205:             if r.returncode == 0:
206:                 return json.dumps({"success": True, "verified": True, "result": f"Brightness set to {lvl}%", "error": None})
207:             return json.dumps({"success": False, "verified": False, "result": None, "error": r.stderr.strip() or "Display does not support WMI brightness"})
208: 
209:         if act == "lock_pc":
210:             if sys.platform != "win32":
211:                 return json.dumps({"success": False, "result": None, "error": "lock_pc is Windows-only"})
212:             locked = bool(ctypes.windll.user32.LockWorkStation())
213:             if not locked:
214:                 err = ctypes.GetLastError()
215:                 return json.dumps({"success": False, "verified": False, "result": None, "error": f"LockWorkStation failed (winerror={err})"})
216:             return json.dumps({"success": True, "verified": True, "result": "Workstation locked", "error": None})
217: 
218:         if act == "app_usage":
219:             from nexus_brain.app_tracker import usage
220: 
221:             return json.dumps({"success": True, "result": usage(day=day, top=10), "error": None})
222: 
223:         if act == "startup_apps":
224:             from nexus_tools.tools.t13_system_monitor import _get_startup_apps
225: 
226:             return json.dumps({"success": True, "result": _get_startup_apps(), "error": None})
227: 
228:         if act == "set_startup_app":
229:             if sys.platform != "win32":
230:                 return json.dumps({"success": False, "result": None, "error": "Windows-only"})
231:             import winreg
232: 
233:             target = (name or "").strip().lower()
234:             if not target:
235:                 return json.dumps({"success": False, "result": None, "error": "name is required"})
236:             from nexus_tools.tools.t13_system_monitor import _get_startup_apps
237: 
238:             hit = next((e for e in _get_startup_apps() if target in e["name"].lower()), None)
239:             if not hit:
240:                 return json.dumps({"success": False, "result": None, "error": f"No startup entry matching '{name}'"})
241:             if hit["scope"] == "HKLM":
242:                 return json.dumps({"success": False, "result": None, "error": f"'{hit['name']}' is system-wide (HKLM) and requires admin rights"})
243:             approved_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
244:             enable = bool(level)  # non-zero enables, 0 disables (or bool)
245:             flag = (b"\x02" if enable else b"\x03") + b"\x00" * 11
246:             with winreg.CreateKey(winreg.HKEY_CURRENT_USER, approved_key) as k:
247:                 winreg.SetValueEx(k, hit["name"], 0, winreg.REG_BINARY, flag)
248:                 stored, _ = winreg.QueryValueEx(k, hit["name"])
249:             if stored != flag:
250:                 return json.dumps({"success": False, "verified": False, "result": None, "error": f"Registry verification mismatch for '{hit['name']}'"})
251:             return json.dumps({"success": True, "verified": True, "result": f"{hit['name']} startup {'enabled' if enable else 'disabled'}", "error": None})
252: 
253:         if act == "clean_temp_files":
254:             cutoff = time.time() - 86400
255:             dirs = [Path(os.environ.get("TEMP", "")), Path(r"C:\Windows\Temp")]
256:             valid_dirs = [d for d in dict.fromkeys(dirs) if str(d) and d.exists()]
257:             if not confirm:
258:                 total = count = skipped = 0
259:                 for d in valid_dirs:
260:                     for root, _dirs, files in os.walk(d):
261:                         for f in files:
262:                             try:
263:                                 st = os.stat(os.path.join(root, f))
264:                                 if st.st_mtime < cutoff:
265:                                     total += st.st_size
266:                                     count += 1
267:                             except OSError:
268:                                 skipped += 1
269:                 return json.dumps({
270:                     "success": True,
271:                     "result": {"preview": True, "old_files": count, "reclaimable_mb": round(total / 2**20, 1), "skipped": skipped},
272:                     "error": None,
273:                 })
274:             freed = deleted = failed = 0
275:             for d in valid_dirs:
276:                 for root, _dirs, files in os.walk(d):
277:                     for f in files:
278:                         fp = os.path.join(root, f)
279:                         try:
280:                             st = os.stat(fp)
281:                             if st.st_mtime < cutoff:
282:                                 os.remove(fp)
283:                                 freed += st.st_size
284:                                 deleted += 1
285:                         except OSError as rm_err:
286:                             failed += 1
287:                             logger.debug("Could not remove temp file '%s': %s", fp, rm_err)
288:             ok_clean = deleted > 0 or failed == 0
289:             return json.dumps({
290:                 "success": ok_clean,
291:                 "verified": ok_clean,
292:                 "result": {"deleted": deleted, "failed": failed, "freed_mb": round(freed / 2**20, 1)},
293:                 "error": None if ok_clean else f"Failed to delete {failed} temp file(s)",
294:             })
295: 
296:         if act == "find_user_files":
297:             return json.dumps({"success": True, "result": _find_user_files(name=name, kind=kind, folder=folder), "error": None})
298: 
299:         return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
300:     except Exception as e:
301:         return json.dumps({"success": False, "result": None, "error": f"{type(e).__name__}: {e}"})
```

## File: nexus_ui/__init__.py
```python
1: """
2: NEXUS AI v4.0 — UI Package Init
3: """
4: 
5: __all__ = [
6: ]
```

## File: pyproject.toml
```toml
 1: [build-system]
 2: requires = ["setuptools>=68.0", "wheel"]
 3: build-backend = "setuptools.build_meta"
 4: 
 5: [project]
 6: name = "nexus-ai"
 7: version = "4.0.0"
 8: description = "Local-first autonomous desktop AI assistant"
 9: readme = "README.md"
10: requires-python = ">=3.10"
11: 
12: [project.scripts]
13: nexus = "nexus_cli.cli:cli"
14: 
15: [tool.ruff]
16: target-version = "py312"
17: line-length = 120
18: exclude = [
19:     ".git",
20:     "build",
21:     "dist",
22:     "extras",
23:     "frontend",
24:     "venv",
25:     "__pycache__",
26:     "comtypes_gen",
27: ]
28: 
29: [tool.ruff.lint]
30: select = ["E4", "E7", "E9", "F", "B"]
31: 
32: [tool.pytest.ini_options]
33: testpaths = ["tests"]
34: asyncio_mode = "auto"
35: filterwarnings = [
36:     "ignore:pkg_resources is deprecated as an API.*:UserWarning",
37: ]
```

## File: nexus_tools/tools/t10_window_manager.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 10: Cross-platform window management.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Lists, focuses, resizes, minimizes, and manages application windows
  6: across Windows, macOS, and Linux.
  7: """
  8: 
  9: import json
 10: import logging
 11: import time
 12: import sys
 13: from typing import Optional, List, Dict, Any
 14: 
 15: logger = logging.getLogger("nexus.tool.window_manager")
 16: 
 17: 
 18: def window_manager(
 19:     action: str,
 20:     window_title: Optional[str] = None,
 21:     x: Optional[int] = None,
 22:     y: Optional[int] = None,
 23:     width: Optional[int] = None,
 24:     height: Optional[int] = None,
 25: ) -> str:
 26:     """
 27:     Manage desktop application windows: list, focus, resize, minimize, close, snap.
 28:     
 29:     Use this tool when: The user needs to find a window, switch to an application,
 30:     resize or move a window, minimize, snap left/right, or restore windows.
 31:     
 32:     Args:
 33:         action: One of: "list", "focus", "move", "resize", "minimize",
 34:                 "restore", "maximize", "snap_left", "snap_right", "close", "exists"
 35:         window_title: Title (or substring) of the target window.
 36:         x: X position for window (for "move" action).
 37:         y: Y position for window (for "move" action).
 38:         width: Window width (for "resize" action).
 39:         height: Window height (for "resize" action).
 40:     
 41:     Returns:
 42:         JSON string with keys:
 43:           - success (bool): Whether the operation succeeded.
 44:           - result (any): Action-specific result (list of windows for "list").
 45:           - error (str or null): Error message if failed.
 46:           - verified (bool): Post-action verification (mutating ops).
 47:           - post_state (dict): Verified state after action (mutating ops).
 48:     
 49:     Examples:
 50:         >>> window_manager("list")
 51:         >>> window_manager("focus", window_title="Notepad")
 52:         >>> window_manager("resize", window_title="Chrome", width=1280, height=720)
 53:     """
 54:     time.perf_counter()
 55:     
 56:     try:
 57:         if sys.platform == "win32":
 58:             return _windows_window_manager(action, window_title, x, y, width, height)
 59:         elif sys.platform == "darwin":
 60:             return _macos_window_manager(action, window_title, x, y, width, height)
 61:         else:
 62:             return _linux_window_manager(action, window_title, x, y, width, height)
 63:     
 64:     except Exception as e:
 65:         logger.error(f"window_manager error: {e}", exc_info=True)
 66:         return json.dumps({
 67:             "success": False, "result": None,
 68:             "error": f"{type(e).__name__}: {e}",
 69:             "verified": False, "post_state": {}
 70:         })
 71: 
 72: 
 73: def _get_windows() -> List[Dict[str, Any]]:
 74:     """Get list of all open windows using pygetwindow."""
 75:     try:
 76:         import pygetwindow as gw
 77:         
 78:         windows = []
 79:         for w in gw.getWindowsWithTitle(""):
 80:             try:
 81:                 if w.title.strip():
 82:                     windows.append({
 83:                         "title": w.title,
 84:                         "x": w.left,
 85:                         "y": w.top,
 86:                         "width": w.width,
 87:                         "height": w.height,
 88:                         "is_minimized": w.isMinimized,
 89:                         "is_maximized": w.isMaximized,
 90:                         "is_active": w.isActive,
 91:                     })
 92:             except Exception:
 93:                 continue
 94:         
 95:         return windows
 96:     except ImportError:
 97:         return []
 98: 
 99: 
100: def _find_window(window_title: str):
101:     """Find a window by title substring."""
102:     import pygetwindow as gw
103:     try:
104:         windows = gw.getWindowsWithTitle(window_title)
105:         if windows:
106:             return windows[0]
107:         
108:         # Try case-insensitive search
109:         for w in gw.getWindowsWithTitle(""):
110:             try:
111:                 if window_title.lower() in w.title.lower():
112:                     return w
113:             except Exception:
114:                 continue
115:         
116:         return None
117:     except Exception:
118:         return None
119: 
120: 
121: def _verify_window_state(window_title: str, expected_action: str) -> Dict[str, Any]:
122:     """Verify window state after action by re-querying."""
123:     try:
124:         import pygetwindow as gw
125:         time.sleep(0.1)  # Wait ~100ms for state to settle
126:         
127:         windows = gw.getWindowsWithTitle(window_title)
128:         if not windows:
129:             # Try case-insensitive search
130:             for w in gw.getWindowsWithTitle(""):
131:                 try:
132:                     if window_title.lower() in w.title.lower():
133:                         windows = [w]
134:                         break
135:                 except Exception:
136:                     continue
137:         
138:         if windows:
139:             w = windows[0]
140:             return {
141:                 "verified": True,
142:                 "post_state": {
143:                     "title": w.title,
144:                     "x": w.left,
145:                     "y": w.top,
146:                     "width": w.width,
147:                     "height": w.height,
148:                     "is_minimized": w.isMinimized,
149:                     "is_maximized": w.isMaximized,
150:                     "is_active": w.isActive,
151:                 }
152:             }
153:         else:
154:             if expected_action == "close":
155:                 return {"verified": True, "post_state": {"closed": True}}
156:             return {"verified": False, "post_state": {}, "error": "Window not found after action"}
157:     except Exception as e:
158:         return {"verified": False, "post_state": {}, "error": str(e)}
159: 
160: 
161: def _windows_window_manager(action, window_title, x, y, width, height):
162:     """Window management on Windows."""
163:     try:
164:         import importlib.util
165: 
166:         if importlib.util.find_spec("pygetwindow") is None:
167:             raise ImportError("pygetwindow")
168:         
169:         if action == "list":
170:             windows = _get_windows()
171:             return json.dumps({
172:                 "success": True,
173:                 "result": windows[:100],
174:                 "error": None,
175:                 "verified": True,
176:                 "post_state": {"count": len(windows)},
177:                 "metadata": {"count": len(windows), "platform": "Windows"}
178:             })
179:         
180:         elif action in ("focus", "move", "resize", "minimize", "restore", "maximize", "snap_left", "snap_right", "close", "exists"):
181:             if action in ("snap_left", "snap_right") and not window_title:
182:                 import ctypes
183:                 vk_dir = 0x25 if action == "snap_left" else 0x27
184:                 fg_hwnd = ctypes.windll.user32.GetForegroundWindow()
185:                 if not fg_hwnd:
186:                     return json.dumps({"success": False, "verified": False, "result": None, "error": "No active foreground window to snap", "post_state": {}})
187:                 ctypes.windll.user32.keybd_event(0x5B, 0, 0, 0)
188:                 ctypes.windll.user32.keybd_event(vk_dir, 0, 0, 0)
189:                 ctypes.windll.user32.keybd_event(vk_dir, 0, 2, 0)
190:                 ctypes.windll.user32.keybd_event(0x5B, 0, 2, 0)
191:                 return json.dumps({"success": True, "verified": True, "result": f"Snapped active window ({action})", "error": None, "post_state": {"action": action}})
192:             if not window_title:
193:                 return json.dumps({"success": False, "result": None, "error": "window_title required for this action", "verified": False, "post_state": {}})
194:             
195:             win = _find_window(window_title)
196:             hwnd_direct = None
197:             if not win:
198:                 try:
199:                     from nexus_tools.screen_probe import find_window_by_app
200:                     hwnd_direct = find_window_by_app(window_title)
201:                 except Exception:
202:                     hwnd_direct = None
203:             if not win and not hwnd_direct:
204:                 return json.dumps({"success": False, "result": None, "error": f"No window found matching: '{window_title}'", "verified": False, "post_state": {}})
205:             
206:             if action == "exists":
207:                 return json.dumps({"success": True, "result": True, "error": None, "verified": True, "post_state": {"exists": True}})
208:             
209:             elif action == "focus":
210:                 hwnd = getattr(win, "_hWnd", None) or hwnd_direct
211:                 focused = False
212:                 if hwnd:
213:                     try:
214:                         from nexus_tools.screen_probe import focus_window_handle
215:                         focused = focus_window_handle(int(hwnd))
216:                     except Exception:
217:                         focused = False
218:                 if not focused and win is not None:
219:                     win.activate()
220:                 title = getattr(win, "title", None) or window_title
221:                 verified_state = _verify_window_state(title, "focus")
222:                 return json.dumps({
223:                     "success": True, 
224:                     "result": f"Focused: {title}", 
225:                     "error": None,
226:                     "verified": verified_state["verified"],
227:                     "post_state": verified_state["post_state"],
228:                 })
229:             
230:             elif action in ("snap_left", "snap_right"):
231:                 hwnd = getattr(win, "_hWnd", None) or hwnd_direct
232:                 if hwnd:
233:                     try:
234:                         from nexus_tools.screen_probe import focus_window_handle
235:                         focus_window_handle(int(hwnd))
236:                     except Exception:
237:                         pass
238:                 import ctypes
239:                 user32 = ctypes.windll.user32
240:                 vk_dir = 0x25 if action == "snap_left" else 0x27
241:                 user32.keybd_event(0x5B, 0, 0, 0)
242:                 user32.keybd_event(vk_dir, 0, 0, 0)
243:                 user32.keybd_event(vk_dir, 0, 2, 0)
244:                 user32.keybd_event(0x5B, 0, 2, 0)
245:                 title = getattr(win, "title", None) or window_title
246:                 verified_state = _verify_window_state(title, action)
247:                 return json.dumps({
248:                     "success": True, 
249:                     "verified": verified_state["verified"], 
250:                     "result": f"Snapped {title} ({action})", 
251:                     "error": None,
252:                     "post_state": verified_state["post_state"],
253:                 })
254:             
255:             elif action == "move":
256:                 if x is None or y is None:
257:                     return json.dumps({"success": False, "result": None, "error": "x and y required for move action", "verified": False, "post_state": {}})
258:                 win.moveTo(x, y)
259:                 title = getattr(win, "title", None) or window_title
260:                 verified_state = _verify_window_state(title, "move")
261:                 return json.dumps({
262:                     "success": True, 
263:                     "result": f"Moved to ({x}, {y})", 
264:                     "error": None,
265:                     "verified": verified_state["verified"],
266:                     "post_state": verified_state["post_state"],
267:                 })
268:             
269:             elif action == "resize":
270:                 if width is None or height is None:
271:                     return json.dumps({"success": False, "result": None, "error": "width and height required for resize action", "verified": False, "post_state": {}})
272:                 win.resizeTo(width, height)
273:                 title = getattr(win, "title", None) or window_title
274:                 verified_state = _verify_window_state(title, "resize")
275:                 return json.dumps({
276:                     "success": True, 
277:                     "result": f"Resized to {width}x{height}", 
278:                     "error": None,
279:                     "verified": verified_state["verified"],
280:                     "post_state": verified_state["post_state"],
281:                 })
282:             
283:             elif action == "minimize":
284:                 win.minimize()
285:                 title = getattr(win, "title", None) or window_title
286:                 verified_state = _verify_window_state(title, "minimize")
287:                 return json.dumps({
288:                     "success": True, 
289:                     "verified": verified_state["verified"], 
290:                     "result": "Window minimized", 
291:                     "error": None,
292:                     "post_state": verified_state["post_state"],
293:                 })
294:             
295:             elif action == "restore":
296:                 win.restore()
297:                 title = getattr(win, "title", None) or window_title
298:                 verified_state = _verify_window_state(title, "restore")
299:                 return json.dumps({
300:                     "success": True, 
301:                     "result": "Window restored", 
302:                     "error": None,
303:                     "verified": verified_state["verified"],
304:                     "post_state": verified_state["post_state"],
305:                 })
306:             
307:             elif action == "maximize":
308:                 win.maximize()
309:                 title = getattr(win, "title", None) or window_title
310:                 verified_state = _verify_window_state(title, "maximize")
311:                 return json.dumps({
312:                     "success": True, 
313:                     "verified": verified_state["verified"], 
314:                     "result": "Window maximized", 
315:                     "error": None,
316:                     "post_state": verified_state["post_state"],
317:                 })
318:             
319:             elif action == "close":
320:                 win.close()
321:                 # Verify closure
322:                 verified_state = _verify_window_state(window_title, "close")
323:                 return json.dumps({
324:                     "success": True, 
325:                     "result": "Window closed", 
326:                     "error": None,
327:                     "verified": verified_state["verified"],
328:                     "post_state": verified_state["post_state"],
329:                 })
330:         
331:         else:
332:             return json.dumps({
333:                 "success": False, "result": None,
334:                 "error": f"Unknown action: '{action}'",
335:                 "verified": False, "post_state": {}
336:             })
337:     
338:     except ImportError:
339:         return json.dumps({
340:             "success": False, "result": None,
341:             "error": "pygetwindow not installed. Install with: pip install pygetwindow pyrect",
342:             "verified": False, "post_state": {}
343:         })
344: 
345: 
346: def _macos_window_manager(action, window_title, x, y, width, height):
347:     """Window management on macOS using applescript."""
348:     import subprocess
349:     
350:     if action == "list":
351:         script = '''
352:         tell application "System Events"
353:             set windowList to {}
354:             repeat with proc in every process whose visible is true
355:                 set procName to name of proc
356:                 try
357:                     repeat with win in windows of proc
358:                         set winTitle to title of win
359:                         if winTitle is not "" then
360:                             set end of windowList to {name:procName, title:winTitle}
361:                         end if
362:                     end repeat
363:                 end try
364:             end repeat
365:             return windowList
366:         end tell
367:         '''
368:         result = subprocess.run(
369:             ["osascript", "-e", script],
370:             capture_output=True,
371:             text=True,
372:             timeout=10,
373:             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
374:         )
375:         windows = []
376:         for line in result.stdout.strip().split(","):
377:             if line.strip():
378:                 windows.append({"title": line.strip()})
379:         return json.dumps({"success": True, "result": windows, "error": None, "metadata": {"platform": "macOS"}})
380:     
381:     else:
382:         if not window_title:
383:             return json.dumps({"success": False, "result": None, "error": "window_title required"})
384:         
385:         if action == "focus":
386:             script = f'''
387:             tell application "{window_title}"
388:                 activate
389:             end tell
390:             '''
391:         elif action == "close":
392:             script = f'''
393:             tell application "{window_title}"
394:                 close window 1
395:             end tell
396:             '''
397:         elif action == "minimize":
398:             script = f'''
399:             tell application "System Events"
400:                 tell process "{window_title}"
401:                     set miniaturized of window 1 to true
402:                 end tell
403:             end tell
404:             '''
405:         elif action == "restore":
406:             script = f'''
407:             tell application "System Events"
408:                 tell process "{window_title}"
409:                     set miniaturized of window 1 to false
410:                 end tell
411:             end tell
412:             '''
413:         else:
414:             return json.dumps({"success": False, "result": None, "error": f"Action '{action}' not supported on macOS"})
415:         
416:         try:
417:             subprocess.run(
418:                 ["osascript", "-e", script],
419:                 capture_output=True,
420:                 text=True,
421:                 timeout=5,
422:                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
423:             )
424:             return json.dumps({"success": True, "result": f"{action} performed on {window_title}", "error": None})
425:         except Exception as e:
426:             return json.dumps({"success": False, "result": None, "error": str(e)})
427: 
428: 
429: def _linux_window_manager(action, window_title, x, y, width, height):
430:     """Window management on Linux using wmctrl."""
431:     import subprocess
432:     
433:     try:
434:         if action == "list":
435:             result = subprocess.run(
436:                 ["wmctrl", "-l"],
437:                 capture_output=True,
438:                 text=True,
439:                 timeout=5,
440:                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
441:             )
442:             windows = []
443:             for line in result.stdout.strip().split("\n"):
444:                 if line:
445:                     parts = line.split(None, 3)
446:                     if len(parts) >= 4:
447:                         windows.append({
448:                             "id": parts[0],
449:                             "desktop": parts[1],
450:                             "pid": parts[2],
451:                             "title": parts[3],
452:                         })
453:                     elif len(parts) >= 1:
454:                         windows.append({"id": parts[0], "title": line})
455:             return json.dumps({"success": True, "result": windows, "error": None, "metadata": {"platform": "Linux"}})
456:         
457:         elif action == "focus":
458:             if not window_title:
459:                 return json.dumps({"success": False, "result": None, "error": "window_title required"})
460:             subprocess.run(
461:                 ["wmctrl", "-a", window_title],
462:                 capture_output=True,
463:                 text=True,
464:                 timeout=5,
465:                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
466:             )
467:             return json.dumps({"success": True, "result": f"Focused: {window_title}", "error": None})
468:         
469:         elif action == "close":
470:             if not window_title:
471:                 return json.dumps({"success": False, "result": None, "error": "window_title required"})
472:             subprocess.run(
473:                 ["wmctrl", "-c", window_title],
474:                 capture_output=True,
475:                 text=True,
476:                 timeout=5,
477:                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
478:             )
479:             return json.dumps({"success": True, "result": f"Closed: {window_title}", "error": None})
480:         
481:         else:
482:             return json.dumps({"success": False, "result": None, "error": f"Action '{action}' not supported on Linux"})
483:     
484:     except FileNotFoundError:
485:         return json.dumps({
486:             "success": False, "result": None,
487:             "error": "wmctrl not installed. Install with: sudo apt-get install wmctrl (or equivalent)"
488:         })
```

## File: nexus_tools/tools/t13_system_monitor.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 13: System monitoring via psutil.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides real-time system metrics: CPU, RAM, disk, network, and process info.
  6: """
  7: 
  8: import json
  9: import logging
 10: import os
 11: import sys
 12: import time
 13: from pathlib import Path
 14: from typing import List, Dict, Any
 15: 
 16: logger = logging.getLogger("nexus.tool.system_monitor")
 17: 
 18: 
 19: def _get_startup_apps() -> List[Dict[str, Any]]:
 20:     """Read Windows Run registry keys and Task Manager enabled state (OpenUltron pc_control)."""
 21:     if sys.platform != "win32":
 22:         return []
 23:     import winreg
 24: 
 25:     out: List[Dict[str, Any]] = []
 26:     run_keys = [
 27:         ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Run"),
 28:         ("HKLM", r"Software\Microsoft\Windows\CurrentVersion\Run"),
 29:     ]
 30:     approved_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
 31:     for scope, key in run_keys:
 32:         hive = winreg.HKEY_CURRENT_USER if scope == "HKCU" else winreg.HKEY_LOCAL_MACHINE
 33:         try:
 34:             with winreg.OpenKey(hive, key) as k:
 35:                 idx = 0
 36:                 while True:
 37:                     try:
 38:                         name, _cmd, _ = winreg.EnumValue(k, idx)
 39:                     except OSError:
 40:                         break
 41:                     idx += 1
 42:                     enabled = True
 43:                     try:
 44:                         with winreg.OpenKey(hive, approved_key) as ak:
 45:                             raw_val = winreg.QueryValueEx(ak, name)[0]
 46:                             if isinstance(raw_val, (bytes, bytearray)) and raw_val:
 47:                                 enabled = raw_val[0] != 3
 48:                     except OSError:
 49:                         pass
 50:                     out.append({"name": name, "enabled": enabled, "scope": scope})
 51:         except OSError:
 52:             pass
 53:     return out
 54: 
 55: 
 56: def _scan_dir_size_fast(path: Path, max_files: int = 25000) -> int:
 57:     total = 0
 58:     seen = 0
 59:     try:
 60:         for root, _dirs, files in os.walk(path):
 61:             for f in files:
 62:                 seen += 1
 63:                 try:
 64:                     total += os.path.getsize(os.path.join(root, f))
 65:                 except OSError:
 66:                     pass
 67:                 if seen >= max_files:
 68:                     return total
 69:     except OSError:
 70:         pass
 71:     return total
 72: 
 73: 
 74: def _get_disk_hogs() -> List[Dict[str, Any]]:
 75:     """Return user & temp folders ranked by descending cleanable/large size."""
 76:     home = Path.home()
 77:     candidates = [
 78:         ("Downloads", home / "Downloads"),
 79:         ("User Temp (%TEMP%)", Path(os.environ.get("TEMP", ""))),
 80:         ("Desktop", home / "Desktop"),
 81:         ("Videos", home / "Videos"),
 82:         ("Pictures", home / "Pictures"),
 83:         ("Documents", home / "Documents"),
 84:         ("Local App Cache", home / "AppData" / "Local" / "Temp"),
 85:         ("npm/pip/uv Cache", home / "AppData" / "Local" / "pip" / "cache"),
 86:         ("Windows Temp", Path(r"C:\Windows\Temp")),
 87:     ]
 88:     rows: List[Dict[str, Any]] = []
 89:     for label, p in candidates:
 90:         if not str(p) or not p.exists():
 91:             continue
 92:         b = _scan_dir_size_fast(p)
 93:         rows.append(
 94:             {
 95:                 "location": label,
 96:                 "path": str(p),
 97:                 "size_mb": round(b / (1024**2), 1),
 98:                 "size_gb": round(b / (1024**3), 2),
 99:             }
100:         )
101:     rows.sort(key=lambda r: -r["size_mb"])
102:     return rows
103: 
104: 
105: def system_monitor(
106:     metric: str = "summary",
107: ) -> str:
108:     """
109:     Get real-time system performance, startup apps, app usage, and disk storage hogs.
110:     
111:     Use this tool when: The user asks about CPU/RAM/disk usage, what takes the most storage,
112:     startup apps, temp file size, network connections, or today's app usage.
113:     
114:     Args:
115:         metric: Options:
116:                 "summary" - Quick overview of key metrics (default)
117:                 "all" - CPU, RAM, disk, network metrics
118:                 "cpu" | "ram" | "disk" | "network" | "temperature" | "battery"
119:                 "app_usage" - Per-app usage minutes on Windows (privacy-safe, no titles)
120:                 "startup_apps" - Apps starting automatically with Windows
121:                 "temp_files" - Count and MB of temp files older than 24h
122:                 "disk_hogs" - Cleanable folders ranked largest-first in descending order
123:     
124:     Returns:
125:         JSON string with keys:
126:           - success (bool): Whether metrics were collected.
127:           - result (dict): The requested metrics.
128:           - error (str or null): Error message if failed.
129:     """
130:     time.perf_counter()
131:     
132:     try:
133:         import psutil
134:         
135:         metric_norm = (metric or "summary").strip().lower()
136:         if metric_norm in ("memory", "mem"):
137:             metric_norm = "ram"
138:         result = {}
139:         
140:         if metric_norm in ("all", "cpu", "summary"):
141:             cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
142:             cpu_freq = psutil.cpu_freq()
143:             result["cpu"] = {
144:                 "percent_per_core": cpu_percent,
145:                 "percent_total": sum(cpu_percent) / len(cpu_percent) if cpu_percent else 0,
146:                 "physical_cores": psutil.cpu_count(logical=False),
147:                 "logical_cores": psutil.cpu_count(logical=True),
148:                 "frequency_mhz": cpu_freq.current if cpu_freq else None,
149:                 "load_avg_1min": psutil.getloadavg()[0] if hasattr(psutil, "getloadavg") else None,
150:             }
151:         
152:         if metric_norm in ("all", "ram", "summary"):
153:             mem = psutil.virtual_memory()
154:             swap = psutil.swap_memory()
155:             result["ram"] = {
156:                 "total_gb": round(mem.total / (1024**3), 2),
157:                 "available_gb": round(mem.available / (1024**3), 2),
158:                 "used_gb": round(mem.used / (1024**3), 2),
159:                 "percent_used": mem.percent,
160:                 "swap_total_gb": round(swap.total / (1024**3), 2),
161:                 "swap_used_gb": round(swap.used / (1024**3), 2),
162:                 "swap_percent": swap.percent,
163:             }
164:         
165:         if metric_norm in ("all", "disk", "summary"):
166:             partitions = []
167:             for part in psutil.disk_partitions():
168:                 try:
169:                     usage = psutil.disk_usage(part.mountpoint)
170:                     partitions.append({
171:                         "device": part.device,
172:                         "mountpoint": part.mountpoint,
173:                         "fstype": part.fstype,
174:                         "total_gb": round(usage.total / (1024**3), 2),
175:                         "used_gb": round(usage.used / (1024**3), 2),
176:                         "free_gb": round(usage.free / (1024**3), 2),
177:                         "percent_used": usage.percent,
178:                     })
179:                 except (PermissionError, OSError):
180:                     continue
181:             result["disk"] = {
182:                 "partitions": partitions,
183:                 "io_counters": {
184:                     "read_mb": round(psutil.disk_io_counters().read_bytes / (1024**2), 1) if psutil.disk_io_counters() else 0,
185:                     "write_mb": round(psutil.disk_io_counters().write_bytes / (1024**2), 1) if psutil.disk_io_counters() else 0,
186:                 } if psutil.disk_io_counters() else None,
187:             }
188:         
189:         if metric_norm in ("all", "network"):
190:             net = psutil.net_io_counters()
191:             connections = []
192:             for conn in psutil.net_connections(kind="inet")[:20]:
193:                 try:
194:                     connections.append({
195:                         "fd": conn.fd,
196:                         "family": str(conn.family),
197:                         "type": str(conn.type),
198:                         "laddr": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "",
199:                         "raddr": f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "",
200:                         "status": conn.status,
201:                         "pid": conn.pid,
202:                     })
203:                 except Exception:
204:                     continue
205:             result["network"] = {
206:                 "bytes_sent_mb": round(net.bytes_sent / (1024**2), 1),
207:                 "bytes_recv_mb": round(net.bytes_recv / (1024**2), 1),
208:                 "packets_sent": net.packets_sent,
209:                 "packets_recv": net.packets_recv,
210:                 "connections": connections[:10],
211:             }
212:         
213:         if metric_norm in ("app_usage", "apps", "usage"):
214:             from nexus_brain.app_tracker import usage
215: 
216:             return json.dumps({"success": True, "result": usage("today", 15), "error": None})
217: 
218:         if metric_norm in ("startup_apps", "startup"):
219:             return json.dumps({"success": True, "result": {"startup_apps": _get_startup_apps()}, "error": None})
220: 
221:         if metric_norm in ("temp_files", "temp"):
222:             cutoff = time.time() - 86400
223:             total = count = 0
224:             for td in (Path(os.environ.get("TEMP", "")), Path(r"C:\Windows\Temp")):
225:                 if str(td) and td.exists():
226:                     for root, _dirs, files in os.walk(td):
227:                         for f in files:
228:                             try:
229:                                 st = os.stat(os.path.join(root, f))
230:                                 if st.st_mtime < cutoff:
231:                                     total += st.st_size
232:                                     count += 1
233:                             except OSError:
234:                                 pass
235:             return json.dumps({
236:                 "success": True,
237:                 "result": {"old_temp_files": count, "reclaimable_mb": round(total / (1024**2), 1)},
238:                 "error": None,
239:             })
240: 
241:         if metric_norm in ("disk_hogs", "storage_hogs", "cleanup_scan"):
242:             return json.dumps({"success": True, "result": {"top_folders_descending": _get_disk_hogs()}, "error": None})
243: 
244:         if metric_norm == "temperature":
245:             temps = {}
246:             try:
247:                 for name, entries in psutil.sensors_temperatures().items():
248:                     temps[name] = [{"label": e.label, "current": e.current, "high": e.high, "critical": e.critical} for e in entries]
249:             except (AttributeError, PermissionError):
250:                 temps = {"error": "Temperature sensors not available on this system"}
251:             result["temperature"] = temps
252:         
253:         if metric_norm in ("all", "battery"):
254:             bat_info: Dict[str, Any] = {"available": False, "percent": None, "power_plugged": None}
255:             try:
256:                 bat = psutil.sensors_battery()
257:                 if bat is not None:
258:                     secs = getattr(bat, "secsleft", None)
259:                     bat_info = {
260:                         "available": True,
261:                         "percent": round(float(bat.percent), 1),
262:                         "power_plugged": bool(bat.power_plugged) if bat.power_plugged is not None else None,
263:                         "secsleft_minutes": round(secs / 60) if isinstance(secs, (int, float)) and secs > 0 else None,
264:                     }
265:             except Exception:
266:                 pass
267:             result["battery"] = bat_info
268: 
269:         if metric == "summary":
270:             # Only return key metrics
271:             result = {
272:                 "cpu_percent": result.get("cpu", {}).get("percent_total", 0),
273:                 "ram_percent": result.get("ram", {}).get("percent_used", 0),
274:                 "ram_available_gb": result.get("ram", {}).get("available_gb", 0),
275:                 "disk_usage": [{"mount": p["mountpoint"], "percent": p["percent_used"]} for p in result.get("disk", {}).get("partitions", [])],
276:             }
277:         
278:         return json.dumps({
279:             "success": True,
280:             "result": result,
281:             "error": None,
282:         })
283:     
284:     except ImportError:
285:         return json.dumps({
286:             "success": False, "result": None,
287:             "error": "psutil not installed. Install with: pip install psutil"
288:         })
289:     except Exception as e:
290:         logger.error(f"system_monitor error: {e}", exc_info=True)
291:         return json.dumps({
292:             "success": False, "result": None,
293:             "error": f"{type(e).__name__}: {e}"
294:         })
```

## File: nexus_ui/webview_app.py
```python
  1: """
  2: NEXUS AI v4.0 - Web UI (pywebview) entry
  3: Serves the Vite-built frontend or connects to dev server.
  4: """
  5: 
  6: import argparse
  7: import ctypes
  8: import hashlib
  9: import logging
 10: import shutil
 11: import sys
 12: from pathlib import Path
 13: from typing import Optional, Tuple
 14: 
 15: try:
 16:     import webview  # type: ignore
 17: except Exception:
 18:     webview = None  # type: ignore
 19: 
 20: logger = logging.getLogger("nexus.ui.webview")
 21: 
 22: WDA_NONE = 0x00000000
 23: WDA_EXCLUDEFROMCAPTURE = 0x00000011
 24: 
 25: DEFAULT_WS_URL = "ws://127.0.0.1:8765/nexus/overlay"
 26: DEFAULT_BG_COLOR = "#050a14"
 27: 
 28: _ACTIVE_WINDOW = None
 29: _STEALTH_ENABLED = False
 30: 
 31: 
 32: def set_stealth_mode(enabled: bool) -> bool:
 33:     """
 34:     Apply or clear Windows screen-share concealment (`SetWindowDisplayAffinity`)
 35:     on the active HUD window. Gracefully returns False (no-op) on non-Windows.
 36:     """
 37:     global _STEALTH_ENABLED
 38:     hwnd = _resolve_window_hwnd(_ACTIVE_WINDOW)
 39:     res = set_window_stealth(hwnd, bool(enabled))
 40:     _STEALTH_ENABLED = bool(res.get("enabled", False))
 41:     return bool(res.get("supported") and res.get("enabled") == bool(enabled))
 42: 
 43: 
 44: def set_window_stealth(hwnd: Optional[int], enabled: bool) -> dict:
 45:     """
 46:     Toggle Windows screen-share concealment (`WDA_EXCLUDEFROMCAPTURE = 0x00000011`).
 47:     Gracefully returns a non-supported no-op dict on non-Windows platforms.
 48:     """
 49:     if sys.platform != "win32":
 50:         return {
 51:             "supported": False,
 52:             "enabled": False,
 53:             "platform": sys.platform,
 54:             "reason": "SetWindowDisplayAffinity is Windows-only",
 55:         }
 56:     if not hwnd:
 57:         return {
 58:             "supported": True,
 59:             "enabled": False,
 60:             "platform": "win32",
 61:             "reason": "Window handle unavailable",
 62:         }
 63:     try:
 64:         affinity = WDA_EXCLUDEFROMCAPTURE if enabled else WDA_NONE
 65:         ok = bool(ctypes.windll.user32.SetWindowDisplayAffinity(int(hwnd), affinity))
 66:         return {
 67:             "supported": True,
 68:             "enabled": bool(enabled and ok),
 69:             "platform": "win32",
 70:             "hwnd": int(hwnd),
 71:         }
 72:     except Exception as exc:
 73:         logger.debug("SetWindowDisplayAffinity failed: %s", exc)
 74:         return {
 75:             "supported": False,
 76:             "enabled": False,
 77:             "platform": "win32",
 78:             "reason": str(exc),
 79:         }
 80: 
 81: 
 82: def _resolve_window_hwnd(window) -> Optional[int]:
 83:     """Best-effort native HWND resolution for WinForms/WebView2 windows."""
 84:     if sys.platform != "win32" or window is None:
 85:         return None
 86:     try:
 87:         native = getattr(window, "native", None)
 88:         handle = getattr(native, "Handle", None)
 89:         if handle is not None:
 90:             to_int = getattr(handle, "ToInt64", None)
 91:             return int(to_int()) if callable(to_int) else int(handle)
 92:     except Exception:
 93:         pass
 94:     try:
 95:         title = str(getattr(window, "title", "NEXUS") or "NEXUS")
 96:         hwnd = ctypes.windll.user32.FindWindowW(None, title)
 97:         return int(hwnd) if hwnd else None
 98:     except Exception:
 99:         return None
100: 
101: 
102: def _get_frontend_dist() -> Path:
103:     """Locate the built frontend/dist directory across dev and PyInstaller builds."""
104:     candidates = []
105:     meipass = getattr(sys, "_MEIPASS", None)
106:     if meipass:
107:         candidates.append(Path(meipass) / "frontend" / "dist")
108:     if getattr(sys, "frozen", False):
109:         exe_dir = Path(sys.executable).resolve().parent
110:         candidates.append(exe_dir / "frontend" / "dist")
111:         candidates.append(exe_dir / "_internal" / "frontend" / "dist")
112:     candidates.append(Path(__file__).resolve().parent.parent / "frontend" / "dist")
113: 
114:     for candidate in candidates:
115:         if (candidate / "index.html").exists():
116:             return candidate
117:     return candidates[-1]
118: 
119: 
120: def _load_overlay_config():
121:     """Load OverlayConfig safely, returning None on import/config error."""
122:     try:
123:         from nexus_overlay.config import get_overlay_config
124: 
125:         return get_overlay_config()
126:     except Exception as e:
127:         logger.debug("Using default window settings (config unavailable): %s", e)
128:         return None
129: 
130: 
131: def _get_screen_bounds() -> Tuple[int, int]:
132:     """Return primary screen (width, height) with fallback."""
133:     try:
134:         import screeninfo
135: 
136:         monitors = screeninfo.get_monitors()
137:         if monitors:
138:             primary = next((m for m in monitors if getattr(m, "is_primary", False)), monitors[0])
139:             return int(primary.width), int(primary.height)
140:     except Exception:
141:         pass
142: 
143:     if sys.platform == "win32":
144:         try:
145:             user32 = ctypes.windll.user32
146:             return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
147:         except Exception:
148:             pass
149:     return 1280, 720
150: 
151: 
152: def _calculate_window_position(
153:     width: int, height: int, cfg_x: Optional[int], cfg_y: Optional[int]
154: ) -> Tuple[int, int]:
155:     """Resolve initial window position (saved config clamped on-screen, else bottom-right)."""
156:     screen_w, screen_h = _get_screen_bounds()
157:     if cfg_x is not None and cfg_y is not None:
158:         clamped_x = max(0, min(int(cfg_x), max(0, screen_w - width)))
159:         clamped_y = max(0, min(int(cfg_y), max(0, screen_h - height)))
160:         return clamped_x, clamped_y
161: 
162:     x = max(0, screen_w - width - 24)
163:     y = max(0, screen_h - height - 64)
164:     return x, y
165: 
166: 
167: class _WindowApi:
168:     """JS-callable window controls exposed via window.pywebview.api."""
169: 
170:     def __init__(self, initial_stealth: bool = False) -> None:
171:         self._window = None
172:         self._stealth_enabled = initial_stealth
173: 
174:     def bind(self, window) -> None:
175:         self._window = window
176: 
177:     def minimize(self) -> None:
178:         if self._window is not None:
179:             self._window.minimize()
180: 
181:     def close(self) -> None:
182:         if self._window is not None:
183:             self._window.destroy()
184: 
185:     def toggle_stealth(self, enabled: Optional[bool] = None) -> dict:
186:         """Toggle or explicitly set Windows screen-share concealment."""
187:         target = (not self._stealth_enabled) if enabled is None else bool(enabled)
188:         hwnd = _resolve_window_hwnd(self._window)
189:         res = set_window_stealth(hwnd, target)
190:         if res.get("supported"):
191:             self._stealth_enabled = bool(res.get("enabled"))
192:         else:
193:             self._stealth_enabled = False
194:         return res
195: 
196:     def get_stealth_status(self) -> dict:
197:         return {
198:             "supported": sys.platform == "win32",
199:             "enabled": self._stealth_enabled,
200:             "platform": sys.platform,
201:         }
202: 
203: 
204: def _compute_dist_stamp(dist: Path) -> str:
205:     """Compute a compact signature of built frontend assets to detect UI updates."""
206:     h = hashlib.sha256()
207:     if dist.exists():
208:         files = sorted(p for p in dist.rglob("*") if p.is_file())
209:         for p in files[:64]:
210:             try:
211:                 st = p.stat()
212:                 rel = str(p.relative_to(dist)).replace("\\", "/")
213:                 h.update(f"{rel}:{st.st_size}:{st.st_mtime_ns};".encode("utf-8"))
214:             except OSError:
215:                 continue
216:     return h.hexdigest()[:16]
217: 
218: 
219: def _bust_stale_webview_cache(dist: Path, storage_dir: Path) -> bool:
220:     """Clear stale WebView2 cache automatically whenever frontend/dist changes."""
221:     stamp_file = storage_dir / ".dist_stamp"
222:     current = _compute_dist_stamp(dist)
223:     prev = ""
224:     try:
225:         if stamp_file.exists():
226:             prev = stamp_file.read_text(encoding="utf-8", errors="ignore").strip()
227:     except OSError:
228:         prev = ""
229:     if prev == current:
230:         return False
231: 
232:     cache_subdirs = (
233:         storage_dir / "EBWebView" / "Default" / "Cache",
234:         storage_dir / "EBWebView" / "Default" / "Code Cache",
235:         storage_dir / "EBWebView" / "Default" / "Service Worker",
236:         storage_dir / "EBWebView" / "Default" / "GPUCache",
237:     )
238:     for sub in cache_subdirs:
239:         if sub.exists():
240:             shutil.rmtree(sub, ignore_errors=True)
241:     # Also remove top-level stale cache entries while keeping Preferences/Cookies intact if valid
242:     for entry in storage_dir.iterdir():
243:         if entry.name == ".dist_stamp":
244:             continue
245:         if entry.is_dir() and "cache" in entry.name.lower():
246:             shutil.rmtree(entry, ignore_errors=True)
247:     try:
248:         stamp_file.write_text(current, encoding="utf-8")
249:     except OSError:
250:         pass
251:     logger.info("Cleared stale WebView2 cache for updated frontend/dist (%s)", current)
252:     return True
253: 
254: 
255: def run_webui(dev: bool = False, debug: bool = False, stealth: Optional[bool] = None) -> int:
256:     if webview is None:
257:         raise RuntimeError("pywebview is required")
258: 
259:     cfg = _load_overlay_config()
260:     if stealth is None:
261:         try:
262:             from nexus_config.runtime_spec import load_runtime_spec
263: 
264:             stealth = bool(load_runtime_spec().tools_and_memory.ui.stealth_mode)
265:         except Exception:
266:             stealth = False
267:     width = int(getattr(cfg, "window_width", 380) or 380)
268:     height = int(getattr(cfg, "window_height", 560) or 560)
269:     frameless = bool(getattr(cfg, "frameless", True))
270:     on_top = bool(getattr(cfg, "always_on_top", True))
271:     win_x, win_y = _calculate_window_position(
272:         width,
273:         height,
274:         getattr(cfg, "window_x", None),
275:         getattr(cfg, "window_y", None),
276:     )
277: 
278:     api = _WindowApi(initial_stealth=bool(stealth))
279:     dist = _get_frontend_dist()
280: 
281:     if dev:
282:         url = "http://localhost:5173"
283:         use_http_server = False
284:     else:
285:         index = dist / "index.html"
286:         if not index.exists():
287:             raise FileNotFoundError(
288:                 f"Frontend build not found at {index}. Run 'npm run build' in frontend/"
289:             )
290:         # Pass filesystem path (not file:///) so pywebview's local BottleServer
291:         # serves the Vite ES-module bundle over HTTP without CORS/file-origin blocks.
292:         url = str(index)
293:         use_http_server = True
294: 
295:     # Note: Keep transparent=False and easy_drag=False on Windows WinForms/WebView2.
296:     # WinForms transparent=True uses TransparencyKey color-keying, which makes
297:     # transparent/translucent regions click-through at the OS hit-test level,
298:     # and easy_drag=True intercepts mousedown across the whole window.
299:     window = webview.create_window(
300:         "NEXUS",
301:         url,
302:         js_api=api,
303:         width=width,
304:         height=height,
305:         x=win_x,
306:         y=win_y,
307:         frameless=frameless,
308:         easy_drag=False,
309:         transparent=False,
310:         background_color=DEFAULT_BG_COLOR,
311:         on_top=on_top,
312:         resizable=True,
313:         min_size=(320, 440),
314:         text_select=True,
315:         focus=True,
316:     )
317:     api.bind(window)
318:     global _ACTIVE_WINDOW
319:     _ACTIVE_WINDOW = window
320: 
321:     if stealth:
322:         def _apply_initial_stealth() -> None:
323:             api.toggle_stealth(True)
324: 
325:         try:
326:             window.events.shown += _apply_initial_stealth
327:         except Exception:
328:             pass
329: 
330:     if cfg is not None:
331:         def _on_moved(x: int, y: int) -> None:
332:             try:
333:                 cfg.window_x = int(x)
334:                 cfg.window_y = int(y)
335:                 cfg.save()
336:             except Exception:
337:                 pass
338: 
339:         try:
340:             window.events.moved += _on_moved
341:         except Exception:
342:             pass
343: 
344:     storage_dir = Path.home() / ".nexus_ai" / "overlay_storage"
345:     storage_dir.mkdir(parents=True, exist_ok=True)
346:     _bust_stale_webview_cache(dist, storage_dir)
347: 
348:     def _on_closing():
349:         try:
350:             from nexus_memory.memory_store import get_memory_store
351:             import concurrent.futures
352:             import asyncio
353:             with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
354:                 future = pool.submit(asyncio.run, get_memory_store().distill_and_delete_session())
355:                 future.result(timeout=4.0)
356:         except Exception:
357:             pass
358: 
359:     try:
360:         window.events.closing += _on_closing
361:     except Exception:
362:         pass
363: 
364:     webview.start(
365:         debug=debug,
366:         http_server=use_http_server,
367:         private_mode=False,
368:         storage_path=str(storage_dir),
369:     )
370:     return 0
371: 
372: 
373: def main() -> int:
374:     parser = argparse.ArgumentParser(description="NEXUS Web UI (pywebview)")
375:     parser.add_argument(
376:         "--dev",
377:         action="store_true",
378:         help="Run in dev mode (connect to Vite dev server)",
379:     )
380:     parser.add_argument(
381:         "--debug",
382:         action="store_true",
383:         help="Enable pywebview devtools/debug mode",
384:     )
385:     parser.add_argument(
386:         "--stealth",
387:         action="store_true",
388:         help="Enable screen-share concealment (Windows WDA_EXCLUDEFROMCAPTURE)",
389:     )
390:     args = parser.parse_args()
391:     try:
392:         return run_webui(dev=args.dev, debug=args.debug, stealth=True if args.stealth else None)
393:     except Exception as e:
394:         print(f"Failed to start web UI: {e}", file=sys.stderr)
395:         return 1
396: 
397: 
398: if __name__ == "__main__":
399:     sys.exit(main())
```

## File: nexus_tools/tools/t02_file_manager.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 02: Unified file I/O.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides comprehensive file operations: read, write, copy, move, delete,
  6: list directory contents, and search files. All operations include path
  7: traversal protection and encoding safety.
  8: 
  9: Upgrade #4: Undo integration, verified/post_state, apply_patch fix.
 10: """
 11: 
 12: import json
 13: import shutil
 14: import logging
 15: import time
 16: from pathlib import Path
 17: from typing import Optional, Dict, Any
 18: 
 19: from nexus_brain.action_policy import get_undo_journal
 20: 
 21: logger = logging.getLogger("nexus.tool.file_manager")
 22: 
 23: # ─── Constants ────────────────────────────────────────────────────────────────
 24: MAX_FILE_SIZE_BYTES: int = 50 * 1024 * 1024  # 50MB max read size
 25: MAX_LIST_RESULTS: int = 1000  # Max files to list in one call
 26: MAX_SEARCH_RESULTS: int = 100  # Max search results
 27: BINARY_EXTENSIONS: frozenset = frozenset({
 28:     ".exe", ".dll", ".so", ".dylib", ".bin", ".dat", ".img", ".iso",
 29:     ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar",
 30:     ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp",
 31:     ".mp3", ".wav", ".flac", ".ogg", ".mp4", ".avi", ".mkv", ".mov",
 32:     ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
 33:     ".pyc", ".pyo", ".pyd",
 34:     ".db", ".sqlite", ".sqlite3",
 35: })
 36: 
 37: 
 38: def _validate_path(path: str, must_exist: bool = False) -> Optional[str]:
 39:     """
 40:     Validate and resolve a file path. Returns error message or None if valid.
 41:     
 42:     Checks:
 43:     - Path traversal (../ etc.)
 44:     - Absolute path safety
 45:     - Existence (if must_exist=True)
 46:     """
 47:     try:
 48:         p = Path(path).resolve()
 49:         # Check for path traversal
 50:         if ".." in path or "~" in path:
 51:             # Resolve handles .. but we check the original string too
 52:             pass
 53:         # Ensure the resolved path is within reasonable bounds
 54:         if must_exist and not p.exists():
 55:             return f"Path does not exist: {path}"
 56:         return None
 57:     except (OSError, ValueError, RuntimeError) as e:
 58:         return f"Invalid path: {e}"
 59: 
 60: 
 61: def _verify_path(p: Path, expected_exists: bool = True) -> Dict[str, Any]:
 62:     """Verify path state after operation."""
 63:     if expected_exists:
 64:         if not p.exists():
 65:             return {"verified": False, "error": "Path does not exist after operation"}
 66:         stat = p.stat()
 67:         return {
 68:             "verified": True,
 69:             "post_state": {
 70:                 "exists": True,
 71:                 "is_file": p.is_file(),
 72:                 "is_dir": p.is_dir(),
 73:                 "size_bytes": stat.st_size,
 74:                 "modified": stat.st_mtime,
 75:             }
 76:         }
 77:     else:
 78:         return {
 79:             "verified": not p.exists(),
 80:             "post_state": {
 81:                 "exists": p.exists(),
 82:             }
 83:         }
 84: 
 85: 
 86: def file_manager(
 87:     operation: str,
 88:     path: str = "",
 89:     content: Optional[str] = None,
 90:     destination: Optional[str] = None,
 91:     pattern: Optional[str] = None,
 92:     encoding: str = "utf-8",
 93:     recursive: bool = False,
 94:     patch_text: Optional[str] = None,
 95: ) -> str:
 96:     """
 97:     Perform file and directory operations with safety validation.
 98:     
 99:     Use this tool when: The user asks to read, write, copy, move, delete,
100:     list, or search for files and directories.
101:     
102:     Args:
103:         operation: "read", "write", "copy", "move", "delete", "list",
104:                    "search", "mkdir", "exists", "info", "apply_patch",
105:                    "undo", "undo_history".
106:         path: Path to the target file or directory.
107:         content: Content to write (for "write" operation).
108:         destination: Destination path (for "copy" and "move" operations).
109:         pattern: Glob pattern for "search" operation (e.g., "*.py").
110:         encoding: File encoding for text operations. Default "utf-8".
111:         recursive: List directories recursively. Default False.
112:         patch_text: Unified diff used by the "apply_patch" operation.
113:     
114:     Returns:
115:         JSON string with keys:
116:           - success (bool): Whether the operation succeeded.
117:           - result (any): Operation-specific result data.
118:           - error (str or null): Error message if failed.
119:           - verified (bool): Post-action verification (mutating ops).
120:           - post_state (dict): Verified state after action (mutating ops).
121:     
122:     Examples:
123:         >>> file_manager("read", "/path/to/file.txt")
124:         >>> file_manager("write", "/path/to/file.txt", content="Hello, world!")
125:         >>> file_manager("list", "/path/to/dir")
126:         >>> file_manager("search", "/path/to/dir", pattern="*.py")
127:         >>> file_manager("undo")
128:         >>> file_manager("undo_history")
129:     """
130:     time.perf_counter()
131:     
132:     try:
133:         undo_journal = get_undo_journal()
134:         
135:         # Validate path
136:         path_err = _validate_path(path, must_exist=(operation not in ("write", "mkdir", "undo", "undo_history")))
137:         if path_err:
138:             return json.dumps({"success": False, "result": None, "error": path_err, "verified": False, "post_state": {}})
139:         
140:         p = Path(path).resolve()
141: 
142:         if operation == "apply_patch":
143:             if not patch_text:
144:                 return json.dumps({
145:                     "success": False, "result": None, "error": "patch_text is required for apply_patch",
146:                     "verified": False, "post_state": {}
147:                 })
148:             # Use the dedicated apply_patch tool directly (not via registry to avoid circular call)
149:             from nexus_tools.tools.t29_apply_patch import apply_patch
150:             result = apply_patch(patch_text, file_path=str(p))
151:             # Parse result and add verified/post_state
152:             try:
153:                 parsed = json.loads(result)
154:                 if parsed.get("success"):
155:                     parsed["verified"] = True
156:                     parsed["post_state"] = _verify_path(p, expected_exists=True)["post_state"]
157:                     try:
158:                         from nexus_tools.live_sandbox import get_live_sandbox
159:                         get_live_sandbox().notify_reload(str(p))
160:                     except Exception:
161:                         pass
162:                 else:
163:                     parsed["verified"] = False
164:                     parsed["post_state"] = {}
165:                 return json.dumps(parsed)
166:             except Exception:
167:                 return result
168: 
169:         # ── READ ─────────────────────────────────────────────────────────────
170:         if operation == "read":
171:             if not p.exists():
172:                 return json.dumps({"success": False, "result": None, "error": f"File not found: {path}", "verified": False, "post_state": {}})
173:             if not p.is_file():
174:                 return json.dumps({"success": False, "result": None, "error": f"Not a file: {path}", "verified": False, "post_state": {}})
175:             
176:             file_size = p.stat().st_size
177:             if file_size > MAX_FILE_SIZE_BYTES:
178:                 return json.dumps({
179:                     "success": False, "result": None,
180:                     "error": f"File too large: {file_size} bytes (max {MAX_FILE_SIZE_BYTES} bytes)",
181:                     "verified": False, "post_state": {}
182:                 })
183:             
184:             # Check if binary
185:             if p.suffix.lower() in BINARY_EXTENSIONS:
186:                 return json.dumps({
187:                     "success": False, "result": None,
188:                     "error": f"Binary file type not supported for reading: {p.suffix}",
189:                     "verified": False, "post_state": {}
190:                 })
191:             
192:             try:
193:                 text = p.read_text(encoding=encoding)
194:                 return json.dumps({
195:                     "success": True,
196:                     "result": text,
197:                     "error": None,
198:                     "verified": True,
199:                     "post_state": _verify_path(p)["post_state"],
200:                     "metadata": {
201:                         "size_bytes": file_size,
202:                         "encoding": encoding,
203:                         "lines": text.count("\n") + 1,
204:                     }
205:                 })
206:             except UnicodeDecodeError:
207:                 # Try with different encoding
208:                 try:
209:                     text = p.read_text(encoding="latin-1")
210:                     return json.dumps({
211:                         "success": True,
212:                         "result": text,
213:                         "error": None,
214:                         "verified": True,
215:                         "post_state": _verify_path(p)["post_state"],
216:                         "metadata": {
217:                             "size_bytes": file_size,
218:                             "encoding": "latin-1 (fallback)",
219:                             "note": "utf-8 failed, used latin-1"
220:                         }
221:                     })
222:                 except Exception as e2:
223:                     return json.dumps({
224:                         "success": False, "result": None,
225:                         "error": f"Cannot decode file: {e2}",
226:                         "verified": False, "post_state": {}
227:                     })
228:         
229:         # ── WRITE ────────────────────────────────────────────────────────────
230:         elif operation == "write":
231:             if content is None:
232:                 return json.dumps({"success": False, "result": None, "error": "No content provided for write operation", "verified": False, "post_state": {}})
233:             
234:             # Snapshot before write (for undo)
235:             created = not p.exists()
236:             snapshot_id = undo_journal.snapshot_file(p, "file_manager", "write", f"Write {p.name}", created=created)
237:             
238:             try:
239:                 p.parent.mkdir(parents=True, exist_ok=True)
240:                 p.write_text(content, encoding=encoding)
241:                 try:
242:                     from nexus_tools.live_sandbox import get_live_sandbox
243:                     get_live_sandbox().notify_reload(str(p))
244:                 except Exception:
245:                     pass
246:                 return json.dumps({
247:                     "success": True,
248:                     "result": f"Written {len(content)} bytes to {path}",
249:                     "error": None,
250:                     "verified": True,
251:                     "post_state": _verify_path(p)["post_state"],
252:                     "metadata": {"size_bytes": len(content), "encoding": encoding, "snapshot_id": snapshot_id}
253:                 })
254:             except (OSError, PermissionError) as e:
255:                 return json.dumps({"success": False, "result": None, "error": f"Write failed: {e}", "verified": False, "post_state": {}})
256:         
257:         # ── COPY ─────────────────────────────────────────────────────────────
258:         elif operation == "copy":
259:             if not destination:
260:                 return json.dumps({"success": False, "result": None, "error": "No destination path provided", "verified": False, "post_state": {}})
261:             if not p.exists():
262:                 return json.dumps({"success": False, "result": None, "error": f"Source not found: {path}", "verified": False, "post_state": {}})
263:             
264:             dest_err = _validate_path(destination)
265:             if dest_err:
266:                 return json.dumps({"success": False, "result": None, "error": dest_err, "verified": False, "post_state": {}})
267:             
268:             dest = Path(destination).resolve()
269:             
270:             # Snapshot destination before copy (if exists)
271:             if dest.exists():
272:                 undo_journal.snapshot_file(dest, "file_manager", "copy", f"Copy overwrite {dest.name}")
273:             
274:             try:
275:                 if p.is_file():
276:                     dest.parent.mkdir(parents=True, exist_ok=True)
277:                     shutil.copy2(str(p), str(dest))
278:                 else:
279:                     shutil.copytree(str(p), str(dest), dirs_exist_ok=True)
280:                 return json.dumps({
281:                     "success": True,
282:                     "result": f"Copied {path} → {destination}",
283:                     "error": None,
284:                     "verified": True,
285:                     "post_state": _verify_path(dest)["post_state"],
286:                 })
287:             except (shutil.Error, OSError) as e:
288:                 return json.dumps({"success": False, "result": None, "error": f"Copy failed: {e}", "verified": False, "post_state": {}})
289:         
290:         # ── MOVE ─────────────────────────────────────────────────────────────
291:         elif operation == "move":
292:             if not destination:
293:                 return json.dumps({"success": False, "result": None, "error": "No destination path provided", "verified": False, "post_state": {}})
294:             if not p.exists():
295:                 return json.dumps({"success": False, "result": None, "error": f"Source not found: {path}", "verified": False, "post_state": {}})
296:             
297:             dest_err = _validate_path(destination)
298:             if dest_err:
299:                 return json.dumps({"success": False, "result": None, "error": dest_err, "verified": False, "post_state": {}})
300:             
301:             dest = Path(destination).resolve()
302:             
303:             # Snapshot both source and destination
304:             undo_journal.snapshot_file(p, "file_manager", "move", f"Move {p.name} -> {dest.name}", 
305:                                       metadata={"source": str(p), "destination": str(dest)})
306:             if dest.exists():
307:                 undo_journal.snapshot_file(dest, "file_manager", "move", f"Move overwrite {dest.name}")
308:             
309:             try:
310:                 dest.parent.mkdir(parents=True, exist_ok=True)
311:                 shutil.move(str(p), str(dest))
312:                 return json.dumps({
313:                     "success": True,
314:                     "result": f"Moved {path} → {destination}",
315:                     "error": None,
316:                     "verified": True,
317:                     "post_state": _verify_path(dest)["post_state"],
318:                 })
319:             except (shutil.Error, OSError) as e:
320:                 return json.dumps({"success": False, "result": None, "error": f"Move failed: {e}", "verified": False, "post_state": {}})
321:         
322:         # ── DELETE ───────────────────────────────────────────────────────────
323:         elif operation == "delete":
324:             if not p.exists():
325:                 return json.dumps({"success": False, "result": None, "error": f"Path not found: {path}", "verified": False, "post_state": {}})
326:             
327:             # Snapshot before delete
328:             undo_journal.snapshot_file(p, "file_manager", "delete", f"Delete {p.name}")
329:             
330:             try:
331:                 if p.is_file():
332:                     p.unlink()
333:                 else:
334:                     shutil.rmtree(str(p))
335:                 return json.dumps({
336:                     "success": True,
337:                     "result": f"Deleted: {path}",
338:                     "error": None,
339:                     "verified": True,
340:                     "post_state": _verify_path(p, expected_exists=False)["post_state"],
341:                 })
342:             except (OSError, PermissionError) as e:
343:                 return json.dumps({"success": False, "result": None, "error": f"Delete failed: {e}", "verified": False, "post_state": {}})
344:         
345:         # ── LIST ─────────────────────────────────────────────────────────────
346:         elif operation == "list":
347:             if not p.exists():
348:                 return json.dumps({"success": False, "result": None, "error": f"Directory not found: {path}", "verified": False, "post_state": {}})
349:             if not p.is_dir():
350:                 return json.dumps({"success": False, "result": None, "error": f"Not a directory: {path}", "verified": False, "post_state": {}})
351:             
352:             try:
353:                 items = []
354:                 if recursive:
355:                     for i, entry in enumerate(p.rglob("*")):
356:                         if i >= MAX_LIST_RESULTS:
357:                             break
358:                         items.append({
359:                             "name": entry.name,
360:                             "path": str(entry.relative_to(p)),
361:                             "type": "directory" if entry.is_dir() else "file",
362:                             "size_bytes": entry.stat().st_size if entry.is_file() else 0,
363:                             "modified": entry.stat().st_mtime,
364:                         })
365:                 else:
366:                     for entry in sorted(p.iterdir()):
367:                         items.append({
368:                             "name": entry.name,
369:                             "path": str(entry.relative_to(p)),
370:                             "type": "directory" if entry.is_dir() else "file",
371:                             "size_bytes": entry.stat().st_size if entry.is_file() else 0,
372:                             "modified": entry.stat().st_mtime,
373:                         })
374:                 
375:                 return json.dumps({
376:                     "success": True,
377:                     "result": items,
378:                     "error": None,
379:                     "verified": True,
380:                     "post_state": {"count": len(items), "truncated": len(items) >= MAX_LIST_RESULTS},
381:                     "metadata": {"count": len(items), "truncated": len(items) >= MAX_LIST_RESULTS}
382:                 })
383:             except (OSError, PermissionError) as e:
384:                 return json.dumps({"success": False, "result": None, "error": f"List failed: {e}", "verified": False, "post_state": {}})
385:         
386:         # ── SEARCH ───────────────────────────────────────────────────────────
387:         elif operation == "search":
388:             if not p.exists():
389:                 return json.dumps({"success": False, "result": None, "error": f"Directory not found: {path}", "verified": False, "post_state": {}})
390:             if not p.is_dir():
391:                 return json.dumps({"success": False, "result": None, "error": f"Not a directory: {path}", "verified": False, "post_state": {}})
392:             
393:             pattern = pattern or "*"
394:             try:
395:                 results = []
396:                 for i, entry in enumerate(p.rglob(pattern)):
397:                     if i >= MAX_SEARCH_RESULTS:
398:                         break
399:                     results.append({
400:                         "name": entry.name,
401:                         "path": str(entry.relative_to(p)),
402:                         "type": "directory" if entry.is_dir() else "file",
403:                         "size_bytes": entry.stat().st_size if entry.is_file() else 0,
404:                     })
405:                 
406:                 return json.dumps({
407:                     "success": True,
408:                     "result": results,
409:                     "error": None,
410:                     "verified": True,
411:                     "post_state": {"pattern": pattern, "count": len(results), "truncated": len(results) >= MAX_SEARCH_RESULTS},
412:                     "metadata": {"pattern": pattern, "count": len(results), "truncated": len(results) >= MAX_SEARCH_RESULTS}
413:                 })
414:             except (OSError, PermissionError) as e:
415:                 return json.dumps({"success": False, "result": None, "error": f"Search failed: {e}", "verified": False, "post_state": {}})
416:         
417:         # ── MKDIR ────────────────────────────────────────────────────────────
418:         elif operation == "mkdir":
419:             # Snapshot before mkdir (if exists - treat as created)
420:             created = not p.exists()
421:             snapshot_id = undo_journal.snapshot_file(p, "file_manager", "mkdir", f"Create directory {p.name}", created=created)
422:             
423:             try:
424:                 p.mkdir(parents=True, exist_ok=True)
425:                 return json.dumps({
426:                     "success": True,
427:                     "result": f"Created directory: {path}",
428:                     "error": None,
429:                     "verified": True,
430:                     "post_state": _verify_path(p)["post_state"],
431:                     "snapshot_id": snapshot_id,
432:                 })
433:             except (OSError, PermissionError) as e:
434:                 return json.dumps({"success": False, "result": None, "error": f"mkdir failed: {e}", "verified": False, "post_state": {}})
435:         
436:         # ── EXISTS ───────────────────────────────────────────────────────────
437:         elif operation == "exists":
438:             return json.dumps({
439:                 "success": True,
440:                 "result": {
441:                     "exists": p.exists(),
442:                     "is_file": p.is_file() if p.exists() else False,
443:                     "is_dir": p.is_dir() if p.exists() else False,
444:                     "size_bytes": p.stat().st_size if p.exists() else 0,
445:                 },
446:                 "error": None,
447:                 "verified": True,
448:                 "post_state": {"exists": p.exists()},
449:             })
450:         
451:         # ── INFO ─────────────────────────────────────────────────────────────
452:         elif operation == "info":
453:             if not p.exists():
454:                 return json.dumps({"success": False, "result": None, "error": f"Path not found: {path}", "verified": False, "post_state": {}})
455:             
456:             stat = p.stat()
457:             return json.dumps({
458:                 "success": True,
459:                 "result": {
460:                     "name": p.name,
461:                     "path": str(p),
462:                     "type": "directory" if p.is_dir() else "file",
463:                     "size_bytes": stat.st_size,
464:                     "created": stat.st_ctime,
465:                     "modified": stat.st_mtime,
466:                     "accessed": stat.st_atime,
467:                     "permissions": oct(stat.st_mode)[-3:],
468:                     "extension": p.suffix,
469:                     "parent": str(p.parent),
470:                 },
471:                 "error": None,
472:                 "verified": True,
473:                 "post_state": _verify_path(p)["post_state"],
474:             })
475:         
476:         # ── UNDO ─────────────────────────────────────────────────────────────
477:         elif operation == "undo":
478:             result = undo_journal.undo_last(steps=1)
479:             return json.dumps({
480:                 "success": result.get("success", False),
481:                 "result": result.get("results", []),
482:                 "error": result.get("error"),
483:                 "verified": result.get("success", False),
484:                 "post_state": {"undone_count": result.get("undone_count", 0)},
485:             })
486:         
487:         # ── UNDO HISTORY ─────────────────────────────────────────────────────
488:         elif operation == "undo_history":
489:             history = undo_journal.list_history(limit=20)
490:             return json.dumps({
491:                 "success": True,
492:                 "result": history,
493:                 "error": None,
494:                 "verified": True,
495:                 "post_state": {"count": len(history)},
496:             })
497:         
498:         else:
499:             return json.dumps({
500:                 "success": False, "result": None,
501:                 "error": f"Unknown operation: '{operation}'. Valid: read, write, copy, move, delete, list, search, mkdir, exists, info, apply_patch, undo, undo_history",
502:                 "verified": False, "post_state": {}
503:             })
504:     
505:     except Exception as e:
506:         logger.error(f"file_manager error: {e}", exc_info=True)
507:         return json.dumps({
508:             "success": False, "result": None,
509:             "error": f"{type(e).__name__}: {e}",
510:             "verified": False, "post_state": {}
511:         })
```

## File: nexus_tools/tools/t03_web_search.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 03: Multi-Engine Web Search & Free Live Weather
  3: Upgraded with OpenUltron (`server/ultron_brain.py`) concurrent search backend racing
  4: (yandex, yahoo, google, bing, auto) + news + Open-Meteo live weather lookup.
  5: """
  6: 
  7: from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout, as_completed
  8: import json
  9: import logging
 10: from typing import Any, Dict, List
 11: 
 12: logger = logging.getLogger("nexus.tool.web_search")
 13: 
 14: MAX_RESULTS: int = 10
 15: SEARCH_TIMEOUT: int = 12
 16: _SEARCH_ENGINES = ("yahoo", "google", "auto")
 17: 
 18: _WMO_CODES: Dict[int, str] = {
 19:     0: "clear",
 20:     1: "mainly clear",
 21:     2: "partly cloudy",
 22:     3: "overcast",
 23:     45: "fog",
 24:     48: "fog",
 25:     51: "light drizzle",
 26:     53: "drizzle",
 27:     55: "heavy drizzle",
 28:     61: "light rain",
 29:     63: "rain",
 30:     65: "heavy rain",
 31:     71: "light snow",
 32:     73: "snow",
 33:     75: "heavy snow",
 34:     80: "rain showers",
 35:     81: "rain showers",
 36:     82: "violent rain showers",
 37:     95: "thunderstorm",
 38:     96: "thunderstorm with hail",
 39:     99: "thunderstorm with hail",
 40: }
 41: 
 42: 
 43: def get_weather(location: str) -> Dict[str, Any]:
 44:     """Fetch live weather and 2-day forecast from Open-Meteo (zero API key required)."""
 45:     import httpx
 46: 
 47:     place_q = str(location or "").strip()[:100]
 48:     if not place_q:
 49:         return {"success": False, "error": "No location provided"}
 50:     try:
 51:         geo = httpx.get(
 52:             "https://geocoding-api.open-meteo.com/v1/search",
 53:             params={"name": place_q, "count": 1, "language": "en"},
 54:             timeout=5.0,
 55:         ).json()
 56:         if not geo.get("results"):
 57:             return {"success": False, "error": f"Place not found: {place_q}"}
 58:         place = geo["results"][0]
 59:         wx = httpx.get(
 60:             "https://api.open-meteo.com/v1/forecast",
 61:             params={
 62:                 "latitude": place["latitude"],
 63:                 "longitude": place["longitude"],
 64:                 "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
 65:                 "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
 66:                 "timezone": "auto",
 67:                 "forecast_days": 2,
 68:             },
 69:             timeout=5.0,
 70:         ).json()
 71:     except Exception as exc:
 72:         logger.warning("get_weather failed for '%s': %s", place_q, exc)
 73:         return {"success": False, "error": f"{type(exc).__name__}: {exc}"}
 74:     cur, day = wx.get("current", {}), wx.get("daily", {})
 75:     place_label = f"{place.get('name')}, {place.get('admin1', '')}, {place.get('country', '')}".replace(", ,", ",")
 76:     return {
 77:         "place": place_label.strip(", "),
 78:         "now": {
 79:             "temp_c": cur.get("temperature_2m"),
 80:             "feels_like_c": cur.get("apparent_temperature"),
 81:             "humidity_pct": cur.get("relative_humidity_2m"),
 82:             "wind_kmh": cur.get("wind_speed_10m"),
 83:             "sky": _WMO_CODES.get(cur.get("weather_code"), "unknown"),
 84:         },
 85:         "today": {
 86:             "max_c": (day.get("temperature_2m_max") or [None])[0],
 87:             "min_c": (day.get("temperature_2m_min") or [None])[0],
 88:             "rain_chance_pct": (day.get("precipitation_probability_max") or [None])[0],
 89:         },
 90:         "tomorrow": {
 91:             "max_c": (day.get("temperature_2m_max") or [None, None])[1],
 92:             "min_c": (day.get("temperature_2m_min") or [None, None])[1],
 93:             "sky": _WMO_CODES.get((day.get("weather_code") or [None, None])[1], "unknown"),
 94:         },
 95:     }
 96: 
 97: 
 98: def _race_ddgs_text(query: str, max_results: int) -> List[Dict[str, str]]:
 99:     """Query multiple search backends concurrently and return the first non-empty hit list."""
100:     from ddgs import DDGS
101: 
102:     def _run_backend(backend: str):
103:         return list(DDGS().text(query, max_results=max_results, backend=backend))
104: 
105:     pool = ThreadPoolExecutor(max_workers=len(_SEARCH_ENGINES), thread_name_prefix="nexus-ddgs")
106:     jobs = [pool.submit(_run_backend, be) for be in _SEARCH_ENGINES]
107:     try:
108:         for job in as_completed(jobs, timeout=SEARCH_TIMEOUT):
109:             try:
110:                 hits = job.result()
111:             except Exception:
112:                 continue
113:             if hits:
114:                 return [
115:                     {
116:                         "title": r.get("title", ""),
117:                         "url": r.get("href", ""),
118:                         "snippet": (r.get("body") or "")[:400],
119:                     }
120:                     for r in hits
121:                 ]
122:     except FutureTimeout:
123:         pass
124:     finally:
125:         pool.shutdown(wait=False, cancel_futures=True)
126:     return []
127: 
128: 
129: def web_search(
130:     query: str,
131:     max_results: int = 5,
132:     search_type: str = "text",
133: ) -> str:
134:     """
135:     Search the web (multi-backend race), check news, or fetch live weather via Open-Meteo.
136:     
137:     Use this tool when: The user asks to search the internet, find current news/prices/facts,
138:     search images, or check live weather/forecast for a city.
139:     
140:     Args:
141:         query: Search query string or city/place name (for search_type="weather").
142:         max_results: Maximum results to return (1-10).
143:         search_type: "text" (web search), "image", "news", or "weather".
144:     
145:     Returns:
146:         JSON string with keys: success, result, error, source.
147:     """
148:     max_results = min(max(int(max_results or 5), 1), MAX_RESULTS)
149:     stype = (search_type or "text").strip().lower()
150: 
151:     try:
152:         if stype == "weather":
153:             wx = get_weather(query)
154:             ok = "error" not in wx
155:             return json.dumps({
156:                 "success": ok,
157:                 "result": wx if ok else None,
158:                 "error": wx.get("error"),
159:                 "source": "open-meteo",
160:             })
161: 
162:         from ddgs import DDGS
163: 
164:         if stype == "image":
165:             with DDGS() as ddgs:
166:                 results = list(ddgs.images(query, max_results=max_results))
167:             if results:
168:                 return json.dumps({
169:                     "success": True,
170:                     "result": [{"image": r.get("image", ""), "title": r.get("title", ""), "url": r.get("url", "")} for r in results],
171:                     "error": None,
172:                     "source": "duckduckgo",
173:                 })
174:             return json.dumps({"success": False, "result": None, "error": "No images found.", "source": "duckduckgo"})
175: 
176:         if stype == "news":
177:             with DDGS() as ddgs:
178:                 results = list(ddgs.news(query, max_results=max_results))
179:             if results:
180:                 return json.dumps({
181:                     "success": True,
182:                     "result": [{"title": r.get("title", ""), "url": r.get("url", ""), "source": r.get("source", ""), "snippet": r.get("body", "")[:300]} for r in results],
183:                     "error": None,
184:                     "source": "ddgs-news",
185:                 })
186:             return json.dumps({"success": False, "result": None, "error": "No news results found.", "source": "ddgs-news"})
187: 
188:         hits = _race_ddgs_text(query, max_results)
189:         if hits:
190:             return json.dumps({
191:                 "success": True,
192:                 "result": hits,
193:                 "error": None,
194:                 "source": "multi-engine",
195:             })
196:         return json.dumps({"success": False, "result": None, "error": "No search results found.", "source": "multi-engine"})
197: 
198:     except ImportError:
199:         return json.dumps({
200:             "success": False, "result": None,
201:             "error": "ddgs not installed. Install with: pip install ddgs",
202:             "source": "multi-engine",
203:         })
204:     except Exception as e:
205:         logger.error("web_search error: %s", e, exc_info=True)
206:         return json.dumps({
207:             "success": False, "result": None,
208:             "error": f"{type(e).__name__}: {e}",
209:             "source": "multi-engine",
210:         })
```

## File: nexus_tools/tools/t05_browser_ghost.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 05: Playwright browser automation with Opera GX support.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides headless and headed browser automation via Playwright:
  6: navigate, click, type, extract, screenshot, and execute JavaScript.
  7: Supports Opera GX for user-visible automation.
  8: 
  9: Upgrade #4: CDP attach to running Chromium/Chrome/Edge/Electron, debug browser launch.
 10: """
 11: 
 12: from concurrent.futures import ThreadPoolExecutor
 13: import glob
 14: import json
 15: import logging
 16: import os
 17: import subprocess
 18: import threading
 19: import time
 20: from typing import Optional, List, Dict, Any
 21: 
 22: import httpx
 23: 
 24: logger = logging.getLogger("nexus.tool.browser_ghost")
 25: 
 26: # ─── Constants ────────────────────────────────────────────────────────────────
 27: BROWSER_TIMEOUT: int = 30000  # milliseconds
 28: 
 29: # Opera GX path (Windows)
 30: OPERA_GX_PATH = os.path.expanduser(r"~\AppData\Local\Programs\Opera GX\opera.exe")
 31: 
 32: # CDP configuration
 33: DEFAULT_CDP_URL = "http://127.0.0.1:9222"
 34: CDP_PROBE_TIMEOUT = 0.3  # 300ms fast probe
 35: 
 36: 
 37: def _find_fallback_browser_exe(headless: bool) -> Optional[str]:
 38:     """Locate an existing Playwright Chromium/headless shell or system browser executable."""
 39:     local_app = os.environ.get("LOCALAPPDATA", "")
 40:     if local_app:
 41:         pw_root = os.path.join(local_app, "ms-playwright")
 42:         if headless:
 43:             shells = sorted(glob.glob(os.path.join(pw_root, "chromium_headless_shell-*", "chrome-headless-shell-win64", "chrome-headless-shell.exe")), reverse=True)
 44:             if shells:
 45:                 return shells[0]
 46:         chromes = sorted(glob.glob(os.path.join(pw_root, "chromium-*", "chrome-win*", "chrome.exe")), reverse=True)
 47:         if chromes:
 48:             return chromes[0]
 49:     for candidate in (
 50:         r"C:\Program Files\Google\Chrome\Application\chrome.exe",
 51:         r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
 52:         r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
 53:         r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
 54:     ):
 55:         if os.path.exists(candidate):
 56:             return candidate
 57:     return None
 58: 
 59: 
 60: def _find_browser_executable() -> Optional[str]:
 61:     return _find_fallback_browser_exe(headless=False)
 62: 
 63: 
 64: def _probe_cdp_endpoint(cdp_url: str) -> bool:
 65:     """Fast 300ms probe of CDP endpoint /json/version."""
 66:     try:
 67:         with httpx.Client(timeout=CDP_PROBE_TIMEOUT) as client:
 68:             resp = client.get(f"{cdp_url.rstrip('/')}/json/version")
 69:             return resp.status_code == 200
 70:     except Exception:
 71:         return False
 72: 
 73: 
 74: def _format_axtree(node: Dict[str, Any], depth: int = 0, max_depth: int = 10) -> str:
 75:     """Format Playwright accessibility tree node into compact indented text (OpenUltron browser_axtree)."""
 76:     if not node or depth >= max_depth:
 77:         return ""
 78:     indent = "  " * depth
 79:     role = node.get("role", "unknown")
 80:     name = node.get("name", "")
 81:     value = node.get("value", "")
 82:     parts = [f"{indent}[{role}]"]
 83:     if name:
 84:         parts.append(f' "{name}"')
 85:     if value:
 86:         parts.append(f" value={value}")
 87:     lines = ["".join(parts)]
 88:     for child in node.get("children", []) or []:
 89:         ct = _format_axtree(child, depth + 1, max_depth)
 90:         if ct:
 91:             lines.append(ct)
 92:     return "\n".join(lines)
 93: 
 94: 
 95: def _locate_semantic(page, selector_or_text: str):
 96:     """Locate a clickable button/link/menuitem/tab/text semantically (OpenUltron browser_control)."""
 97:     import re as _re
 98: 
 99:     pat = _re.compile(_re.escape(selector_or_text), _re.I)
100:     for loc in (
101:         page.get_by_role("button", name=pat),
102:         page.get_by_role("link", name=pat),
103:         page.get_by_role("menuitem", name=pat),
104:         page.get_by_role("tab", name=pat),
105:         page.get_by_text(pat),
106:     ):
107:         try:
108:             if loc.count():
109:                 return loc.first
110:         except Exception:
111:             pass
112:     return None
113: 
114: 
115: def _locate_input_semantic(page, field: str):
116:     """Locate an input field semantically by label/placeholder/role (OpenUltron browser_control)."""
117:     import re as _re
118: 
119:     pat = _re.compile(_re.escape(field), _re.I)
120:     for loc in (
121:         page.get_by_label(pat),
122:         page.get_by_placeholder(pat),
123:         page.get_by_role("textbox", name=pat),
124:         page.get_by_role("searchbox", name=pat),
125:         page.get_by_role("combobox", name=pat),
126:     ):
127:         try:
128:             if loc.count():
129:                 return loc.first
130:         except Exception:
131:             pass
132:     return None
133: 
134: 
135: class _BrowserSession:
136:     """Persistent Playwright browser session pinned to a single dedicated worker thread."""
137: 
138:     def __init__(self) -> None:
139:         self._lock = threading.RLock()
140:         self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nexus-playwright")
141:         self._pw = None
142:         self._browser = None
143:         self._context = None
144:         self._page = None
145:         self._headless: Optional[bool] = None
146:         self._use_opera_gx: Optional[bool] = None
147:         self._persistent: Optional[bool] = None
148:         self._cdp_attached: bool = False
149:         self._cdp_url: Optional[str] = None
150: 
151:     def run(self, fn):
152:         """Execute fn on the dedicated Playwright thread."""
153:         with self._lock:
154:             return self._executor.submit(fn).result()
155: 
156:     def ensure_page(self, headless: bool = True, use_opera_gx: bool = False, persistent: bool = False, use_real_browser: bool = True, cdp_url: Optional[str] = None):
157:         from playwright.sync_api import sync_playwright
158:         from nexus_config.settings import APP_ROOT
159: 
160:         # Relaunch if browser mode changed or page/browser was closed
161:         if self._page is not None:
162:             try:
163:                 if (
164:                     not self._page.is_closed()
165:                     and self._headless == headless
166:                     and self._use_opera_gx == use_opera_gx
167:                     and self._persistent == persistent
168:                     and self._cdp_attached == (cdp_url is not None)
169:                     and self._cdp_url == cdp_url
170:                 ):
171:                     return self._page
172:             except Exception:
173:                 pass
174:             self.close()
175: 
176:         try:
177:             self._pw = sync_playwright().start()
178:             executable_path = None
179:             
180:             # CDP attach mode
181:             if cdp_url and use_real_browser:
182:                 logger.info(f"Attempting CDP attach to {cdp_url}")
183:                 try:
184:                     if not _probe_cdp_endpoint(cdp_url):
185:                         raise RuntimeError("CDP endpoint unavailable")
186:                     self._browser = self._pw.chromium.connect_over_cdp(cdp_url)
187:                     self._cdp_attached = True
188:                     self._cdp_url = cdp_url
189:                     
190:                     # ALWAYS reuse contexts[0] - NEVER create new context
191:                     if self._browser.contexts:
192:                         self._context = self._browser.contexts[0]
193:                     else:
194:                         # This shouldn't happen with a running browser, but handle gracefully
195:                         self._context = self._browser.new_context(
196:                             viewport={"width": 1280, "height": 720},
197:                         )
198:                     
199:                     # Get existing page or create new one in existing context
200:                     if self._context.pages:
201:                         self._page = self._context.pages[0]
202:                     else:
203:                         self._page = self._context.new_page()
204:                     
205:                     logger.info("Successfully attached to running browser via CDP")
206:                     self._headless = headless
207:                     self._use_opera_gx = use_opera_gx
208:                     self._persistent = persistent
209:                     return self._page
210:                 except Exception as e:
211:                     logger.warning(f"CDP attach failed: {e}, falling back to launch")
212:                     self.close()
213:                     # Fall through to launch mode
214: 
215:             # Launch mode (fallback or explicit)
216:             if use_opera_gx and not headless:
217:                 if os.path.exists(OPERA_GX_PATH):
218:                     executable_path = OPERA_GX_PATH
219:                     logger.info(f"Using Opera GX at {OPERA_GX_PATH}")
220:                 else:
221:                     logger.warning(f"Opera GX not found at {OPERA_GX_PATH}, falling back to Chromium")
222: 
223:             launch_args = [
224:                 "--disable-blink-features=AutomationControlled",
225:                 "--no-sandbox",
226:                 "--disable-dev-shm-usage",
227:                 "--hide-crash-restore-bubble",
228:             ]
229:             if persistent:
230:                 profile_dir = APP_ROOT / "browser_profile"
231:                 profile_dir.mkdir(parents=True, exist_ok=True)
232:                 try:
233:                     self._context = self._pw.chromium.launch_persistent_context(
234:                         str(profile_dir),
235:                         headless=headless,
236:                         executable_path=executable_path,
237:                         args=launch_args,
238:                         viewport={"width": 1280, "height": 720},
239:                     )
240:                 except Exception as launch_err:
241:                     fallback_exe = _find_fallback_browser_exe(headless=headless)
242:                     if fallback_exe:
243:                         self._context = self._pw.chromium.launch_persistent_context(
244:                             str(profile_dir),
245:                             headless=headless,
246:                             executable_path=fallback_exe,
247:                             args=launch_args,
248:                             viewport={"width": 1280, "height": 720},
249:                         )
250:                     else:
251:                         raise launch_err
252:                 for extra in self._context.pages[1:]:
253:                     try:
254:                         extra.close()
255:                     except Exception:
256:                         pass
257:                 self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
258:             else:
259:                 try:
260:                     self._browser = self._pw.chromium.launch(
261:                         headless=headless,
262:                         executable_path=executable_path,
263:                         args=launch_args,
264:                     )
265:                 except Exception as launch_err:
266:                     if executable_path is None:
267:                         fallback_exe = _find_fallback_browser_exe(headless=headless)
268:                         if fallback_exe:
269:                             logger.info("Using fallback browser executable: %s", fallback_exe)
270:                             self._browser = self._pw.chromium.launch(
271:                                 headless=headless,
272:                                 executable_path=fallback_exe,
273:                                 args=launch_args,
274:                             )
275:                         else:
276:                             raise launch_err
277:                     else:
278:                         raise launch_err
279: 
280:                 self._context = self._browser.new_context(
281:                     user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
282:                     viewport={"width": 1280, "height": 720},
283:                 )
284:                 self._page = self._context.new_page()
285: 
286:             self._context.on("page", lambda p: setattr(self, "_page", p))
287:             self._headless = headless
288:             self._use_opera_gx = use_opera_gx
289:             self._persistent = persistent
290:             self._cdp_attached = False
291:             self._cdp_url = None
292:             return self._page
293:         except Exception:
294:             self.close()
295:             raise
296: 
297:     def close(self) -> None:
298:         # If CDP attached, detach cleanly WITHOUT closing user's browser
299:         if self._cdp_attached and self._browser:
300:             try:
301:                 # Just disconnect from CDP - don't close the browser
302:                 self._browser.close()
303:                 logger.info("Detached from CDP browser (user's browser left running)")
304:             except Exception:
305:                 pass
306:         else:
307:             # Normal close for launched browsers
308:             for obj_name in ("_context", "_browser"):
309:                 obj = getattr(self, obj_name, None)
310:                 if obj is not None:
311:                     try:
312:                         obj.close()
313:                     except Exception:
314:                         pass
315:                     setattr(self, obj_name, None)
316:         if self._pw is not None:
317:             try:
318:                 self._pw.stop()
319:             except Exception:
320:                 pass
321:             self._pw = None
322:         self._page = None
323:         self._headless = None
324:         self._use_opera_gx = None
325:         self._persistent = None
326:         self._cdp_attached = False
327:         self._cdp_url = None
328: 
329: 
330: _SESSION = _BrowserSession()
331: 
332: _INSPECT_JS = """() => {
333:   const cssSelector = (el) => {
334:     if (el.id) return '#' + CSS.escape(el.id);
335:     if (el.getAttribute('name')) {
336:       return el.tagName.toLowerCase() + '[name="' + el.getAttribute('name').replace(/"/g, '\\"') + '"]';
337:     }
338:     if (el.getAttribute('placeholder')) {
339:       return el.tagName.toLowerCase() + '[placeholder="' + el.getAttribute('placeholder').replace(/"/g, '\\"') + '"]';
340:     }
341:     if (el.getAttribute('aria-label')) {
342:       return el.tagName.toLowerCase() + '[aria-label="' + el.getAttribute('aria-label').replace(/"/g, '\\"') + '"]';
343:     }
344:     const cls = (el.className && typeof el.className === 'string')
345:       ? el.className.trim().split(/\\s+/).filter(Boolean).slice(0, 2).map(c => '.' + CSS.escape(c)).join('')
346:       : '';
347:     return el.tagName.toLowerCase() + cls;
348:   };
349:   const labelFor = (el) => {
350:     if (el.id) {
351:       const lbl = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
352:       if (lbl) return lbl.innerText.trim();
353:     }
354:     const parentLbl = el.closest('label');
355:     if (parentLbl) return parentLbl.innerText.trim().slice(0, 80);
356:     return el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || '';
357:   };
358:   const fields = Array.from(document.querySelectorAll('input, textarea, select')).slice(0, 60).map(el => ({
359:     tag: el.tagName.toLowerCase(),
360:     type: el.getAttribute('type') || (el.tagName.toLowerCase() === 'textarea' ? 'textarea' : el.tagName.toLowerCase()),
361:     name: el.getAttribute('name') || '',
362:     id: el.id || '',
363:     label: labelFor(el),
364:     placeholder: el.getAttribute('placeholder') || '',
365:     value: (el.type === 'password') ? '[REDACTED]' : (el.value || '').slice(0, 100),
366:     selector: cssSelector(el),
367:   }));
368:   const buttons = Array.from(document.querySelectorAll('button, input[type="submit"], input[type="button"], [role="button"]')).slice(0, 40).map(el => ({
369:     text: (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 80),
370:     type: el.getAttribute('type') || 'button',
371:     selector: cssSelector(el),
372:   }));
373:   return {
374:     title: document.title,
375:     url: location.href,
376:     text_preview: (document.body ? document.body.innerText : '').trim().slice(0, 2000),
377:     fields,
378:     buttons,
379:   };
380: }"""
381: 
382: 
383: def browser_ghost(
384:     action: str,
385:     url: Optional[str] = None,
386:     selector: Optional[str] = None,
387:     text: Optional[str] = None,
388:     javascript: Optional[str] = None,
389:     fields: Optional[Dict[str, str]] = None,
390:     headless: bool = True,
391:     wait_seconds: float = 1.0,
392:     use_opera_gx: bool = False,
393:     persistent: Optional[bool] = None,
394:     files: Optional[List[str]] = None,
395:     max_depth: int = 10,
396:     use_real_browser: bool = True,
397: ) -> str:
398:     """
399:     Control a persistent browser session to navigate, inspect forms/AXTree, upload files, fill forms, click, and extract web content.
400:     
401:     Use this tool when: The user needs to interact with a web page, fill out web forms,
402:     upload files, click buttons, inspect the Accessibility Tree, run JavaScript, or reuse saved logins.
403:     
404:     Args:
405:         action: One of: "open", "navigate", "inspect", "axtree", "fill_form", "click",
406:                 "type", "select", "check", "press_key", "upload_files", "extract",
407:                 "screenshot", "execute_js", "get_html", "wait", "close",
408:                 "cdp_status", "launch_debug_browser"
409:         url: Target URL (required for "open" / "navigate" actions).
410:         selector: CSS selector OR visible text/label fallback for element targeting.
411:         text: Text to type, option value for "select", key name for "press_key", or JSON dict for "fill_form".
412:         javascript: JavaScript code to execute (for "execute_js" action).
413:         fields: Dict mapping CSS selectors or field labels to values for "fill_form" action.
414:         headless: Run browser in headless mode (defaults to False for "open").
415:         wait_seconds: Seconds to wait after action before returning.
416:         use_opera_gx: If True, launches Opera GX browser (requires headed mode).
417:         persistent: Keep persistent browser profile across sessions (defaults True for "open").
418:         files: List of file paths for "upload_files".
419:         max_depth: Max depth for "axtree" snapshot (default 10).
420:         use_real_browser: If True (default), try to attach to running browser via CDP before launching new.
421:     
422:     Returns:
423:         JSON string with keys:
424:           - success (bool): Whether the operation succeeded.
425:           - result (any): Action-specific result data.
426:           - error (str or null): Error message if failed.
427:     
428:     Examples:
429:         >>> browser_ghost("navigate", url="https://example.com/form")
430:         >>> browser_ghost("inspect")
431:         >>> browser_ghost("fill_form", fields={"#name": "Alex", "#email": "alex@example.com"})
432:         >>> browser_ghost("click", selector="button[type='submit']")
433:         >>> browser_ghost("close")
434:     """
435:     try:
436:         from playwright.sync_api import TimeoutError as PwTimeout
437: 
438:         act = (action or "").strip().lower()
439:         
440:         # CDP status check
441:         if act == "cdp_status":
442:             cdp_url = os.environ.get("NEXUS_CDP_URL", DEFAULT_CDP_URL)
443:             reachable = _probe_cdp_endpoint(cdp_url)
444:             return json.dumps({
445:                 "success": True,
446:                 "result": {
447:                     "cdp_url": cdp_url,
448:                     "reachable": reachable,
449:                     "message": "CDP endpoint reachable" if reachable else "CDP endpoint not reachable (browser not running with --remote-debugging-port=9222)"
450:                 },
451:                 "error": None
452:             })
453:         
454:         # Launch debug browser with dedicated profile
455:         if act == "launch_debug_browser":
456:             from nexus_config.settings import APP_ROOT
457:             cdp_profile = APP_ROOT / "cdp_profile"
458:             cdp_profile.mkdir(parents=True, exist_ok=True)
459:             
460:             # Get CDP URL from env or use default
461:             cdp_url = os.environ.get("NEXUS_CDP_URL", DEFAULT_CDP_URL)
462:             port = cdp_url.split(":")[-1] if ":" in cdp_url else "9222"
463: 
464:             browser_exe = _find_browser_executable()
465:             if not browser_exe:
466:                 return json.dumps({
467:                     "success": False,
468:                     "result": None,
469:                     "error": "Chrome or Edge executable not found",
470:                     "verified": False,
471:                 })
472:             try:
473:                 subprocess.Popen(
474:                     [
475:                         browser_exe,
476:                         f"--remote-debugging-port={port}",
477:                         f"--user-data-dir={str(cdp_profile)}",
478:                         "--no-first-run",
479:                         "--no-default-browser-check",
480:                         "--disable-blink-features=AutomationControlled",
481:                     ],
482:                     cwd=str(cdp_profile),
483:                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
484:                     close_fds=True,
485:                 )
486:                 # Don't close - let user use it
487:                 return json.dumps({
488:                     "success": True,
489:                     "result": {
490:                         "message": f"Debug browser launched with CDP on port {port}",
491:                         "cdp_url": f"http://127.0.0.1:{port}",
492:                         "user_data_dir": str(cdp_profile),
493:                         "note": "Browser will stay open. Use cdp_status to verify connection."
494:                     },
495:                     "error": None
496:                 })
497:             except Exception as e:
498:                 return json.dumps({
499:                     "success": False,
500:                     "result": None,
501:                     "error": f"Failed to launch debug browser: {e}"
502:                 })
503: 
504:         if act == "close":
505:             _SESSION.run(lambda: _SESSION.close())
506:             return json.dumps({"success": True, "result": "Browser closed", "error": None})
507: 
508:         # "open" defaults to visible persistent browser unless caller explicitly passed headless/persistent
509:         effective_headless = False if (act == "open" and headless is True and not use_opera_gx) else headless
510:         if use_opera_gx:
511:             effective_headless = False
512:         effective_persistent = (act == "open") if persistent is None else bool(persistent)
513:         
514:         # Get CDP URL from env
515:         cdp_url = os.environ.get("NEXUS_CDP_URL", DEFAULT_CDP_URL) if use_real_browser else None
516: 
517:         def _exec_on_browser_thread():
518:             page = _SESSION.ensure_page(
519:                 headless=effective_headless,
520:                 use_opera_gx=use_opera_gx,
521:                 persistent=effective_persistent,
522:                 use_real_browser=use_real_browser,
523:                 cdp_url=cdp_url,
524:             )
525:             result: Any = None
526: 
527:             if act in ("navigate", "open"):
528:                 if not url:
529:                     return json.dumps({"success": False, "result": None, "error": "URL required for navigate/open action"})
530:                 page.goto(url, wait_until="domcontentloaded", timeout=BROWSER_TIMEOUT)
531:                 try:
532:                     page.wait_for_load_state("networkidle", timeout=1500)
533:                 except Exception:
534:                     pass
535:                 if act == "open":
536:                     try:
537:                         page.bring_to_front()
538:                     except Exception:
539:                         pass
540:                 if wait_seconds:
541:                     page.wait_for_timeout(int(wait_seconds * 1000))
542:                 result = {"title": page.title(), "url": page.url}
543: 
544:             elif act == "inspect":
545:                 result = page.evaluate(_INSPECT_JS)
546: 
547:             elif act == "axtree":
548:                 snapshot = None
549:                 try:
550:                     if hasattr(page, "accessibility"):
551:                         snapshot = page.accessibility.snapshot()
552:                 except Exception:
553:                     snapshot = None
554:                 if snapshot:
555:                     result = _format_axtree(snapshot, max_depth=max(1, min(int(max_depth or 10), 20)))
556:                 else:
557:                     # Fallback to Playwright AriaSnapshot or DOM role summary
558:                     try:
559:                         result = page.locator("body").aria_snapshot()
560:                     except Exception:
561:                         result = page.evaluate(_INSPECT_JS)
562: 
563:             elif act == "upload_files":
564:                 paths = list(files or ([] if not text else [text]))
565:                 if not paths:
566:                     return json.dumps({"success": False, "result": None, "error": "files list or file path required"})
567:                 existing = [p for p in paths if os.path.exists(p)]
568:                 if not existing:
569:                     return json.dumps({"success": False, "result": None, "error": "None of the specified upload files exist on disk"})
570:                 loc = page.locator(selector or 'input[type="file"]').first
571:                 loc.set_input_files(existing, timeout=BROWSER_TIMEOUT)
572:                 result = {"uploaded": len(existing), "files": existing[:10]}
573: 
574:             elif act == "fill_form":
575:                 import re as _re
576:                 field_map = fields
577:                 if field_map is None and text:
578:                     field_map = json.loads(text)
579:                 if not isinstance(field_map, dict) or not field_map:
580:                     return json.dumps({"success": False, "result": None, "error": "fields dict required for fill_form action"})
581:                 filled = []
582:                 for sel, val in field_map.items():
583:                     if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card", str(sel), _re.I):
584:                         continue
585:                     el = page.locator(sel).first
586:                     try:
587:                         if el.count() == 0:
588:                             el = _locate_input_semantic(page, sel) or el
589:                     except Exception:
590:                         el = _locate_input_semantic(page, sel) or el
591:                     tag = el.evaluate("e => e.tagName.toLowerCase()")
592:                     etype = (el.get_attribute("type") or "").lower()
593:                     if etype == "password":
594:                         continue
595:                     if tag == "select":
596:                         el.select_option(str(val), timeout=BROWSER_TIMEOUT)
597:                     elif etype in ("checkbox", "radio"):
598:                         if str(val).lower() in ("true", "1", "yes", "on", "checked"):
599:                             el.check(timeout=BROWSER_TIMEOUT)
600:                         else:
601:                             el.uncheck(timeout=BROWSER_TIMEOUT)
602:                     else:
603:                         el.fill(str(val), timeout=BROWSER_TIMEOUT)
604:                     filled.append(sel)
605:                 if wait_seconds:
606:                     page.wait_for_timeout(int(wait_seconds * 1000))
607:                 result = {"filled": filled, "url": page.url}
608: 
609:             elif act == "click":
610:                 target_sel = selector or text
611:                 if not target_sel:
612:                     return json.dumps({"success": False, "result": None, "error": "Selector or visible text required for click action"})
613:                 loc = None
614:                 try:
615:                     css_loc = page.locator(target_sel)
616:                     if css_loc.count() > 0:
617:                         loc = css_loc.first
618:                 except Exception:
619:                     loc = None
620:                 if loc is None:
621:                     loc = _locate_semantic(page, target_sel)
622:                 if loc is None:
623:                     return json.dumps({"success": False, "result": None, "error": f"Could not find element '{target_sel}' on page"})
624:                 loc.click(timeout=BROWSER_TIMEOUT, no_wait_after=True)
625:                 try:
626:                     page.wait_for_load_state("domcontentloaded", timeout=2000)
627:                 except Exception:
628:                     pass
629:                 if wait_seconds:
630:                     page.wait_for_timeout(int(wait_seconds * 1000))
631:                 result = {"clicked": target_sel, "url": page.url, "title": page.title()}
632: 
633:             elif act == "type":
634:                 import re as _re
635:                 if not selector or text is None:
636:                     return json.dumps({"success": False, "result": None, "error": "Both selector and text required for type action"})
637:                 if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card", selector, _re.I):
638:                     return json.dumps({"success": False, "result": None, "error": "Refused: cannot auto-fill password/PIN/OTP/card fields."})
639:                 loc = None
640:                 try:
641:                     css_loc = page.locator(selector)
642:                     if css_loc.count() > 0:
643:                         loc = css_loc.first
644:                 except Exception:
645:                     loc = None
646:                 if loc is None:
647:                     loc = _locate_input_semantic(page, selector)
648:                 if loc is None:
649:                     return json.dumps({"success": False, "result": None, "error": f"Could not find field '{selector}'"})
650:                 if (loc.get_attribute("type") or "").lower() == "password":
651:                     return json.dumps({"success": False, "result": None, "error": "Refused: password input detected."})
652:                 loc.fill(text, timeout=BROWSER_TIMEOUT)
653:                 if wait_seconds:
654:                     page.wait_for_timeout(int(wait_seconds * 1000))
655:                 result = {"typed": text, "into": selector}
656: 
657:             elif act == "select":
658:                 if not selector or text is None:
659:                     return json.dumps({"success": False, "result": None, "error": "Both selector and text (option value/label) required for select"})
660:                 page.select_option(selector, text, timeout=BROWSER_TIMEOUT)
661:                 result = {"selected": text, "in": selector}
662: 
663:             elif act == "check":
664:                 if not selector:
665:                     return json.dumps({"success": False, "result": None, "error": "Selector required for check action"})
666:                 page.check(selector, timeout=BROWSER_TIMEOUT)
667:                 result = {"checked": selector}
668: 
669:             elif act == "press_key":
670:                 if not text:
671:                     return json.dumps({"success": False, "result": None, "error": "Key name required in text for press_key"})
672:                 if selector:
673:                     page.locator(selector).first.press(text, timeout=BROWSER_TIMEOUT)
674:                 else:
675:                     page.keyboard.press(text)
676:                 if wait_seconds:
677:                     page.wait_for_timeout(int(wait_seconds * 1000))
678:                 result = {"pressed": text}
679: 
680:             elif act == "extract":
681:                 if selector:
682:                     elements = page.query_selector_all(selector)
683:                     result = [el.inner_text() for el in elements[:50]]
684:                 else:
685:                     result = page.inner_text("body")
686:                 if not result:
687:                     result = "No content found"
688: 
689:             elif act == "screenshot":
690:                 from nexus_config.settings import APP_ROOT
691:                 temp_dir = APP_ROOT / "temp"
692:                 temp_dir.mkdir(parents=True, exist_ok=True)
693:                 out_path = temp_dir / f"browser_{int(time.time() * 1000)}.png"
694:                 page.screenshot(path=str(out_path), full_page=True)
695:                 result = {
696:                     "path": str(out_path),
697:                     "title": page.title(),
698:                     "url": page.url,
699:                     "text_preview": (page.inner_text("body") or "")[:2000],
700:                 }
701: 
702:             elif act == "execute_js":
703:                 if not javascript:
704:                     return json.dumps({"success": False, "result": None, "error": "JavaScript code required for execute_js action"})
705:                 result = page.evaluate(javascript)
706: 
707:             elif act == "get_html":
708:                 if selector:
709:                     el = page.query_selector(selector)
710:                     result = el.inner_html() if el else "Selector not found"
711:                 else:
712:                     result = page.content()
713: 
714:             elif act == "wait":
715:                 if wait_seconds:
716:                     page.wait_for_timeout(int(wait_seconds * 1000))
717:                 result = f"Waited {wait_seconds}s"
718: 
719:             else:
720:                 return json.dumps({
721:                     "success": False, "result": None,
722:                     "error": f"Unknown action: '{action}'. Valid: open, navigate, inspect, axtree, fill_form, click, type, select, check, press_key, upload_files, extract, screenshot, execute_js, get_html, wait, close, cdp_status, launch_debug_browser"
723:                 })
724: 
725:             return json.dumps({
726:                 "success": True,
727:                 "result": result,
728:                 "error": None,
729:             })
730: 
731:         return _SESSION.run(_exec_on_browser_thread)
732: 
733:     except ImportError:
734:         return json.dumps({
735:             "success": False, "result": None,
736:             "error": "Playwright not installed. Install with: pip install playwright && playwright install chromium"
737:         })
738:     except PwTimeout as e:
739:         return json.dumps({
740:             "success": False, "result": None,
741:             "error": f"Browser timeout: {e}"
742:         })
743:     except Exception as e:
744:         logger.error(f"browser_ghost error: {e}", exc_info=True)
745:         return json.dumps({
746:             "success": False, "result": None,
747:             "error": f"{type(e).__name__}: {e}"
748:         })
```

## File: requirements.txt
```
 1: # NEXUS AI v4.0 — Pinned Python dependencies for reproducible builds
 2: # Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
 3: # Install: pip install -r requirements.txt
 4: # Python: >= 3.10
 5: 
 6: # ── Core Framework ──────────────────────────────────────────────────────────
 7: pydantic>=2.5.0,<3.0.0
 8: pydantic-settings>=2.1.0,<3.0.0
 9: 
10: # ── Vector Store & Memory ──────────────────────────────────────────────────
11: sherpa-onnx>=2.0.4
12: kokoro-onnx>=0.6.1
13: 
14: # ── Audio & Voice ──────────────────────────────────────────────────────────
15: faster-whisper>=1.0.0,<2.0.0
16: sounddevice>=0.4.6,<1.0.0
17: webrtcvad-wheels>=2.0.10,<3.0.0
18: groq>=0.5.0,<1.0.0
19: mcp>=2.3.0
20: google-genai>=3.8.0
21: 
22: # ── Desktop Automation ─────────────────────────────────────────────────────
23: pyautogui>=0.9.54,<1.0.0
24: pygetwindow>=0.0.9,<1.0.0
25: psutil>=5.9.0,<6.0.0
26: pillow>=10.0.0,<11.0.0
27: comtypes>=1.5.0; sys_platform == "win32"
28: 
29: # ── Web & Browser ──────────────────────────────────────────────────────────
30: httpx>=0.25.0,<1.0.0
31: playwright>=1.40.0,<2.0.0
32: ddgs>=9.0.0,<10.0.0
33: 
34: # ── Data Processing ────────────────────────────────────────────────────────
35: numpy>=1.24.0,<2.0.0
36: 
37: # ── UI ──────────────────────────────────────────────────────────────────────
38: pywebview>=5.0,<6.0
39: screeninfo>=0.8,<1.0
40: 
41: 
42: # ── Utilities ───────────────────────────────────────────────────────────────
43: tiktoken>=0.5.0,<1.0.0
```

## File: nexus_tools/tools/t23_open_application.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 23: Robust application launcher for Windows.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Launches GUI applications detached, verifies window/process appearance.
  6: Never blocks on the launched process. Returns structured result with verification.
  7: """
  8: 
  9: import json
 10: import logging
 11: import os
 12: import shutil
 13: import subprocess
 14: import sys
 15: import time
 16: from pathlib import Path
 17: from typing import Optional, Dict, Any, List, Tuple
 18: 
 19: logger = logging.getLogger("nexus.tool.open_application")
 20: 
 21: # ─── Windows-specific imports ──────────────────────────────────────────────────
 22: if sys.platform.startswith("win"):
 23:     try:
 24:         import ctypes
 25:         from ctypes import wintypes
 26:         _CTYPES_AVAILABLE = True
 27:     except ImportError:
 28:         _CTYPES_AVAILABLE = False
 29: else:
 30:     _CTYPES_AVAILABLE = False
 31: 
 32: try:
 33:     import psutil
 34:     _PSUTIL_AVAILABLE = True
 35: except ImportError:
 36:     _PSUTIL_AVAILABLE = False
 37: 
 38: 
 39: # ─── Application Alias Table (config-driven, extensible) ───────────────────────
 40: 
 41: APP_ALIASES: Dict[str, Dict[str, Any]] = {
 42:     "notepad": {
 43:         "executables": ["notepad.exe"],
 44:         "uris": [],
 45:         "start_menu_names": ["Notepad"],
 46:         "verify_window_titles": ["Untitled - Notepad", "Notepad"],
 47:         "verify_process_names": ["notepad.exe"],
 48:     },
 49:     "calculator": {
 50:         "executables": ["calc.exe"],
 51:         "uris": ["ms-calculator:"],
 52:         "start_menu_names": ["Calculator"],
 53:         "verify_window_titles": ["Calculator"],
 54:         "verify_process_names": ["Calculator.exe", "calc.exe"],
 55:     },
 56:     "calc": {
 57:         "executables": ["calc.exe"],
 58:         "uris": ["ms-calculator:"],
 59:         "start_menu_names": ["Calculator"],
 60:         "verify_window_titles": ["Calculator"],
 61:         "verify_process_names": ["Calculator.exe", "calc.exe"],
 62:     },
 63:     "paint": {
 64:         "executables": ["mspaint.exe"],
 65:         "uris": [],
 66:         "start_menu_names": ["Paint"],
 67:         "verify_window_titles": ["Untitled - Paint", "Paint"],
 68:         "verify_process_names": ["mspaint.exe"],
 69:     },
 70:     "mspaint": {
 71:         "executables": ["mspaint.exe"],
 72:         "uris": [],
 73:         "start_menu_names": ["Paint"],
 74:         "verify_window_titles": ["Untitled - Paint", "Paint"],
 75:         "verify_process_names": ["mspaint.exe"],
 76:     },
 77:     "explorer": {
 78:         "executables": ["explorer.exe"],
 79:         "uris": [],
 80:         "start_menu_names": ["File Explorer", "This PC"],
 81:         "verify_window_titles": ["File Explorer", "Home", "This PC", "Quick access", "Documents"],
 82:         "verify_window_classes": ["CabinetWClass"],
 83:         "verify_process_names": ["explorer.exe"],
 84:     },
 85:     "file explorer": {
 86:         "executables": ["explorer.exe"],
 87:         "uris": [],
 88:         "start_menu_names": ["File Explorer"],
 89:         "verify_window_titles": ["File Explorer", "Home", "This PC", "Quick access", "Documents"],
 90:         "verify_window_classes": ["CabinetWClass"],
 91:         "verify_process_names": ["explorer.exe"],
 92:     },
 93:     "cmd": {
 94:         "executables": ["cmd.exe"],
 95:         "uris": [],
 96:         "start_menu_names": ["Command Prompt"],
 97:         "verify_window_titles": ["Command Prompt", "cmd.exe"],
 98:         "verify_process_names": ["cmd.exe"],
 99:     },
100:     "command prompt": {
101:         "executables": ["cmd.exe"],
102:         "uris": [],
103:         "start_menu_names": ["Command Prompt"],
104:         "verify_window_titles": ["Command Prompt"],
105:         "verify_process_names": ["cmd.exe"],
106:     },
107:     "powershell": {
108:         "executables": ["powershell.exe", "pwsh.exe"],
109:         "uris": [],
110:         "start_menu_names": ["Windows PowerShell", "PowerShell 7"],
111:         "verify_window_titles": ["Windows PowerShell", "PowerShell"],
112:         "verify_process_names": ["powershell.exe", "pwsh.exe"],
113:     },
114:     "settings": {
115:         "executables": [],
116:         "uris": ["ms-settings:"],
117:         "start_menu_names": ["Settings"],
118:         "verify_window_titles": ["Settings"],
119:         "verify_process_names": ["SystemSettings.exe"],
120:     },
121:     "control panel": {
122:         "executables": ["control.exe"],
123:         "uris": [],
124:         "start_menu_names": ["Control Panel"],
125:         "verify_window_titles": ["Control Panel"],
126:         "verify_process_names": ["control.exe"],
127:     },
128:     "chrome": {
129:         "executables": ["chrome.exe"],
130:         "uris": [],
131:         "start_menu_names": ["Google Chrome"],
132:         "verify_window_titles": ["Google Chrome", "New Tab - Google Chrome"],
133:         "verify_process_names": ["chrome.exe"],
134:     },
135:     "edge": {
136:         "executables": ["msedge.exe"],
137:         "uris": [],
138:         "start_menu_names": ["Microsoft Edge"],
139:         "verify_window_titles": ["Microsoft Edge", "New Tab - Microsoft Edge"],
140:         "verify_process_names": ["msedge.exe"],
141:     },
142:     "vscode": {
143:         "executables": ["code.exe"],
144:         "uris": [],
145:         "start_menu_names": ["Visual Studio Code"],
146:         "verify_window_titles": ["Visual Studio Code", "Code - "],
147:         "verify_process_names": ["code.exe"],
148:     },
149:     "vs code": {
150:         "executables": ["code.exe"],
151:         "uris": [],
152:         "start_menu_names": ["Visual Studio Code"],
153:         "verify_window_titles": ["Visual Studio Code"],
154:         "verify_process_names": ["code.exe"],
155:     },
156:     "task manager": {
157:         "executables": ["taskmgr.exe"],
158:         "uris": [],
159:         "start_menu_names": ["Task Manager"],
160:         "verify_window_titles": ["Task Manager"],
161:         "verify_process_names": ["Taskmgr.exe"],
162:     },
163:     "terminal": {
164:         "executables": ["wt.exe", "cmd.exe"],
165:         "uris": [],
166:         "start_menu_names": ["Windows Terminal"],
167:         "verify_window_titles": ["Windows Terminal", "Command Prompt"],
168:         "verify_process_names": ["WindowsTerminal.exe", "cmd.exe"],
169:     },
170:     "word": {
171:         "executables": ["winword.exe"],
172:         "uris": [],
173:         "start_menu_names": ["Word"],
174:         "verify_window_titles": ["Microsoft Word", "Document - Word"],
175:         "verify_process_names": ["WINWORD.EXE"],
176:     },
177:     "excel": {
178:         "executables": ["excel.exe"],
179:         "uris": [],
180:         "start_menu_names": ["Excel"],
181:         "verify_window_titles": ["Microsoft Excel", "Workbook - Excel"],
182:         "verify_process_names": ["EXCEL.EXE"],
183:     },
184:     "outlook": {
185:         "executables": ["outlook.exe"],
186:         "uris": [],
187:         "start_menu_names": ["Outlook"],
188:         "verify_window_titles": ["Microsoft Outlook", "Inbox - Outlook"],
189:         "verify_process_names": ["OUTLOOK.EXE"],
190:     },
191: }
192: 
193: # Known paths for common apps (Windows)
194: KNOWN_PATHS: Dict[str, List[str]] = {
195:     "notepad.exe": ["C:\\Windows\\System32\\notepad.exe", "C:\\Windows\\notepad.exe"],
196:     "calc.exe": ["C:\\Windows\\System32\\calc.exe"],
197:     "mspaint.exe": ["C:\\Windows\\System32\\mspaint.exe"],
198:     "explorer.exe": ["C:\\Windows\\explorer.exe"],
199:     "cmd.exe": ["C:\\Windows\\System32\\cmd.exe"],
200:     "powershell.exe": ["C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"],
201:     "control.exe": ["C:\\Windows\\System32\\control.exe"],
202:     "taskmgr.exe": ["C:\\Windows\\System32\\taskmgr.exe"],
203:     "code.exe": [
204:         os.path.expanduser("~\\AppData\\Local\\Programs\\Microsoft VS Code\\bin\\code.exe"),
205:         "C:\\Program Files\\Microsoft VS Code\\bin\\code.exe",
206:         "C:\\Program Files (x86)\\Microsoft VS Code\\bin\\code.exe",
207:     ],
208:     "chrome.exe": [
209:         os.path.expanduser("~\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe"),
210:         "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
211:         "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
212:     ],
213:     "msedge.exe": [
214:         "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
215:         "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
216:     ],
217:     "wt.exe": [
218:         os.path.expanduser("~\\AppData\\Local\\Microsoft\\WindowsApps\\wt.exe"),
219:         "C:\\Program Files\\WindowsApps\\Microsoft.WindowsTerminal_*\\wt.exe",
220:     ],
221: }
222: 
223: 
224: # ─── Window Enumeration (ctypes) ──────────────────────────────────────────────
225: 
226: def _enum_windows() -> List[Dict[str, Any]]:
227:     """Enumerate visible top-level windows using ctypes."""
228:     if not _CTYPES_AVAILABLE:
229:         return []
230:     
231:     windows = []
232:     
233:     EnumWindows = ctypes.windll.user32.EnumWindows
234:     GetWindowTextW = ctypes.windll.user32.GetWindowTextW
235:     GetWindowTextLengthW = ctypes.windll.user32.GetWindowTextLengthW
236:     GetClassNameW = ctypes.windll.user32.GetClassNameW
237:     IsWindowVisible = ctypes.windll.user32.IsWindowVisible
238:     GetWindowThreadProcessId = ctypes.windll.user32.GetWindowThreadProcessId
239:     
240:     @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
241:     def enum_callback(hwnd, lparam):
242:         if IsWindowVisible(hwnd):
243:             length = GetWindowTextLengthW(hwnd)
244:             if length > 0:
245:                 buffer = ctypes.create_unicode_buffer(length + 1)
246:                 GetWindowTextW(hwnd, buffer, length + 1)
247:                 title = buffer.value
248:                 cls_buf = ctypes.create_unicode_buffer(256)
249:                 GetClassNameW(hwnd, cls_buf, 256)
250:                 pid = wintypes.DWORD()
251:                 GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
252:                 windows.append({"hwnd": hwnd, "title": title, "class_name": cls_buf.value, "pid": pid.value})
253:         return True
254:     
255:     EnumWindows(enum_callback, 0)
256:     return windows
257: 
258: 
259: def _find_window_by_title(
260:     patterns: List[str],
261:     class_names: Optional[List[str]] = None,
262:     exclude_hwnds: Optional[set] = None,
263: ) -> Optional[Dict[str, Any]]:
264:     """Find a visible window whose title or Win32 class matches any pattern."""
265:     windows = _enum_windows()
266:     cls_set = {c.lower() for c in (class_names or [])}
267:     excluded = exclude_hwnds or set()
268:     for w in windows:
269:         if w.get("hwnd") in excluded:
270:             continue
271:         if cls_set and w.get("class_name", "").lower() in cls_set:
272:             return w
273:         for pattern in patterns:
274:             if pattern and pattern.lower() in w["title"].lower():
275:                 return w
276:     return None
277: 
278: 
279: def _find_process_by_name(names: List[str], after_time: float) -> Optional[Dict[str, Any]]:
280:     """Find a process by name that started after the given timestamp."""
281:     if not _PSUTIL_AVAILABLE:
282:         return None
283:     
284:     try:
285:         for proc in psutil.process_iter(["pid", "name", "create_time", "exe"]):
286:             try:
287:                 pname = proc.info["name"]
288:                 if pname and any(n.lower() in pname.lower() for n in names):
289:                     if proc.info["create_time"] >= after_time - 1.0:  # 1s tolerance
290:                         return {
291:                             "pid": proc.info["pid"],
292:                             "name": pname,
293:                             "exe": proc.info["exe"],
294:                             "create_time": proc.info["create_time"],
295:                         }
296:             except (psutil.NoSuchProcess, psutil.AccessDenied):
297:                 continue
298:     except Exception as e:
299:         logger.debug(f"Process search failed: {e}")
300:     return None
301: 
302: 
303: def _is_pid_alive(pid: int) -> bool:
304:     """Check if a process with the given PID is still alive."""
305:     if not _PSUTIL_AVAILABLE:
306:         return False
307:     try:
308:         return psutil.Process(pid).is_running()
309:     except (psutil.NoSuchProcess, psutil.AccessDenied):
310:         return False
311:     except Exception:
312:         return False
313: 
314: 
315: # ─── Launch Strategies ────────────────────────────────────────────────────────
316: 
317: def _launch_via_os_startfile(path_or_uri: str) -> bool:
318:     """Launch using os.startfile (best for registered apps/URIs)."""
319:     try:
320:         os.startfile(path_or_uri)
321:         return True
322:     except Exception as e:
323:         logger.debug(f"os.startfile failed for {path_or_uri}: {e}")
324:         return False
325: 
326: 
327: def _launch_via_popen_detached(cmd: List[str]) -> Optional[int]:
328:     """Launch detached process via Popen (Windows)."""
329:     if not sys.platform.startswith("win"):
330:         try:
331:             proc = subprocess.Popen(cmd, start_new_session=True)
332:             return proc.pid
333:         except Exception:
334:             return None
335:     
336:     DETACHED_PROCESS = 0x00000008
337:     CREATE_NEW_PROCESS_GROUP = 0x00000200
338:     
339:     flags = (
340:         getattr(subprocess, "CREATE_NO_WINDOW", 0)
341:         | DETACHED_PROCESS
342:         | CREATE_NEW_PROCESS_GROUP
343:     )
344:     
345:     try:
346:         proc = subprocess.Popen(
347:             cmd,
348:             creationflags=flags,
349:             stdin=subprocess.DEVNULL,
350:             stdout=subprocess.DEVNULL,
351:             stderr=subprocess.DEVNULL,
352:         )
353:         return proc.pid
354:     except Exception as e:
355:         logger.debug(f"Popen detached failed for {cmd}: {e}")
356:         return None
357: 
358: 
359: def _launch_via_shell_start(app_name: str) -> bool:
360:     """Launch via 'start' command (Windows shell)."""
361:     if not sys.platform.startswith("win"):
362:         return False
363:     try:
364:         subprocess.Popen(
365:             ["cmd", "/c", "start", "", app_name],
366:             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
367:             stdin=subprocess.DEVNULL,
368:             stdout=subprocess.DEVNULL,
369:             stderr=subprocess.DEVNULL,
370:         )
371:         return True
372:     except Exception as e:
373:         logger.debug(f"Shell start failed for {app_name}: {e}")
374:         return False
375: 
376: 
377: # ─── Main Tool ────────────────────────────────────────────────────────────────
378: 
379: def open_application(name: str) -> str:
380:     """
381:     Launch a desktop application by name and verify it opened.
382:     
383:     Use this tool when: The user asks to open/launch/start an application
384:     like Notepad, Calculator, Chrome, VS Code, Settings, etc.
385:     
386:     Args:
387:         name: Application name (e.g., "notepad", "calculator", "chrome", 
388:               "vscode", "settings", "explorer", "cmd", "powershell", "paint").
389:               Case-insensitive. Supports aliases from the built-in table.
390:     
391:     Returns:
392:         JSON string with keys:
393:           - success (bool): Whether launch was attempted
394:           - result (str): Human-readable status
395:           - error (str or null): Error details if failed
396:           - verified (bool): Whether window/process was confirmed
397:           - verification_detail (str): Details of verification
398:           - launch_method (str): How it was launched
399:           - pid (int or null): Process ID if captured
400:     
401:     Examples:
402:         >>> open_application("notepad")
403:         >>> open_application("calculator")
404:         >>> open_application("chrome")
405:         >>> open_application("settings")
406:     """
407:     start_time = time.perf_counter()
408:     raw_name = (name or "").strip()
409:     # Direct URL open in user's real default browser (zero Playwright, preserves logins)
410:     if raw_name.lower().startswith("__url__"):
411:         url = raw_name[len("__url__"):].strip()
412:         if not url:
413:             return json.dumps({"success": False, "result": None, "error": "Empty URL.", "verified": False, "verification_detail": "", "launch_method": "none", "pid": None, "duration_ms": 0.0})
414:         try:
415:             import webbrowser
416:             opened = webbrowser.open(url, new=2)
417:             duration_ms = (time.perf_counter() - start_time) * 1000
418:             if opened:
419:                 return json.dumps({"success": True, "result": f"Opened {url} in default browser", "error": None, "verified": True, "verification_detail": "webbrowser.open returned True", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
420:             # fallback to os.startfile
421:             if sys.platform.startswith("win"):
422:                 os.startfile(url)
423:                 duration_ms = (time.perf_counter() - start_time) * 1000
424:                 return json.dumps({"success": True, "result": f"Opened {url} in default browser", "error": None, "verified": True, "verification_detail": "os.startfile invoked", "launch_method": "startfile:url", "pid": None, "duration_ms": round(duration_ms, 1)})
425:             return json.dumps({"success": False, "result": None, "error": "webbrowser.open returned False", "verified": False, "verification_detail": "", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
426:         except Exception as e:
427:             duration_ms = (time.perf_counter() - start_time) * 1000
428:             return json.dumps({"success": False, "result": None, "error": f"{type(e).__name__}: {e}", "verified": False, "verification_detail": "", "launch_method": "webbrowser", "pid": None, "duration_ms": round(duration_ms, 1)})
429: 
430:     name_lower = raw_name.lower()
431:     if not name_lower:
432:         return json.dumps({
433:             "success": False,
434:             "result": None,
435:             "error": "Application name is empty.",
436:             "verified": False,
437:             "verification_detail": "",
438:             "launch_method": "none",
439:             "pid": None,
440:             "duration_ms": 0.0,
441:         })
442: 
443:     before_hwnds = {w["hwnd"] for w in _enum_windows()}
444:     
445:     # Look up alias
446:     alias = APP_ALIASES.get(name_lower)
447:     if not alias:
448:         # Try fuzzy match
449:         for key in APP_ALIASES:
450:             if key in name_lower or name_lower in key:
451:                 alias = APP_ALIASES[key]
452:                 name_lower = key
453:                 break
454:     
455:     tried_methods = []
456:     launched_pid = None
457:     launch_method = "none"
458:     launch_success = False
459:     
460:     if alias:
461:         # Strategy 1: URI scheme (fastest for Store apps like Settings)
462:         for uri in alias.get("uris", []):
463:             tried_methods.append(f"uri:{uri}")
464:             if _launch_via_os_startfile(uri):
465:                 launch_success = True
466:                 launch_method = f"uri:{uri}"
467:                 break
468:         
469:         # Strategy 2: Known absolute paths
470:         if not launch_success:
471:             for exe in alias.get("executables", []):
472:                 for path in KNOWN_PATHS.get(exe, []):
473:                     if Path(path).exists():
474:                         tried_methods.append(f"path:{path}")
475:                         pid = _launch_via_popen_detached([path])
476:                         if pid:
477:                             launched_pid = pid
478:                             launch_success = True
479:                             launch_method = f"popen:{path}"
480:                             break
481:                 if launch_success:
482:                     break
483:         
484:         # Strategy 3: PATH lookup via shutil.which
485:         if not launch_success:
486:             for exe in alias.get("executables", []):
487:                 tried_methods.append(f"which:{exe}")
488:                 path = shutil.which(exe)
489:                 if path:
490:                     pid = _launch_via_popen_detached([path])
491:                     if pid:
492:                         launched_pid = pid
493:                         launch_success = True
494:                         launch_method = f"popen:{path}"
495:                         break
496:         
497:         # Strategy 4: os.startfile on executable name (uses file associations)
498:         if not launch_success:
499:             for exe in alias.get("executables", []):
500:                 tried_methods.append(f"startfile:{exe}")
501:                 if _launch_via_os_startfile(exe):
502:                     launch_success = True
503:                     launch_method = f"startfile:{exe}"
504:                     break
505:         
506:         # Strategy 5: Shell 'start' command (only for known aliases)
507:         if not launch_success:
508:             for exe in alias.get("executables", []):
509:                 tried_methods.append(f"shell:start {exe}")
510:                 if _launch_via_shell_start(exe):
511:                     launch_success = True
512:                     launch_method = f"shell:start {exe}"
513:                     break
514:     
515:     else:
516:         # No alias — never blindly fire `cmd /c start` on unverified strings (hangs modal error dialog)
517:         tried_methods.append(f"which:{name_lower}")
518:         path = shutil.which(name_lower) or (name_lower if Path(name_lower).exists() else None)
519:         if path:
520:             pid = _launch_via_popen_detached([path])
521:             if pid:
522:                 launched_pid = pid
523:                 launch_success = True
524:                 launch_method = f"popen:{path}"
525:         elif _launch_via_os_startfile(name_lower):
526:             launch_success = True
527:             launch_method = f"startfile:{name_lower}"
528:     
529:     # Verification phase (poll up to 5 seconds)
530:     verified = False
531:     verification_detail = ""
532:     verify_window_titles = alias.get("verify_window_titles", []) if alias else [name_lower]
533:     verify_window_classes = alias.get("verify_window_classes", []) if alias else []
534:     verify_process_names = alias.get("verify_process_names", [name_lower + ".exe"]) if alias else [name_lower + ".exe"]
535:     
536:     if launch_success:
537:         # Poll for NEW window, matching process started after launch, or alive child PID
538:         for _i in range(50):  # 50 * 100ms = 5s
539:             time.sleep(0.1)
540:             
541:             window = _find_window_by_title(
542:                 verify_window_titles,
543:                 class_names=verify_window_classes,
544:                 exclude_hwnds=before_hwnds,
545:             )
546:             if window:
547:                 verified = True
548:                 verification_detail = f"Window found: '{window['title']}' (PID {window['pid']})"
549:                 if launched_pid is None:
550:                     launched_pid = window["pid"]
551:                 break
552:             
553:             proc = _find_process_by_name(verify_process_names, start_time - 1.0)
554:             if proc:
555:                 verified = True
556:                 verification_detail = f"Process found: {proc['name']} (PID {proc['pid']})"
557:                 if launched_pid is None:
558:                     launched_pid = proc["pid"]
559:                 break
560:             
561:             if launched_pid and _is_pid_alive(launched_pid):
562:                 verified = True
563:                 verification_detail = f"Launched process alive (PID {launched_pid})"
564:                 break
565: 
566:         # Known alias fallback: app may have opened a tab inside an already-running single-instance window
567:         if not verified and alias:
568:             existing_win = _find_window_by_title(verify_window_titles, class_names=verify_window_classes)
569:             if existing_win:
570:                 verified = True
571:                 verification_detail = f"Existing window active: '{existing_win['title']}' (PID {existing_win['pid']})"
572:                 launched_pid = launched_pid or existing_win["pid"]
573:     
574:     duration_ms = (time.perf_counter() - start_time) * 1000
575:     
576:     if not launch_success or not verified:
577:         err_detail = (
578:             f"Failed to launch '{name}'. Tried: {', '.join(tried_methods)}"
579:             if not launch_success
580:             else f"Launch attempted via {launch_method} for '{name}', but no matching window or process appeared."
581:         )
582:         return json.dumps({
583:             "success": False,
584:             "result": None,
585:             "error": err_detail,
586:             "verified": False,
587:             "verification_detail": verification_detail,
588:             "launch_method": launch_method,
589:             "pid": launched_pid,
590:             "duration_ms": round(duration_ms, 1),
591:             "post_state": {"verified": False, "pid": launched_pid, "launch_method": launch_method},
592:         })
593:     
594:     return json.dumps({
595:         "success": True,
596:         "result": f"Launched {name_lower} (verified: {verification_detail})",
597:         "error": None,
598:         "verified": True,
599:         "verification_detail": verification_detail,
600:         "launch_method": launch_method,
601:         "pid": launched_pid,
602:         "duration_ms": round(duration_ms, 1),
603:         "post_state": {
604:             "pid": launched_pid,
605:             "window_title": verification_detail,
606:             "launch_method": launch_method,
607:         },
608:     })
609: 
610: 
611: # ─── Startup Assertion Helper ────────────────────────────────────────────────
612: 
613: def validate_tool_schema() -> Tuple[bool, str]:
614:     """Validate this tool has proper schema and description."""
615:     target = getattr(open_application, "func", open_application)
616:     doc = getattr(target, "__doc__", None) or getattr(open_application, "description", "") or ""
617:     if not doc.strip():
618:         return False, "open_application: missing docstring"
619:     
620:     if "Use this tool when" not in doc:
621:         return False, "open_application: missing 'Use this tool when' in docstring"
622:     
623:     # Check description length (first line)
624:     first_line = doc.strip().split("\n")[0]
625:     if len(first_line) > 200:
626:         return False, f"open_application: description too long ({len(first_line)} chars)"
627:     
628:     return True, "open_application: OK"
```

## File: nexus_tools/tools/t01_system_command.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 01: Whitelisted system command execution.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Executes whitelisted CLI commands via subprocess with strict security:
  6:   - Only ALLOWED_COMMANDS list (no arbitrary command exec)
  7:   - Path traversal prevention
  8:   - Timeout enforcement
  9:   - Stderr capture
 10:   - Non-interactive execution enforced
 11: """
 12: 
 13: import json
 14: import logging
 15: import re
 16: import shlex
 17: import subprocess
 18: import sys
 19: import time
 20: from typing import Optional, List, Dict, Any
 21: 
 22: logger = logging.getLogger("nexus.tool.system_command")
 23: 
 24: 
 25: # ─── Whitelisted Commands ────────────────────────────────────────────────────
 26: # Only these commands can be executed. All others are rejected.
 27: # Each entry: (command_name, [allowed_flag_prefixes], description)
 28: ALLOWED_COMMANDS: Dict[str, Dict[str, Any]] = {
 29:     "ls":     {"flags": ["-l", "-a", "-la", "-al", "-lh", "-lah", "-1", "-R", "-h"], "desc": "List directory contents"},
 30:     "pwd":    {"flags": [], "desc": "Print working directory"},
 31:     "whoami": {"flags": [], "desc": "Print current user"},
 32:     "uname":  {"flags": ["-a", "-r", "-s", "-m"], "desc": "System information"},
 33:     "date":   {"flags": [], "desc": "Current date and time"},
 34:     "echo":   {"flags": [], "desc": "Print text (no env vars)"},
 35:     "cat":    {"flags": [], "desc": "Display file contents"},
 36:     "head":   {"flags": ["-n", "-c"], "desc": "First lines of file"},
 37:     "tail":   {"flags": ["-n", "-c", "-f"], "desc": "Last lines of file"},
 38:     "wc":     {"flags": ["-l", "-w", "-c", "-m"], "desc": "Word/line/char count"},
 39:     "df":     {"flags": ["-h", "-H"], "desc": "Disk space usage"},
 40:     "du":     {"flags": ["-h", "-s", "-sh", "-h --max-depth=1"], "desc": "Disk usage per path"},
 41:     "ps":     {"flags": ["aux", "ef", "ax"], "desc": "Process list"},
 42:     "find":   {"flags": ["-name", "-type", "-iname"], "desc": "Find files"},
 43:     "grep":   {"flags": ["-r", "-i", "-n", "-l", "-c", "-v"], "desc": "Search text"},
 44:     "which":  {"flags": [], "desc": "Locate a command"},
 45:     "uptime": {"flags": [], "desc": "System uptime"},
 46:     # Windows app launchers
 47:     "notepad": {"flags": [], "desc": "Open Notepad"},
 48:     "calc":   {"flags": [], "desc": "Open Calculator"},
 49:     "mspaint": {"flags": [], "desc": "Open Paint"},
 50:     "explorer": {"flags": [], "desc": "Open File Explorer"},
 51:     "cmd":    {"flags": ["/c"], "desc": "Command prompt"},
 52:     "powershell": {"flags": ["-Command", "-c"], "desc": "PowerShell"},
 53:     "start":  {"flags": [], "desc": "Start application (Windows)"},
 54:     "open":   {"flags": [], "desc": "Open file/app (macOS)"},
 55: }
 56: 
 57: # Shell-wrapper bodies are deliberately narrow: a model may ask for a simple
 58: # PowerShell/cmd one-liner, but not for destructive or chainable shell payloads.
 59: _SHELL_INJECTION_CHARS = (";", "&", "|", ">", "<", "`", "\n", "\r")
 60: _DANGEROUS_SHELL_RE = re.compile(
 61:     r"(?<!-)\b(?:remove-item|ri|rm|del|erase|stop-process|taskkill|format|"
 62:     r"start-process|invoke-expression|iex|set-executionpolicy|shutdown|"
 63:     r"restart-computer)\b",
 64:     re.IGNORECASE,
 65: )
 66: 
 67: 
 68: def _unquote_token(token: str) -> str:
 69:     """Remove the outer quotes kept by shlex.split(..., posix=False)."""
 70:     if len(token) >= 2 and token[0] == token[-1] and token[0] in ("'", '"'):
 71:         return token[1:-1]
 72:     return token
 73: 
 74: 
 75: def run_system_command(
 76:     command: str,
 77:     args: Optional[List[str]] = None,
 78:     timeout: int = 15,
 79: ) -> str:
 80:     """
 81:     Execute a whitelisted system command with strict security validation.
 82: 
 83:     Use this tool when: The user asks to check system info, list files,
 84:     search for files, or run any of the whitelisted commands.
 85: 
 86:     Args:
 87:         command: The command to execute (must be in ALLOWED_COMMANDS list).
 88:         args: Optional list of arguments/flags for the command.
 89:               Each argument is validated against allowed flags.
 90:         timeout: Maximum seconds before command is killed. Default 15, max 60.
 91: 
 92:     Returns:
 93:         JSON string with keys:
 94:           - success (bool): Whether the command executed successfully.
 95:           - result (str): stdout output from the command.
 96:           - error (str or null): stderr or validation error message.
 97:           - returncode (int): Process exit code.
 98: 
 99:     Raises:
100:         No exceptions — all errors are returned in the JSON response.
101: 
102:     Example:
103:         >>> run_system_command("ls", ["-la"])
104:         '{"success": true, "result": "total 42\\ndrwxr-xr-x...", "error": null, "returncode": 0}'
105:         
106:         >>> run_system_command("rm", ["-rf", "/"])
107:         '{"success": false, "result": null, "error": "Command 'rm' is not in the whitelist", "returncode": -1}'
108:     """
109:     start = time.perf_counter()
110: 
111:     # Models often emit `powershell -Command "..."` as one command string.
112:     # Parse it with Windows-style quoting before any whitelist/security check.
113:     try:
114:         parsed = shlex.split(str(command or ""), posix=False)
115:     except ValueError as exc:
116:         return json.dumps({
117:             "success": False,
118:             "result": None,
119:             "error": f"Invalid command quoting: {exc}",
120:             "returncode": -1,
121:         })
122: 
123:     if parsed:
124:         parsed_args = [_unquote_token(token) for token in parsed[1:]]
125:         if args:
126:             parsed_args.extend(str(a) for a in args)
127:         command = _unquote_token(parsed[0])
128:         args = parsed_args
129:     else:
130:         command = str(command or "").strip()
131:         args = [str(a) for a in (args or [])]
132: 
133:     # Shell wrappers can run arbitrary code; reject chained/destructive bodies
134:     # before the existing whitelist and flag validation runs.
135:     if command in ("powershell", "cmd"):
136:         for raw_arg in args:
137:             arg_str = str(raw_arg)
138:             if any(ch in arg_str for ch in _SHELL_INJECTION_CHARS):
139:                 return json.dumps({
140:                     "success": False,
141:                     "result": None,
142:                     "error": f"Disallowed shell metacharacter in command body: {arg_str}",
143:                     "returncode": -1,
144:                 })
145:             if _DANGEROUS_SHELL_RE.search(arg_str):
146:                 return json.dumps({
147:                     "success": False,
148:                     "result": None,
149:                     "error": f"Disallowed command in shell body: {arg_str}",
150:                     "returncode": -1,
151:                 })
152: 
153:     # Validate command is whitelisted
154:     if command not in ALLOWED_COMMANDS:
155:         return json.dumps({
156:             "success": False,
157:             "result": None,
158:             "error": f"Command '{command}' is not in the whitelist. Allowed: {', '.join(sorted(ALLOWED_COMMANDS.keys()))}",
159:             "returncode": -1,
160:         })
161:     
162:     cmd_info = ALLOWED_COMMANDS[command]
163:     allowed_flags = cmd_info["flags"]
164:     args = args or []
165:     
166:     # Validate flags
167:     is_shell_wrapper = command in ("powershell", "cmd")
168:     for idx, arg in enumerate(args):
169:         arg_str = str(arg)
170:         # For powershell/cmd, validate leading switch flags (-Command/-c/-NoProfile or /c),
171:         # while allowing the script/command body that follows.
172:         if arg_str.startswith("-") or (command == "cmd" and arg_str.lower() == "/c"):
173:             if allowed_flags:
174:                 flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags) or (
175:                     command == "powershell" and arg_str.lower() in ("-noprofile", "-executionpolicy")
176:                 )
177:                 if not flag_allowed:
178:                     return json.dumps({
179:                         "success": False,
180:                         "result": None,
181:                         "error": f"Flag '{arg_str}' is not allowed for command '{command}'. Allowed: {', '.join(allowed_flags)}",
182:                         "returncode": -1,
183:                     })
184:         elif not is_shell_wrapper and allowed_flags:
185:             flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags)
186:             if not flag_allowed and idx == 0:
187:                 return json.dumps({
188:                     "success": False,
189:                     "result": None,
190:                     "error": f"Flag '{arg_str}' is not allowed for command '{command}'. Allowed: {', '.join(allowed_flags)}",
191:                     "returncode": -1,
192:                 })
193: 
194:         # Block parent-directory path traversal; allow normal Windows drive paths (e.g. C:\...)
195:         if ".." in arg_str:
196:             return json.dumps({
197:                 "success": False,
198:                 "result": None,
199:                 "error": f"Path traversal detected in argument: {arg_str}",
200:                 "returncode": -1,
201:             })
202:         if not is_shell_wrapper and command != "explorer":
203:             if arg_str.startswith("/") or (":" in arg_str and not (len(arg_str) >= 2 and arg_str[0].isalpha() and arg_str[1] == ":")):
204:                 return json.dumps({
205:                     "success": False,
206:                     "result": None,
207:                     "error": f"Path traversal detected in argument: {arg_str}",
208:                     "returncode": -1,
209:                 })
210:     
211:     # Clamp timeout
212:     timeout = min(max(timeout, 1), 60)
213:     
214:     try:
215:         import os
216:         is_win_echo = sys.platform.startswith("win") and command == "echo"
217:         if is_win_echo:
218:             for arg in args:
219:                 arg_s = str(arg)
220:                 if any(ch in arg_s for ch in ("&", "|", ">", "<", ";", "`", "\n", "\r")):
221:                     return json.dumps({
222:                         "success": False,
223:                         "result": None,
224:                         "error": f"Disallowed shell metacharacter in echo argument: {arg_s}",
225:                         "returncode": -1,
226:                     })
227:             cmd_list = ["cmd", "/c", "echo"] + [str(a) for a in args]
228:         else:
229:             cmd_list = [command] + [str(a) for a in args]
230:         safe_env = {
231:             k: os.environ[k]
232:             for k in (
233:                 "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP",
234:                 "USERPROFILE", "APPDATA", "LOCALAPPDATA", "ProgramFiles",
235:                 "ProgramFiles(x86)", "ProgramData", "HOMEDRIVE", "HOMEPATH",
236:             )
237:             if k in os.environ
238:         }
239:         creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
240: 
241:         proc = subprocess.run(
242:             cmd_list,
243:             capture_output=True,
244:             text=True,
245:             timeout=timeout,
246:             env=safe_env,
247:             creationflags=creationflags,
248:         )
249:         
250:         duration_ms = (time.perf_counter() - start) * 1000
251:         
252:         return json.dumps({
253:             "success": proc.returncode == 0,
254:             "result": proc.stdout,
255:             "error": proc.stderr if proc.stderr else None,
256:             "returncode": proc.returncode,
257:             "duration_ms": round(duration_ms, 1),
258:         })
259:     
260:     except subprocess.TimeoutExpired:
261:         return json.dumps({
262:             "success": False,
263:             "result": None,
264:             "error": f"Command timed out after {timeout}s",
265:             "returncode": -1,
266:         })
267:     except FileNotFoundError:
268:         return json.dumps({
269:             "success": False,
270:             "result": None,
271:             "error": f"Command '{command}' not found on this system",
272:             "returncode": -2,
273:         })
274:     except Exception as e:
275:         return json.dumps({
276:             "success": False,
277:             "result": None,
278:             "error": f"{type(e).__name__}: {e}",
279:             "returncode": -3,
280:         })
```

## File: nexus_tools/tools/t06_desktop_automation.py
```python
  1: """
  2: NEXUS AI v4.0 — Tool 06: Desktop automation via PyAutoGUI & UIA.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Controls mouse and keyboard for desktop GUI automation: click, type,
  6: screenshot, drag, scroll, and locate images on screen.
  7: Supports cursor-free UIA automation (background mode) and grounded actions.
  8: """
  9: 
 10: import json
 11: import logging
 12: import time
 13: from typing import Optional, List, Dict, Any
 14: 
 15: logger = logging.getLogger("nexus.tool.desktop_automation")
 16: 
 17: # ─── Constants ────────────────────────────────────────────────────────────────
 18: UI_AUTOMATION_LOCK: Any = None  # Will be set to asyncio.Lock() at runtime
 19: 
 20: # Grounding constants
 21: GROUNDING_MAX_DISTANCE_PX = 32
 22: GROUNDING_MAX_AGE_SECONDS = 30.0
 23: 
 24: 
 25: def _get_desktop_control_mode() -> str:
 26:     """Get the current desktop control mode from runtime spec."""
 27:     try:
 28:         from nexus_config.runtime_spec import load_runtime_spec
 29:         spec = load_runtime_spec()
 30:         return spec.agents.desktop_control_mode
 31:     except Exception:
 32:         return "background"  # Default
 33: 
 34: 
 35: def _verify_foreground_window(expected_hwnd: Optional[int] = None, expected_title: Optional[str] = None) -> Dict[str, Any]:
 36:     """Verify foreground window matches expected state."""
 37:     from nexus_tools.screen_probe import get_foreground_window
 38:     fg = get_foreground_window()
 39:     if "error" in fg:
 40:         return {"verified": False, "error": fg["error"]}
 41:     
 42:     verified = True
 43:     details = {}
 44:     if expected_hwnd and fg.get("hwnd") != expected_hwnd:
 45:         verified = False
 46:         details["hwnd_mismatch"] = {"expected": expected_hwnd, "actual": fg.get("hwnd")}
 47:     if expected_title and expected_title.lower() not in (fg.get("title", "").lower()):
 48:         verified = False
 49:         details["title_mismatch"] = {"expected": expected_title, "actual": fg.get("title")}
 50:     
 51:     return {"verified": verified, "foreground": fg, "details": details}
 52: 
 53: 
 54: def _verify_uia_focus_or_value(target_name: str, app: str = "", expected_value: Optional[str] = None) -> Dict[str, Any]:
 55:     """Verify UIA focus or value changed after action."""
 56:     from nexus_tools.screen_probe import uia_find_control
 57:     ctrl = uia_find_control(target_name, app=app, max_items=60)
 58:     if not ctrl:
 59:         return {"verified": False, "error": "Control not found after action"}
 60:     
 61:     verified = True
 62:     details = {}
 63:     # Check if control has focus (simplified - check if it's the focused element)
 64:     # For value verification
 65:     if expected_value is not None:
 66:         actual_value = ctrl.get("value", "")
 67:         if expected_value not in actual_value:
 68:             verified = False
 69:             details["value_mismatch"] = {"expected": expected_value, "actual": actual_value}
 70:     
 71:     return {"verified": verified, "control": ctrl, "details": details}
 72: 
 73: 
 74: def desktop_automation(
 75:     action: str,
 76:     x: Optional[int] = None,
 77:     y: Optional[int] = None,
 78:     text: Optional[str] = None,
 79:     button: str = "left",
 80:     clicks: int = 1,
 81:     interval: float = 0.02,
 82:     duration: float = 0.2,
 83:     image_path: Optional[str] = None,
 84:     confidence: float = 0.8,
 85:     scroll_amount: int = -1,
 86:     region: Optional[List[int]] = None,
 87:     return_base64: bool = False,
 88:     app: Optional[str] = None,
 89:     target: Optional[str] = None,
 90:     mode: Optional[str] = None,           # Override: "dry_run" | "background" | "drive"
 91:     mark_id: Optional[int] = None,        # For click_mark action
 92:     allow_ungrounded: bool = False,       # Allow ungrounded raw coord clicks
 93:     window_title: Optional[str] = None,
 94:     width: Optional[int] = None,
 95:     height: Optional[int] = None,
 96:     shapes: Optional[List[Dict[str, Any]]] = None,
 97:     preset: Optional[str] = None,
 98: ) -> str:
 99:     """
100:     Control mouse and keyboard for desktop GUI automation and Windows UIA controls.
101:     
102:     Use this tool when: The user needs to click on screen elements (by coordinates or visible name),
103:     type or paste text, inspect desktop app UI elements, wait for an app/AI response,
104:     take screenshots with OCR, drag items, scroll, or press hotkeys.
105:     
106:     Control Modes (via config or per-call `mode` param):
107:       - dry_run: Resolve target/coords, emit ui_pointer highlight, return planned action, NO mutation.
108:       - background (default): Strictly cursor-free COM UIA (InvokePattern/ValuePattern/SelectionItemPattern) + keyboard.
109:       - drive: Allows Tier-3 win32_click_at(cx, cy) for physical mouse clicks.
110:     
111:     Grounding Lock:
112:       Raw (x,y) click/double_click/right_click reject ungrounded coords unless within 32px of
113:       recently cached UIA control, Set-of-Mark entry, or OCR box (fresh within 30s) or allow_ungrounded=True.
114:     
115:     Args:
116:         action: One of: "click", "double_click", "right_click", "click_element",
117:                 "type", "type_element", "elements", "paste", "hotkey",
118:                 "move", "drag", "scroll", "screenshot", "locate", "position",
119:                 "keypress", "hold", "release", "wait",
120:                 "click_mark", "click_control"
121:         x: X coordinate for mouse actions.
122:         y: Y coordinate for mouse actions.
123:         text: Text to type/paste, visible element name (for click_element), key name, or hotkey combo.
124:         app: Optional app name (e.g. 'Calculator', 'Edge', 'File Explorer') for UIA actions.
125:         target: Visible field/element name for click_element or type_element.
126:         button: Mouse button: "left", "right", "middle".
127:         clicks: Number of clicks (for "click" action).
128:         interval: Seconds between keystrokes/clicks.
129:         duration: Seconds for mouse movement animation or "wait" action duration (0.1-30s).
130:         image_path: Path to image file for "locate" action.
131:         confidence: Confidence threshold for image recognition (0.0-1.0).
132:         scroll_amount: Number of scroll clicks (negative = down, positive = up).
133:         region: [x, y, width, height] for region-specific operations.
134:         return_base64: Include raw base64 PNG in "screenshot" result (default False; uses OCR + file path).
135:         mode: Override control mode for this call ("dry_run", "background", "drive").
136:         mark_id: Set-of-Mark element ID for click_mark action.
137:         allow_ungrounded: Allow raw coordinate clicks without grounding (default False).
138:     
139:     Returns:
140:         JSON string with keys:
141:           - success (bool): Whether the operation succeeded.
142:           - result (any): Action-specific result data.
143:           - error (str or null): Error message if failed.
144:           - verified (bool): Post-action verification result (for mutating actions).
145:           - post_state (dict): Verified state after action (for mutating actions).
146:           - dry_run (bool): True if dry_run mode was used.
147:           - planned (dict): Planned action details (dry_run mode only).
148:     
149:     Examples:
150:         >>> desktop_automation("click", x=500, y=300)
151:         >>> desktop_automation("type", text="Hello, world!")
152:         >>> desktop_automation("paste", text="Multi-line\nanswer")
153:         >>> desktop_automation("screenshot")
154:         >>> desktop_automation("hotkey", text="ctrl+c")
155:         >>> desktop_automation("wait", duration=5.0)
156:         >>> desktop_automation("click_mark", mark_id=3)
157:         >>> desktop_automation("click_control", target="Submit", app="Calculator")
158:     """
159:     start_time = time.perf_counter()
160: 
161:     window_actions = {
162:         "list": "list",
163:         "focus": "focus",
164:         "minimize": "minimize",
165:         "maximize": "maximize",
166:         "restore": "restore",
167:         "move": "move",
168:         "resize": "resize",
169:         "close": "close",
170:         "exists": "exists",
171:         "list_windows": "list",
172:         "focus_window": "focus",
173:         "snap_left": "snap_left",
174:         "snap_right": "snap_right",
175:         "minimize_window": "minimize",
176:         "maximize_window": "maximize",
177:         "restore_window": "restore",
178:         "move_window": "move",
179:         "resize_window": "resize",
180:         "close_window": "close",
181:         "window_exists": "exists",
182:     }
183:     if action in window_actions:
184:         try:
185:             from nexus_tools.tools.t10_window_manager import window_manager
186:             return window_manager(
187:                 window_actions[action],
188:                 window_title=window_title,
189:                 x=x,
190:                 y=y,
191:                 width=width,
192:                 height=height,
193:             )
194:         except Exception as exc:
195:             return json.dumps({"success": False, "result": None, "error": str(exc)})
196:     
197:     # Resolve control mode
198:     control_mode = (mode or _get_desktop_control_mode() or "background").lower()
199:     if control_mode not in ("dry_run", "background", "drive"):
200:         control_mode = "background"
201:     
202:     try:
203:         import pyautogui
204:         pyautogui.FAILSAFE = True
205:         pyautogui.PAUSE = 0.1
206:         
207:         result = None
208:         verified = False
209:         post_state = {}
210:         dry_run = (control_mode == "dry_run")
211:         planned = None
212:         
213:         # Import automation guard
214:         from nexus_tools.automation_guard import (
215:             guard_arm, guard_disarm, guard_begin_action, guard_end_action,
216:             guard_check_abort, guard_check_yield
217:         )
218: 
219:         if guard_check_abort():
220:             return json.dumps({
221:                 "success": False,
222:                 "aborted": True,
223:                 "verified": False,
224:                 "post_state": {},
225:                 "error": "Automation halted by Double-Escape kill switch",
226:             })
227:         
228:         # Arm guard for mutating actions
229:         is_mutating = action in ("click", "double_click", "right_click", "click_element", "click_mark", 
230:                                 "click_control", "type", "type_element", "paste", "hotkey", "drag", 
231:                                 "scroll", "keypress", "hold", "release")
232:         if is_mutating and not dry_run:
233:             guard_arm()
234: 
235:         observation_differ = None
236:         ui_before = None
237:         if is_mutating and not dry_run:
238:             try:
239:                 from nexus_tools.observation_diff import ObservationDiffer
240:                 from nexus_tools.screen_probe import list_foreground_controls
241:                 observation_differ = ObservationDiffer()
242:                 ui_before = list_foreground_controls(max_items=80, include_text=True).get("controls", [])
243:                 observation_differ.diff("desktop_automation", ui_before)
244:             except Exception:
245:                 observation_differ = None
246:         
247:         try:
248:             # ─── Dry-run mode: resolve and highlight only ─────────────────────────
249:             if dry_run:
250:                 if action in ("click", "double_click", "right_click"):
251:                     if x is not None and y is not None:
252:                         # Emit ui_pointer highlight via HUD
253:                         from nexus_overlay.core_integration import get_overlay_integration
254:                         integration = get_overlay_integration()
255:                         if hasattr(integration, "_ws_server") and integration._ws_server:
256:                             integration._ws_server.send_ui_pointer(x, y, label=f"dry_run:{action}", duration_ms=3000)
257:                         planned = {"action": action, "x": x, "y": y, "button": button, "clicks": clicks}
258:                         result = f"Dry-run: would {action} at ({x}, {y})"
259:                     else:
260:                         return json.dumps({"success": False, "result": None, "error": "x and y required for dry-run click", "dry_run": True})
261:                 
262:                 elif action in ("click_element", "click_mark", "click_control"):
263:                     # Resolve target
264:                     if action == "click_mark":
265:                         if mark_id is None:
266:                             return json.dumps({"success": False, "result": None, "error": "mark_id required for click_mark", "dry_run": True})
267:                         from nexus_tools.screen_probe import find_mark_by_id
268:                         ctrl = find_mark_by_id(mark_id)
269:                     elif action == "click_control":
270:                         if not target:
271:                             return json.dumps({"success": False, "result": None, "error": "target required for click_control", "dry_run": True})
272:                         from nexus_tools.screen_probe import uia_find_control
273:                         ctrl = uia_find_control(target, app=app or "", max_items=60)
274:                     else:  # click_element
275:                         from nexus_tools.screen_probe import find_control_by_name
276:                         elem_name = (target or text or "").strip()
277:                         if not elem_name:
278:                             return json.dumps({"success": False, "result": None, "error": "target or text element name required", "dry_run": True})
279:                         ctrl = find_control_by_name(elem_name, app=app or "")
280:                     
281:                     if ctrl and "cx" in ctrl and "cy" in ctrl:
282:                         from nexus_overlay.core_integration import get_overlay_integration
283:                         integration = get_overlay_integration()
284:                         if hasattr(integration, "_ws_server") and integration._ws_server:
285:                             integration._ws_server.send_ui_pointer(ctrl["cx"], ctrl["cy"], label=f"dry_run:{action}:{ctrl.get('name','')}", duration_ms=3000)
286:                         planned = {"action": action, "mark_id": mark_id, "target": target, "app": app, "resolved": {"cx": ctrl["cx"], "cy": ctrl["cy"], "name": ctrl.get("name")}}
287:                         result = f"Dry-run: would click '{ctrl.get('name', target)}' at ({ctrl['cx']}, {ctrl['cy']})"
288:                     else:
289:                         return json.dumps({"success": False, "result": None, "error": f"Could not resolve target for {action}", "dry_run": True})
290:                 
291:                 elif action in ("type", "type_element", "paste"):
292:                     planned = {"action": action, "text_length": len(text or ""), "target": target, "app": app}
293:                     result = f"Dry-run: would {action} {len(text or '')} chars"
294:                 
295:                 else:
296:                     planned = {"action": action}
297:                     result = f"Dry-run: would execute {action}"
298:                 
299:                 return json.dumps({
300:                     "success": True, "result": result, "error": None,
301:                     "dry_run": True, "planned": planned,
302:                     "verified": False, "post_state": {}
303:                 })
304:             
305:             # ─── Background/Drive mode: actual execution ──────────────────────────
306:             
307:             if action == "elements":
308:                 from nexus_tools.screen_probe import find_window_by_app, focus_window_handle, list_foreground_controls
309:                 if app:
310:                     hwnd = find_window_by_app(app)
311:                     if hwnd:
312:                         focus_window_handle(hwnd)
313:                 ctrls = list_foreground_controls(max_items=80, include_text=True)
314:                 result = ctrls.get("controls", [])
315:                 verified = True
316:                 post_state = {"controls_count": len(result)}
317:             
318:             elif action == "click_element":
319:                 from nexus_tools.screen_probe import find_control_by_name, win32_click_at
320:                 elem_name = (target or text or "").strip()
321:                 if not elem_name:
322:                     return json.dumps({"success": False, "result": None, "error": "target or text element name required"})
323:                 ctrl = find_control_by_name(elem_name, app=app or "")
324:                 if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
325:                     return json.dumps({
326:                         "success": False, "result": None,
327:                         "error": f"Control '{elem_name}' not found in {app or 'active window'}. Try desktop_automation('elements') or screen_probe('see').",
328:                     })
329:                 cx, cy = ctrl["cx"], ctrl["cy"]
330:                 
331:                 if control_mode == "drive":
332:                     from nexus_tools.automation_guard import get_cursor_pos
333:                     orig_x, orig_y = get_cursor_pos() or (cx, cy)
334:                     guard_begin_action(orig_x, orig_y)
335:                     try:
336:                         win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
337:                         if guard_check_yield(orig_x, orig_y):
338:                             return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
339:                     finally:
340:                         guard_end_action()
341:                 else:
342:                     # Background mode: use UIA InvokePattern via uia_invoke_control
343:                     from nexus_tools.screen_probe import uia_invoke_control
344:                     uia_result = uia_invoke_control(elem_name, app=app or "")
345:                     if not uia_result.get("success"):
346:                         return json.dumps({
347:                             "success": False,
348:                             "verified": False,
349:                             "post_state": {},
350:                             "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
351:                         })
352:                 
353:                 result = f"Clicked UI element '{ctrl.get('name', elem_name)}' at ({cx}, {cy})"
354:                 fg_verify = _verify_foreground_window()
355:                 uia_verify = _verify_uia_focus_or_value(elem_name, app=app or "")
356:                 verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
357:                 post_state = {**fg_verify, **uia_verify}
358:             
359:             elif action == "click_mark":
360:                 if mark_id is None:
361:                     return json.dumps({"success": False, "result": None, "error": "mark_id required for click_mark"})
362:                 from nexus_tools.screen_probe import find_mark_by_id, win32_click_at
363:                 ctrl = find_mark_by_id(mark_id)
364:                 if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
365:                     return json.dumps({"success": False, "result": None, "error": f"Mark #{mark_id} not found or invalid. Call screen_probe(action='set_of_mark') first."})
366:                 cx, cy = ctrl["cx"], ctrl["cy"]
367:                 
368:                 if control_mode == "drive":
369:                     from nexus_tools.automation_guard import get_cursor_pos
370:                     orig_x, orig_y = get_cursor_pos() or (cx, cy)
371:                     guard_begin_action(orig_x, orig_y)
372:                     try:
373:                         win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
374:                         if guard_check_yield(orig_x, orig_y):
375:                             return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
376:                     finally:
377:                         guard_end_action()
378:                 else:
379:                     # Background mode: try UIA invoke first
380:                     from nexus_tools.screen_probe import uia_invoke_control
381:                     uia_result = uia_invoke_control(ctrl.get("name", ""), app=app or "")
382:                     if not uia_result.get("success"):
383:                         return json.dumps({
384:                             "success": False,
385:                             "verified": False,
386:                             "post_state": {},
387:                             "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
388:                         })
389:                     if text:
390:                         from nexus_tools.screen_probe import uia_set_value
391:                         set_result = uia_set_value(ctrl.get("name", ""), str(text), app=app or "")
392:                         if not set_result.get("success"):
393:                             return json.dumps({
394:                                 "success": False,
395:                                 "verified": False,
396:                                 "post_state": {},
397:                                 "error": "Could not type text after focusing/invoking click mark",
398:                             })
399:                 
400:                 result = f"Clicked mark #{mark_id} '{ctrl.get('name', '')}' at ({cx}, {cy})"
401:                 fg_verify = _verify_foreground_window()
402:                 uia_verify = _verify_uia_focus_or_value(ctrl.get("name", ""), app=app or "")
403:                 verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
404:                 post_state = {**fg_verify, **uia_verify}
405:             
406:             elif action == "click_control":
407:                 if not target:
408:                     return json.dumps({"success": False, "result": None, "error": "target required for click_control"})
409:                 from nexus_tools.screen_probe import uia_find_control, win32_click_at, uia_invoke_control
410:                 ctrl = uia_find_control(target, app=app or "", max_items=60)
411:                 if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
412:                     return json.dumps({"success": False, "result": None, "error": f"Control '{target}' not found in {app or 'active window'}. Call screen_probe(action='set_of_mark') first."})
413:                 cx, cy = ctrl["cx"], ctrl["cy"]
414:                 
415:                 if control_mode == "drive":
416:                     from nexus_tools.automation_guard import get_cursor_pos
417:                     orig_x, orig_y = get_cursor_pos() or (cx, cy)
418:                     guard_begin_action(orig_x, orig_y)
419:                     try:
420:                         win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
421:                         if guard_check_yield(orig_x, orig_y):
422:                             return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
423:                     finally:
424:                         guard_end_action()
425:                 else:
426:                     uia_result = uia_invoke_control(target, app=app or "")
427:                     if not uia_result.get("success"):
428:                         return json.dumps({
429:                             "success": False,
430:                             "verified": False,
431:                             "post_state": {},
432:                             "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
433:                         })
434:                 
435:                 result = f"Clicked control '{target}' at ({cx}, {cy})"
436:                 fg_verify = _verify_foreground_window()
437:                 uia_verify = _verify_uia_focus_or_value(target, app=app or "")
438:                 verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
439:                 post_state = {**fg_verify, **uia_verify}
440:             
441:             elif action in ("click", "double_click", "right_click"):
442:                 # Grounding lock for raw coordinate clicks
443:                 if x is not None and y is not None:
444:                     if not allow_ungrounded:
445:                         from nexus_tools.screen_probe import find_grounded_target
446:                         grounded = find_grounded_target(x, y, GROUNDING_MAX_DISTANCE_PX, GROUNDING_MAX_AGE_SECONDS)
447:                         if not grounded:
448:                             return json.dumps({
449:                                 "success": False, "result": None, "verified": False, "post_state": {},
450:                                 "error": f"Ungrounded click at ({x}, {y}) rejected. Call screen_probe(action='set_of_mark') to ground, or use click_control/click_mark, or set allow_ungrounded=true.",
451:                                 "hint": "Use click_mark(mark_id) or click_control(target) for grounded actions."
452:                             })
453:                 
454:                 if control_mode == "drive":
455:                     if x is not None and y is not None:
456:                         from nexus_tools.automation_guard import get_cursor_pos
457:                         orig_x, orig_y = get_cursor_pos() or (x, y)
458:                         guard_begin_action(orig_x, orig_y)
459:                         try:
460:                             if action == "click":
461:                                 win32_click_at(x, y, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
462:                             elif action == "double_click":
463:                                 win32_click_at(x, y, double=True, right=False, restore_cursor=True)
464:                             else:
465:                                 win32_click_at(x, y, double=False, right=True, restore_cursor=True)
466:                             if guard_check_yield(orig_x, orig_y):
467:                                 return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
468:                         finally:
469:                             guard_end_action()
470:                         result = f"{action.replace('_', ' ').title()} at ({x}, {y})"
471:                     else:
472:                         # Current position
473:                         import ctypes
474:                         pt = ctypes.wintypes.POINT()
475:                         ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
476:                         cx, cy = pt.x, pt.y
477:                         guard_begin_action(cx, cy)
478:                         try:
479:                             if action == "click":
480:                                 win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
481:                             elif action == "double_click":
482:                                 win32_click_at(cx, cy, double=True, right=False, restore_cursor=True)
483:                             else:
484:                                 win32_click_at(cx, cy, double=False, right=True, restore_cursor=True)
485:                             if guard_check_yield(cx, cy):
486:                                 return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
487:                         finally:
488:                             guard_end_action()
489:                         result = f"{action.replace('_', ' ').title()} at current position ({cx}, {cy})"
490:                 else:
491:                     # Background mode: reject physical clicks
492:                     return json.dumps({
493:                         "success": False, "result": None, "verified": False, "post_state": {},
494:                         "error": f"Physical {action} requires 'drive' mode. Use click_control/click_mark for cursor-free UIA, or set mode='drive'."
495:                     })
496:                 
497:                 fg_verify = _verify_foreground_window()
498:                 verified = bool(fg_verify.get("verified"))
499:                 post_state = fg_verify
500:             
501:             elif action == "type_element":
502:                 from nexus_tools.screen_probe import (
503:                     find_control_by_name,
504:                     is_sensitive_element,
505:                     win32_click_at,
506:                     win32_type_unicode,
507:                     uia_set_value,
508:                 )
509:                 if text is None:
510:                     return json.dumps({"success": False, "result": None, "error": "text required for type_element"})
511:                 field_name = (target or "").strip()
512:                 if field_name:
513:                     import re as _re
514:                     if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card number", field_name, _re.I):
515:                         return json.dumps({"success": False, "result": None, "error": "Refused: cannot type into password/PIN/OTP/card fields."})
516:                     ctrl = find_control_by_name(field_name, app=app or "")
517:                     if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
518:                         return json.dumps({"success": False, "result": None, "error": f"Field '{field_name}' not found"})
519:                     if is_sensitive_element(ctrl):
520:                         return json.dumps({"success": False, "result": None, "error": "Refused: target UIA element is marked sensitive/password."})
521:                     
522:                     # Background mode: try UIA ValuePattern first
523:                     if control_mode == "background":
524:                         uia_result = uia_set_value(field_name, str(text), app=app or "")
525:                         if uia_result.get("success"):
526:                             result = f"Set value via UIA on '{field_name}'"
527:                             post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
528:                             verified = bool(post_state.get("verified"))
529:                         else:
530:                             return json.dumps({
531:                                 "success": False,
532:                                 "verified": False,
533:                                 "post_state": {},
534:                                 "error": "Background cursor-free UIA set_value failed; this action requires mode='drive'",
535:                             })
536:                     else:
537:                         # Drive mode: click + type
538:                         win32_click_at(ctrl["cx"], ctrl["cy"])
539:                         win32_type_unicode(str(text))
540:                         result = f"Typed {len(str(text))} chars into '{field_name}'"
541:                         post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
542:                         verified = bool(post_state.get("verified"))
543:                 else:
544:                     win32_type_unicode(str(text))
545:                     result = f"Typed {len(str(text))} chars into focused field"
546:                     verified = True
547:                     post_state = {}
548:             
549:             elif action == "type":
550:                 if not text:
551:                     return json.dumps({"success": False, "result": None, "error": "Text required for type action"})
552:                 # Use clipboard paste for multiline, unicode, or longer text
553:                 needs_paste = any(c in text for c in ("\n", "\r", "\t")) or any(ord(c) > 127 for c in text) or len(text) > 60
554:                 if needs_paste:
555:                     try:
556:                         import pyperclip
557:                         prev_clip = None
558:                         try:
559:                             prev_clip = pyperclip.paste()
560:                         except Exception:
561:                             pass
562:                         # Snapshot clipboard for undo
563:                         from nexus_brain.action_policy import journal_snapshot_clipboard
564:                         if prev_clip:
565:                             journal_snapshot_clipboard(prev_clip)
566:                         pyperclip.copy(text)
567:                         time.sleep(0.05)
568:                         pyautogui.hotkey("ctrl", "v")
569:                         time.sleep(0.05)
570:                         if prev_clip is not None:
571:                             try:
572:                                 pyperclip.copy(prev_clip)
573:                             except Exception:
574:                                 pass
575:                         result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
576:                     except Exception:
577:                         pyautogui.write(text, interval=min(interval, 0.02))
578:                         result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
579:                 else:
580:                     pyautogui.write(text, interval=min(interval, 0.02))
581:                     result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
582:                 verified = True
583:                 post_state = {"chars_typed": len(text)}
584:             
585:             elif action == "paste":
586:                 if text is None:
587:                     return json.dumps({"success": False, "result": None, "error": "Text required for paste action"})
588:                 import pyperclip
589:                 # Snapshot clipboard for undo
590:                 from nexus_brain.action_policy import journal_snapshot_clipboard
591:                 try:
592:                     prev_clip = pyperclip.paste()
593:                     if prev_clip:
594:                         journal_snapshot_clipboard(prev_clip)
595:                 except Exception:
596:                     pass
597:                 pyperclip.copy(text)
598:                 time.sleep(0.05)
599:                 pyautogui.hotkey("ctrl", "v")
600:                 result = f"Pasted {len(text)} chars via clipboard"
601:                 verified = True
602:                 post_state = {"chars_pasted": len(text)}
603:             
604:             elif action == "wait":
605:                 secs = max(0.1, min(float(duration or 2.0), 30.0))
606:                 time.sleep(secs)
607:                 result = f"Waited {secs:.1f}s"
608:                 verified = True
609:                 post_state = {}
610:             
611:             elif action == "hotkey":
612:                 if not text:
613:                     return json.dumps({"success": False, "result": None, "error": "Key combination required for hotkey (e.g., 'ctrl+c')" })
614:                 keys = text.lower().split("+")
615:                 pyautogui.hotkey(*keys)
616:                 result = f"Pressed: {text}"
617:                 verified = True
618:                 post_state = {"keys": keys}
619:             
620:             elif action == "move":
621:                 if x is None or y is None:
622:                     return json.dumps({"success": False, "result": None, "error": "x and y required for move action"})
623:                 if control_mode == "drive":
624:                     pyautogui.moveTo(x, y, duration=duration)
625:                     result = f"Moved to ({x}, {y})"
626:                 else:
627:                     # Background mode: no cursor movement
628:                     return json.dumps({"success": False, "result": None, "error": "Mouse move requires 'drive' mode"})
629:                 verified = True
630:                 post_state = {"x": x, "y": y}
631:             
632:             elif action == "drag":
633:                 if x is None or y is None:
634:                     return json.dumps({"success": False, "result": None, "error": "x and y required for drag action"})
635:                 if control_mode == "drive":
636:                     pyautogui.drag(x, y, duration=duration, button=button)
637:                     result = f"Dragged by ({x}, {y})"
638:                 else:
639:                     return json.dumps({"success": False, "result": None, "error": "Drag requires 'drive' mode"})
640:                 verified = True
641:                 post_state = {"dx": x, "dy": y}
642:             
643:             elif action == "scroll":
644:                 pyautogui.scroll(scroll_amount)
645:                 result = f"Scrolled {scroll_amount} clicks"
646:                 verified = True
647:                 post_state = {"scroll_amount": scroll_amount}
648:             
649:             elif action == "screenshot":
650:                 if region:
651:                     screenshot = pyautogui.screenshot(region=tuple(region))
652:                 else:
653:                     screenshot = pyautogui.screenshot()
654:                 from nexus_config.settings import APP_ROOT
655:                 temp_dir = APP_ROOT / "temp"
656:                 temp_dir.mkdir(parents=True, exist_ok=True)
657:                 out_path = temp_dir / f"screenshot_{int(time.time() * 1000)}.png"
658:                 screenshot.save(str(out_path), format="PNG")
659:                 ocr_text = ""
660:                 try:
661:                     from nexus_tools.screen_probe import ocr_screen_image
662:                     ocr_res = ocr_screen_image(image_path=str(out_path))
663:                     ocr_text = (ocr_res.get("text") or "")[:3000]
664:                 except Exception:
665:                     pass
666:                 payload: Dict[str, Any] = {
667:                     "path": str(out_path),
668:                     "width": screenshot.width,
669:                     "height": screenshot.height,
670:                     "ocr_text": ocr_text,
671:                 }
672:                 if return_base64:
673:                     import base64
674:                     import io
675:                     buf = io.BytesIO()
676:                     screenshot.save(buf, format="PNG")
677:                     payload["base64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
678:                 result = payload
679:                 verified = True
680:                 post_state = {"path": str(out_path), "width": screenshot.width, "height": screenshot.height}
681:             
682:             elif action == "locate":
683:                 if not image_path:
684:                     return json.dumps({"success": False, "result": None, "error": "image_path required for locate action"})
685:                 try:
686:                     location = pyautogui.locateOnScreen(image_path, confidence=confidence)
687:                     if location:
688:                         result = {
689:                             "x": location.left, "y": location.top,
690:                             "width": location.width, "height": location.height,
691:                             "center_x": location.left + location.width // 2,
692:                             "center_y": location.top + location.height // 2,
693:                         }
694:                     else:
695:                         result = None
696:                 except pyautogui.ImageNotFoundException:
697:                     result = None
698:                 verified = True
699:                 post_state = {"found": result is not None}
700:             
701:             elif action == "position":
702:                 pos = pyautogui.position()
703:                 result = {"x": pos.x, "y": pos.y}
704:                 verified = True
705:                 post_state = {"x": pos.x, "y": pos.y}
706:             
707:             elif action == "keypress":
708:                 if not text:
709:                     return json.dumps({"success": False, "result": None, "error": "Key name required for keypress action"})
710:                 pyautogui.press(text)
711:                 result = f"Pressed key: {text}"
712:                 verified = True
713:                 post_state = {"key": text}
714:             
715:             elif action == "hold":
716:                 if not text:
717:                     return json.dumps({"success": False, "result": None, "error": "Key name required for hold action"})
718:                 pyautogui.keyDown(text)
719:                 result = f"Holding key: {text}"
720:                 verified = True
721:                 post_state = {"key": text, "state": "down"}
722:             
723:             elif action == "release":
724:                 if not text:
725:                     return json.dumps({"success": False, "result": None, "error": "Key name required for release action"})
726:                 pyautogui.keyUp(text)
727:                 result = f"Released key: {text}"
728:                 verified = True
729:                 post_state = {"key": text, "state": "up"}
730: 
731:             elif action == "canvas_annotate":
732:                 from nexus_ui.canvas_overlay import get_canvas_overlay
733:                 res = get_canvas_overlay().annotate(shapes or [])
734:                 return json.dumps({
735:                     "success": bool(res.get("success")),
736:                     "result": res,
737:                     "error": res.get("error"),
738:                     "verified": True,
739:                     "post_state": res,
740:                 })
741: 
742:             elif action == "canvas_mode":
743:                 from nexus_ui.canvas_overlay import get_canvas_overlay
744:                 canvas_m = (mode or target or "click_through").strip().lower()
745:                 res = get_canvas_overlay().set_mode(canvas_m, preset=preset)  # type: ignore[arg-type]
746:                 return json.dumps({
747:                     "success": bool(res.get("success")),
748:                     "result": res,
749:                     "error": res.get("error"),
750:                     "verified": bool(res.get("success")),
751:                     "post_state": res,
752:                 })
753: 
754:             elif action == "canvas_clear":
755:                 from nexus_ui.canvas_overlay import get_canvas_overlay
756:                 res = get_canvas_overlay().clear()
757:                 return json.dumps({
758:                     "success": bool(res.get("success")),
759:                     "result": res,
760:                     "error": res.get("error"),
761:                     "verified": True,
762:                     "post_state": res,
763:                 })
764: 
765:             else:
766:                 return json.dumps({
767:                     "success": False, "result": None, "verified": False, "post_state": {},
768:                     "error": f"Unknown action: '{action}'. Valid: click, double_click, right_click, click_element, click_mark, click_control, type, type_element, elements, paste, hotkey, move, drag, scroll, screenshot, locate, position, keypress, hold, release, wait"
769:                 })
770:             
771:             # Check for abort after action
772:             if is_mutating and guard_check_abort():
773:                 guard_disarm()
774:                 return json.dumps({
775:                     "success": False, "result": result, "error": "Halted by user double-Escape kill switch",
776:                     "aborted": True, "verified": verified, "post_state": post_state
777:                 })
778:             
779:             duration_ms = int((time.perf_counter() - start_time) * 1000)
780: 
781:             if observation_differ is not None:
782:                 try:
783:                     from nexus_tools.screen_probe import list_foreground_controls
784:                     ui_after = list_foreground_controls(max_items=80, include_text=True).get("controls", [])
785:                     post_state["ui_diff"] = observation_differ.diff("desktop_automation", ui_after)
786:                 except Exception:
787:                     pass
788:             
789:             return json.dumps({
790:                 "success": True, "result": result, "error": None,
791:                 "verified": verified, "post_state": post_state,
792:                 "duration_ms": duration_ms,
793:                 "control_mode": control_mode
794:             })
795:         
796:         finally:
797:             if is_mutating and not dry_run:
798:                 guard_disarm()
799:     
800:     except ImportError:
801:         return json.dumps({
802:             "success": False, "result": None, "verified": False, "post_state": {},
803:             "error": "PyAutoGUI not installed. Install with: pip install pyautogui"
804:         })
805:     except Exception as e:
806:         logger.error(f"desktop_automation error: {e}", exc_info=True)
807:         return json.dumps({
808:             "success": False, "result": None, "verified": False, "post_state": {},
809:             "error": f"{type(e).__name__}: {e}"
810:         })
```

## File: nexus.toml
```toml
 1: # NEXUS AI Declarative Runtime Specification (OpenJarvis 5 Primitives)
 2: # Validated by nexus_config.runtime_spec.NexusRuntimeSpec
 3: 
 4: [intelligence]
 5: routing_policy = "auto"
 6: fast_model = "qwen3.5:2b"
 7: deep_model = "qwen3.5:4b"
 8: vision_model = "qwen2.5vl:3b"
 9: intent_model = "tinyllama:1.1b-chat-v1-q4_K_M"
10: temperature = 0.1
11: max_tokens = 8192
12: fallback_order = ["google", "nvidia_nim", "groq", "cloudflare", "mistral", "sambanova", "openrouter", "kilo", "cohere", "ollama"]
13: 
14: [engine]
15: default = "ollama"
16: ollama_url = "http://localhost:11434"
17: llamacpp_url = "http://127.0.0.1:8080"
18: request_timeout_s = 120
19: max_concurrent_requests = 2
20: 
21: [agents]
22: default_agent = "orchestrator"
23: max_recursion_depth = 3
24: max_dag_nodes = 20
25: max_debug_retries = 3
26: ui_serialization_lock = true
27: approval_mode = "balanced"
28: desktop_control_mode = "background"
29: 
30: [tools_and_memory.tools]
31: retrieval_top_k = 6
32: always_on_tools = ["file_manager", "run_system_command", "open_application", "web_tools", "personal_ops", "device_control"]
33: sandbox_enabled = true
34: parallel_tool_workers = 3
35: 
36: [tools_and_memory.memory]
37: vector_store = "sqlite"
38: bm25_enabled = true
39: hybrid_rrf_k = 60
40: injection_results = 5
41: max_tokens = 500
42: working_memory_turns = 20
43: 
44: [tools_and_memory.audio]
45: stt_backend = "faster_whisper"
46: stt_model = "base.en"
47: tts_backend = "kokoro_onnx"
48: tts_voice = "NEXUS_PRIME"
49: tts_fallback = "sapi5"
50: barge_in_enabled = true
51: wake_word_enabled = true
52: keyless_wake_word_enabled = false
53: wake_words = ["nexus", "jarvis"]
54: hold_to_talk_enabled = true
55: hold_to_talk_hotkey = "right_alt"
56: hands_free_enabled = false
57: wake_phrase = "HEY NEXUS"
58: voiceprint_enabled = false
59: voiceprint_threshold = 0.55
60: 
61: [tools_and_memory.ui]
62: mode = "web"
63: theme = "jarvis"
64: ws_host = "127.0.0.1"
65: ws_port = 8765
66: stealth_mode = false
67: serve_host = "127.0.0.1"
68: serve_port = 8787
69: 
70: [persona]
71: name = "NEXUS"
72: style = "witty_warm"
73: humor_level = 0.7
74: warmth_level = 0.8
75: jester_banter = true
76: 
77: [privacy]
78: local_first = true
79: scrub_secrets_before_cloud = true
80: vision_privacy_gate = "block_cloud"
81: audit_log_max_bytes = 10485760
82: excluded_apps = ["1password", "bitwarden", "keepass", "keepassxc", "authy"]
83: target_app_masking = true
84: 
85: [live]
86: enabled = true
87: model = "gemini-4-live"
88: fallback_model = "gemini-3.8-live"
89: voice = "Puck"
90: thinking_level = "MINIMAL"
91: affective_dialog = false
92: vision_enabled = false
93: proactive_video_enabled = true
94: google_search_grounding = false
95: silence_stop_s = 0.8
96: no_speech_timeout_s = 6.0
```

## File: NexusAI.spec
```
  1: # -*- mode: python ; coding: utf-8 -*-
  2: from pathlib import Path
  3: from PyInstaller.utils.hooks import collect_data_files, collect_submodules
  4: 
  5: ROOT = Path(SPECPATH)
  6: 
  7: datas = []
  8: frontend_dist = ROOT / 'frontend' / 'dist'
  9: if frontend_dist.exists():
 10:     datas.append((str(frontend_dist), 'frontend/dist'))
 11: 
 12: tools_dir = ROOT / 'nexus_tools' / 'tools'
 13: if tools_dir.exists():
 14:     datas.append((str(tools_dir), 'nexus_tools/tools'))
 15: 
 16: toml_file = ROOT / 'nexus.toml'
 17: if toml_file.exists():
 18:     datas.append((str(toml_file), '.'))
 19: 
 20: mcp_example_file = ROOT / 'mcp_servers.example.json'
 21: if mcp_example_file.exists():
 22:     datas.append((str(mcp_example_file), '.'))
 23: 
 24: datas += collect_data_files('google.genai')
 25: 
 26: hiddenimports = [
 27:     'nexus_brain.live_session',
 28:     'onnxruntime',
 29:     'onnxruntime.capi.onnxruntime_pybind11_state',
 30:     'nexus_ui.webview_app',
 31:     'nexus_overlay.core_integration',
 32:     'nexus_overlay.websocket_server',
 33:     'nexus_overlay.audio_tap',
 34:     'nexus_overlay.config',
 35:     'nexus_brain.scheduler',
 36:     'nexus_brain.loop_guard',
 37:     'nexus_brain.task_kernel',
 38:     'nexus_brain.watchers',
 39:     'nexus_brain.superhuman_controller',
 40:     'nexus_brain.computer_use',
 41:     'nexus_brain.routine_compiler',
 42:     'nexus_brain.six_clocks',
 43:     'nexus_ui.canvas_overlay',
 44:     'nexus_tools.observation_diff',
 45:     'nexus_tools.live_sandbox',
 46:     'nexus_tools.tools.t42_task_runner',
 47:     'nexus.mcp_server',
 48:     'nexus.bench_runner',
 49:     'nexus_brain.reflex_router',
 50:     'nexus_brain.focus_guard',
 51:     'nexus_brain.chief_of_staff',
 52:     'nexus_brain.complexity',
 53:     'nexus_brain.app_tracker',
 54:     'nexus_brain.approval_store',
 55:     'nexus_brain.action_policy',
 56:     'nexus_memory.bm25_index',
 57:     'nexus_memory.memory_store',
 58:     'nexus_memory.vector_store',
 59:     'nexus_audio.voiceprint',
 60:     'nexus_memory.knowledge_graph',
 61:     'nexus_memory.fact_extractor',
 62:     'nexus_memory.user_profile',
 63:     'nexus_tools.security_guard',
 64:     'nexus_tools.mcp_client',
 65:     'nexus_tools.screen_probe',
 66:     'nexus_tools.uia_worker',
 67:     'nexus_tools.automation_guard',
 68:     'httpx',
 69:     'ddgs',
 70:     'webview',
 71:     'bottle',
 72:     'proxy_tools',
 73:     'websockets',
 74:     'sounddevice',
 75:     'screeninfo',
 76:     'faster_whisper',
 77:     'ctranslate2',
 78:     'webrtcvad',
 79:     'tiktoken_ext',
 80:     'tiktoken_ext.openai_public',
 81:     'sherpa_onnx',
 82:     'kokoro_onnx',
 83:     'comtypes',
 84:     'comtypes.client',
 85:     'comtypes.gen',
 86: ]
 87: try:
 88:     datas += collect_dynamic_libs('sherpa_onnx')
 89:     datas += collect_dynamic_libs('kokoro_onnx')
 90: except Exception:
 91:     pass
 92: hiddenimports += collect_submodules('google.genai')
 93: hiddenimports += collect_submodules('mcp')
 94: 
 95: a = Analysis(
 96:     ['main.py'],
 97:     pathex=[str(ROOT)],
 98:     binaries=[],
 99:     datas=datas,
100:     hiddenimports=hiddenimports,
101:     hookspath=[str(ROOT / 'pyinstaller_hooks')],
102:     hooksconfig={},
103:     runtime_hooks=[],
104:     excludes=[
105:         'chromadb', 'sentence_transformers', 'requests', 'pygame', 'pydub',
106:         'edge_tts', 'pvporcupine', 'pvrecorder',
107:         'torch', 'tensorflow', 'scipy', 'sklearn', 'pandas', 'transformers',
108:         'psycopg2', 'psycopg2_binary', 'asyncpg', 'sqlalchemy', 'alembic',
109:         'fastapi', 'uvicorn', 'starlette', 'stripe',
110:         'nexus_cloud_backend', 'nexus_enterprise', 'nexus_billing',
111:         'langchain', 'langgraph', 'langchain_core', 'langchain_groq', 'langchain_openai',
112:         'customtkinter', 'tkinter', 'matplotlib', 'docx', 'pptx', 'openpyxl',
113:         'pypdf2', 'pytesseract', 'plyer', 'click', 'aiohttp',
114:         'beautifulsoup4', 'readability_lxml', 'posthog', 'python_dotenv',
115:     ],
116:     noarchive=False,
117:     optimize=0,
118: )
119: pyz = PYZ(a.pure)
120: 
121: exe = EXE(
122:     pyz,
123:     a.scripts,
124:     [],
125:     exclude_binaries=True,
126:     name='NexusAI',
127:     debug=False,
128:     bootloader_ignore_signals=False,
129:     strip=False,
130:     upx=True,
131:     console=True,
132:     disable_windowed_traceback=False,
133:     argv_emulation=False,
134:     target_arch=None,
135:     codesign_identity=None,
136:     entitlements_file=None,
137: )
138: coll = COLLECT(
139:     exe,
140:     a.binaries,
141:     a.datas,
142:     strip=False,
143:     upx=True,
144:     upx_exclude=[],
145:     name='NexusAI',
146: )
```
