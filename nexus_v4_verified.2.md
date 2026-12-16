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
````
nexus_brain/
  __init__.py
  action_policy.py
  app_tracker.py
  approval_store.py
  chief_of_staff.py
  complexity.py
  computer_use.py
  conversation_summarizer.py
  events.py
  focus_guard.py
  live_session.py
  llm_router.py
  loop_guard.py
  orchestrator.py
  persona.py
  reflex_router.py
  routine_compiler.py
  scheduler.py
````

# Files

## File: nexus_brain/action_policy.py
````python
  1: """
  2: NEXUS AI v4.0 — Action Risk Classifier & Undo Journal
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides:
  6: 1. ActionRiskClassifier: Categorizes tool actions as READ_ONLY, REVERSIBLE_WRITE, or DESTRUCTIVE_OR_EXTERNAL
  7: 2. UndoJournal: SQLite WAL + snapshot blobs for reversible operations (file ops, clipboard)
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import json
 13: import logging
 14: import sqlite3
 15: import threading
 16: import uuid
 17: import ctypes
 18: import ctypes.wintypes
 19: from dataclasses import dataclass
 20: from datetime import datetime, timezone
 21: from pathlib import Path
 22: from typing import Any, Dict, List, Optional
 23: 
 24: from nexus_config.settings import APP_ROOT
 25: 
 26: logger = logging.getLogger("nexus.action_policy")
 27: 
 28: # ─── Risk Classification ──────────────────────────────────────────────────────
 29: 
 30: class RiskLevel:
 31:     READ_ONLY = "READ_ONLY"
 32:     REVERSIBLE_WRITE = "REVERSIBLE_WRITE"
 33:     DESTRUCTIVE_OR_EXTERNAL = "DESTRUCTIVE_OR_EXTERNAL"
 34: 
 35: 
 36: class ActionRiskClassifier:
 37:     """
 38:     Classifies tool actions by risk level for approval gating.
 39:     
 40:     Classification rules:
 41:     - READ_ONLY: No state mutation (read, list, search, get, inspect, position, etc.)
 42:     - REVERSIBLE_WRITE: Local state changes that can be undone (file write/move/delete, clipboard write, window ops)
 43:     - DESTRUCTIVE_OR_EXTERNAL: External side effects or hard-to-reverse (send email, browser navigation, 
 44:       system commands, approvals, permanent deletions, network requests)
 45:     """
 46:     
 47:     # Tool -> {action -> risk_level}
 48:     _RULES: Dict[str, Dict[str, str]] = {
 49:         "file_manager": {
 50:             "read": RiskLevel.READ_ONLY,
 51:             "list": RiskLevel.READ_ONLY,
 52:             "search": RiskLevel.READ_ONLY,
 53:             "exists": RiskLevel.READ_ONLY,
 54:             "info": RiskLevel.READ_ONLY,
 55:             "write": RiskLevel.REVERSIBLE_WRITE,
 56:             "copy": RiskLevel.REVERSIBLE_WRITE,
 57:             "move": RiskLevel.REVERSIBLE_WRITE,
 58:             "delete": RiskLevel.REVERSIBLE_WRITE,  # Can undo via journal (recreate)
 59:             "mkdir": RiskLevel.REVERSIBLE_WRITE,
 60:             "apply_patch": RiskLevel.REVERSIBLE_WRITE,
 61:             "undo": RiskLevel.READ_ONLY,
 62:             "undo_history": RiskLevel.READ_ONLY,
 63:         },
 64:         "web_tools": {
 65:             "search": RiskLevel.READ_ONLY,
 66:             "fetch": RiskLevel.READ_ONLY,
 67:             "http_request": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Network side effects
 68:             "weather": RiskLevel.READ_ONLY,
 69:             "browser_ghost": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Browser automation = external
 70:             "cdp_status": RiskLevel.READ_ONLY,
 71:             "launch_debug_browser": RiskLevel.REVERSIBLE_WRITE,
 72:         },
 73:         "personal_ops": {
 74:             "reminder": RiskLevel.REVERSIBLE_WRITE,
 75:             "chief_of_staff": RiskLevel.READ_ONLY,
 76:             "focus_guard": RiskLevel.REVERSIBLE_WRITE,
 77:             "email": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Sending email = external
 78:             "calendar": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Calendar writes = external
 79:             "approval": RiskLevel.READ_ONLY,
 80:             "undo": RiskLevel.READ_ONLY,
 81:             "undo_history": RiskLevel.READ_ONLY,
 82:         },
 83:         "device_control": {
 84:             "media": RiskLevel.REVERSIBLE_WRITE,
 85:             "brightness": RiskLevel.REVERSIBLE_WRITE,
 86:             "lock_pc": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
 87:             "app_usage": RiskLevel.READ_ONLY,
 88:             "startup_apps": RiskLevel.READ_ONLY,
 89:             "set_startup_app": RiskLevel.REVERSIBLE_WRITE,
 90:             "clean_temp_files": RiskLevel.REVERSIBLE_WRITE,
 91:             "find_user_files": RiskLevel.READ_ONLY,
 92:             "system_monitor": RiskLevel.READ_ONLY,
 93:         },
 94:         "knowledge_memory": {
 95:             "add_entity": RiskLevel.REVERSIBLE_WRITE,
 96:             "add_relation": RiskLevel.REVERSIBLE_WRITE,
 97:             "neighbors": RiskLevel.READ_ONLY,
 98:             "query": RiskLevel.READ_ONLY,
 99:             "search": RiskLevel.READ_ONLY,
100:             "delete": RiskLevel.REVERSIBLE_WRITE,
101:             "remember": RiskLevel.REVERSIBLE_WRITE,
102:             "recall": RiskLevel.READ_ONLY,
103:             "forget": RiskLevel.REVERSIBLE_WRITE,
104:             "profile_read": RiskLevel.READ_ONLY,
105:             "profile_write": RiskLevel.REVERSIBLE_WRITE,
106:             "clipboard_read": RiskLevel.READ_ONLY,
107:             "clipboard_write": RiskLevel.REVERSIBLE_WRITE,
108:             "session_recall": RiskLevel.READ_ONLY,
109:             "permanent_recall": RiskLevel.READ_ONLY,
110:             "task_recall": RiskLevel.READ_ONLY,
111:             "vector_recall": RiskLevel.READ_ONLY,
112:         },
113:         "screen_probe": {
114:             "see": RiskLevel.READ_ONLY,
115:             "snapshot": RiskLevel.READ_ONLY,
116:             "foreground": RiskLevel.READ_ONLY,
117:             "controls": RiskLevel.READ_ONLY,
118:             "ocr": RiskLevel.READ_ONLY,
119:             "find_text": RiskLevel.READ_ONLY,
120:             "privacy_check": RiskLevel.READ_ONLY,
121:             "set_of_mark": RiskLevel.READ_ONLY,
122:         },
123:         "desktop_automation": {
124:             "elements": RiskLevel.READ_ONLY,
125:             "click_element": RiskLevel.REVERSIBLE_WRITE,
126:             "type_element": RiskLevel.REVERSIBLE_WRITE,
127:             "click": RiskLevel.REVERSIBLE_WRITE,
128:             "double_click": RiskLevel.REVERSIBLE_WRITE,
129:             "right_click": RiskLevel.REVERSIBLE_WRITE,
130:             "type": RiskLevel.REVERSIBLE_WRITE,
131:             "paste": RiskLevel.REVERSIBLE_WRITE,
132:             "wait": RiskLevel.READ_ONLY,
133:             "hotkey": RiskLevel.REVERSIBLE_WRITE,
134:             "move": RiskLevel.REVERSIBLE_WRITE,
135:             "drag": RiskLevel.REVERSIBLE_WRITE,
136:             "scroll": RiskLevel.REVERSIBLE_WRITE,
137:             "screenshot": RiskLevel.READ_ONLY,
138:             "locate": RiskLevel.READ_ONLY,
139:             "position": RiskLevel.READ_ONLY,
140:             "keypress": RiskLevel.REVERSIBLE_WRITE,
141:             "hold": RiskLevel.REVERSIBLE_WRITE,
142:             "release": RiskLevel.REVERSIBLE_WRITE,
143:             "click_mark": RiskLevel.REVERSIBLE_WRITE,
144:             "click_control": RiskLevel.REVERSIBLE_WRITE,
145:             "list": RiskLevel.READ_ONLY,
146:             "list_windows": RiskLevel.READ_ONLY,
147:             "exists": RiskLevel.READ_ONLY,
148:             "window_exists": RiskLevel.READ_ONLY,
149:             "focus": RiskLevel.REVERSIBLE_WRITE,
150:             "snap_left": RiskLevel.REVERSIBLE_WRITE,
151:             "snap_right": RiskLevel.REVERSIBLE_WRITE,
152:             "minimize": RiskLevel.REVERSIBLE_WRITE,
153:             "maximize": RiskLevel.REVERSIBLE_WRITE,
154:             "restore": RiskLevel.REVERSIBLE_WRITE,
155:             "resize": RiskLevel.REVERSIBLE_WRITE,
156:             "close": RiskLevel.REVERSIBLE_WRITE,
157:             "canvas_annotate": RiskLevel.REVERSIBLE_WRITE,
158:             "canvas_mode": RiskLevel.REVERSIBLE_WRITE,
159:             "canvas_clear": RiskLevel.REVERSIBLE_WRITE,
160:         },
161:         "window_manager": {
162:             "list": RiskLevel.READ_ONLY,
163:             "focus": RiskLevel.REVERSIBLE_WRITE,
164:             "move": RiskLevel.REVERSIBLE_WRITE,
165:             "resize": RiskLevel.REVERSIBLE_WRITE,
166:             "minimize": RiskLevel.REVERSIBLE_WRITE,
167:             "restore": RiskLevel.REVERSIBLE_WRITE,
168:             "maximize": RiskLevel.REVERSIBLE_WRITE,
169:             "snap_left": RiskLevel.REVERSIBLE_WRITE,
170:             "snap_right": RiskLevel.REVERSIBLE_WRITE,
171:             "close": RiskLevel.REVERSIBLE_WRITE,  # Can reopen
172:             "exists": RiskLevel.READ_ONLY,
173:         },
174:         "open_application": {
175:             "open": RiskLevel.REVERSIBLE_WRITE,
176:             "close": RiskLevel.REVERSIBLE_WRITE,
177:         },
178:         "run_system_command": {
179:             "run": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
180:         },
181:         "task_runner": {
182:             "status": RiskLevel.READ_ONLY,
183:             "recall": RiskLevel.READ_ONLY,
184:             "list_routines": RiskLevel.READ_ONLY,
185:             "spawn": RiskLevel.REVERSIBLE_WRITE,
186:             "watch": RiskLevel.REVERSIBLE_WRITE,
187:             "pause": RiskLevel.REVERSIBLE_WRITE,
188:             "resume": RiskLevel.REVERSIBLE_WRITE,
189:             "cancel": RiskLevel.REVERSIBLE_WRITE,
190:             "compile_routine": RiskLevel.REVERSIBLE_WRITE,
191:             "run_routine": RiskLevel.REVERSIBLE_WRITE,
192:             "sandbox_start": RiskLevel.REVERSIBLE_WRITE,
193:             "sandbox_stop": RiskLevel.REVERSIBLE_WRITE,
194:             "delete_routine": RiskLevel.REVERSIBLE_WRITE,
195:         },
196:         "mcp_bridge": {
197:             "call": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
198:         },
199:     }
200:     
201:     @classmethod
202:     def classify(cls, tool_name: str, action: str) -> str:
203:         """
204:         Classify a tool action by risk level.
205:         
206:         Args:
207:             tool_name: Canonical tool name (e.g., "file_manager", "web_tools")
208:             action: Action within the tool (e.g., "write", "delete", "search")
209:         
210:         Returns:
211:             One of: READ_ONLY, REVERSIBLE_WRITE, DESTRUCTIVE_OR_EXTERNAL
212:         """
213:         tool_rules = cls._RULES.get(tool_name, {})
214:         if not action:
215:             # No action specified - default to READ_ONLY for unknown tools
216:             # to avoid blocking legitimate tool calls
217:             return RiskLevel.READ_ONLY
218:         return tool_rules.get(action, RiskLevel.DESTRUCTIVE_OR_EXTERNAL)  # Default to safest
219:     
220:     @classmethod
221:     def requires_approval(cls, tool_name: str, action: str, approval_mode: str = "balanced") -> bool:
222:         """
223:         Determine if an action requires explicit user approval.
224:         
225:         Args:
226:             tool_name: Canonical tool name
227:             action: Action within the tool
228:             approval_mode: "strict" (all non-read), "balanced" (destructive only), "auto" (none)
229:         
230:         Returns:
231:             True if approval required, False otherwise
232:         """
233:         if approval_mode == "auto":
234:             return False
235:         
236:         risk = cls.classify(tool_name, action)
237:         
238:         if approval_mode == "strict":
239:             return risk != RiskLevel.READ_ONLY
240:         
241:         # balanced: only DESTRUCTIVE_OR_EXTERNAL requires approval
242:         return risk == RiskLevel.DESTRUCTIVE_OR_EXTERNAL
243: 
244: 
245: # ─── Undo Journal ─────────────────────────────────────────────────────────────
246: 
247: UNDO_DB_PATH = APP_ROOT / "undo_journal" / "undo.db"
248: UNDO_BLOBS_DIR = APP_ROOT / "undo_journal" / "blobs"
249: MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB per file
250: MAX_ENTRIES = 50  # Retain last 50 entries
251: 
252: 
253: @dataclass
254: class UndoEntry:
255:     """Single undo journal entry."""
256:     id: str
257:     tool_name: str
258:     action: str
259:     timestamp: str
260:     description: str
261:     snapshot_path: Optional[str] = None  # Path to blob file
262:     metadata: Optional[Dict[str, Any]] = None
263:     created: bool = False  # True if this was a newly created file (undo = delete)
264: 
265: 
266: class WINDOWPLACEMENT(ctypes.Structure):
267:     _fields_ = [
268:         ("length", ctypes.c_uint),
269:         ("flags", ctypes.c_uint),
270:         ("showCmd", ctypes.c_uint),
271:         ("ptMinPosition", ctypes.wintypes.POINT),
272:         ("ptMaxPosition", ctypes.wintypes.POINT),
273:         ("rcNormalPosition", ctypes.wintypes.RECT),
274:     ]
275: 
276: 
277: class UndoJournal:
278:     """
279:     SQLite WAL journal with snapshot blobs for reversible operations.
280:     
281:     Tracks:
282:     - file_manager: write, overwrite, move, delete, apply_patch (snapshot before change)
283:     - clipboard_write: prior clipboard text
284:     - window_manager: window state before move/resize/minimize/maximize/close
285:     - open_application: process info before launch
286:     
287:     Provides:
288:     - undo_last(steps=1): Revert last N operations
289:     - list_history(limit=20): Show recent reversible actions
290:     """
291:     
292:     _instance: Optional["UndoJournal"] = None
293:     _lock = threading.Lock()
294:     
295:     def __new__(cls) -> "UndoJournal":
296:         with cls._lock:
297:             if cls._instance is None:
298:                 cls._instance = super().__new__(cls)
299:                 cls._instance._initialized = False
300:             return cls._instance
301:     
302:     def __init__(self) -> None:
303:         if getattr(self, "_initialized", False):
304:             return
305:         self._initialized = True
306:         
307:         UNDO_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
308:         UNDO_BLOBS_DIR.mkdir(parents=True, exist_ok=True)
309:         
310:         self._db_lock = threading.Lock()
311:         self._conn = sqlite3.connect(str(UNDO_DB_PATH), check_same_thread=False)
312:         self._conn.execute("PRAGMA journal_mode=WAL")
313:         self._conn.execute("PRAGMA synchronous=NORMAL")
314:         self._create_tables()
315:         
316:         logger.info(f"UndoJournal initialized at {UNDO_DB_PATH}")
317:     
318:     def _create_tables(self) -> None:
319:         self._conn.executescript("""
320:             CREATE TABLE IF NOT EXISTS undo_log (
321:                 id TEXT PRIMARY KEY,
322:                 tool_name TEXT NOT NULL,
323:                 action TEXT NOT NULL,
324:                 timestamp TEXT NOT NULL,
325:                 description TEXT NOT NULL,
326:                 snapshot_path TEXT,
327:                 metadata TEXT,
328:                 created INTEGER NOT NULL DEFAULT 0
329:             );
330:             CREATE INDEX IF NOT EXISTS idx_undo_timestamp ON undo_log(timestamp DESC);
331:         """)
332:         self._conn.commit()
333:     
334:     def _save_blob(self, data: bytes) -> Optional[str]:
335:         """Save binary blob to file, return relative path."""
336:         if not data:
337:             return None
338:         blob_id = uuid.uuid4().hex[:16]
339:         blob_path = UNDO_BLOBS_DIR / f"{blob_id}.bin"
340:         try:
341:             blob_path.write_bytes(data)
342:             return f"blobs/{blob_id}.bin"
343:         except Exception as e:
344:             logger.error(f"Failed to save undo blob: {e}")
345:             return None
346:     
347:     def _load_blob(self, rel_path: str) -> Optional[bytes]:
348:         """Load binary blob from file."""
349:         if not rel_path:
350:             return None
351:         blob_path = UNDO_DB_PATH.parent / rel_path
352:         try:
353:             return blob_path.read_bytes()
354:         except Exception as e:
355:             logger.error(f"Failed to load undo blob: {e}")
356:             return None
357:     
358:     def snapshot_file(self, file_path: Path, tool_name: str, action: str, description: str, 
359:                       metadata: Optional[Dict[str, Any]] = None, created: bool = False) -> Optional[str]:
360:         """
361:         Snapshot a file before modification. Returns undo entry ID.
362:         
363:         Args:
364:             file_path: Path to file being modified
365:             tool_name: Tool performing the action
366:             action: Action being performed
367:             description: Human-readable description
368:             metadata: Additional context (e.g., {"old_path": "...", "new_path": "..."} for move)
369:             created: True if this is a new file (undo = delete the file)
370:         
371:         Returns:
372:             Undo entry ID if snapshotted, None if skipped (too large, etc.)
373:         """
374:         if not file_path.exists() and not created:
375:             return None
376:         
377:         # Read file content (with size limit)
378:         content = b""
379:         if file_path.exists():
380:             try:
381:                 stat = file_path.stat()
382:                 if stat.st_size > MAX_FILE_SIZE:
383:                     logger.warning(f"File too large for undo snapshot: {file_path} ({stat.st_size} bytes)")
384:                     return None
385:                 content = file_path.read_bytes()
386:             except Exception as e:
387:                 logger.error(f"Failed to read file for snapshot: {e}")
388:                 return None
389:         
390:         blob_rel = self._save_blob(content)
391:         if not blob_rel and not created:
392:             return None
393:         
394:         entry_id = uuid.uuid4().hex[:12]
395:         now = datetime.now(timezone.utc).isoformat()
396:         
397:         meta = metadata or {}
398:         meta["file_path"] = str(file_path)
399:         if created:
400:             meta["created"] = True
401:         
402:         with self._db_lock:
403:             self._conn.execute(
404:                 "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
405:                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
406:                 (entry_id, tool_name, action, now, description, blob_rel, json.dumps(meta), 1 if created else 0)
407:             )
408:             self._conn.commit()
409:         
410:         self._prune_old_entries()
411:         logger.debug(f"UndoJournal: snapshotted {file_path} (id={entry_id}, created={created})")
412:         return entry_id
413:     
414:     def snapshot_clipboard(self, prior_text: str, tool_name: str = "knowledge_memory", 
415:                            action: str = "clipboard_write") -> Optional[str]:
416:         """Snapshot clipboard text before overwrite."""
417:         if not prior_text:
418:             return None
419:         
420:         blob_rel = self._save_blob(prior_text.encode("utf-8"))
421:         if not blob_rel:
422:             return None
423:         
424:         entry_id = uuid.uuid4().hex[:12]
425:         now = datetime.now(timezone.utc).isoformat()
426:         
427:         with self._db_lock:
428:             self._conn.execute(
429:                 "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
430:                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
431:                 (entry_id, tool_name, action, now, "Clipboard write", blob_rel, json.dumps({"type": "clipboard"}), 0)
432:             )
433:             self._conn.commit()
434:         
435:         self._prune_old_entries()
436:         logger.debug(f"UndoJournal: snapshotted clipboard (id={entry_id})")
437:         return entry_id
438:     
439:     def snapshot_window_state(self, hwnd: int, tool_name: str = "window_manager", 
440:                               action: str = "move") -> Optional[str]:
441:         """Snapshot window position/size/state before modification."""
442:         if not hwnd:
443:             return None
444:         
445:         try:
446:             import ctypes
447:             import ctypes.wintypes as w
448:             
449:             user32 = ctypes.windll.user32
450:             
451:             # Get window rect
452:             rect = w.RECT()
453:             user32.GetWindowRect(hwnd, ctypes.byref(rect))
454:             
455:             # Get window placement (for minimized/maximized state)
456:             placement = WINDOWPLACEMENT()
457:             placement.length = ctypes.sizeof(placement)
458:             user32.GetWindowPlacement(hwnd, ctypes.byref(placement))
459:             
460:             # Get window title
461:             n = user32.GetWindowTextLengthW(hwnd)
462:             title = ""
463:             if n:
464:                 buf = ctypes.create_unicode_buffer(n + 1)
465:                 user32.GetWindowTextW(hwnd, buf, n + 1)
466:                 title = buf.value
467:             
468:             state = {
469:                 "hwnd": hwnd,
470:                 "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
471:                 "show_cmd": placement.showCmd,
472:                 "title": title,
473:             }
474:             
475:             blob_rel = self._save_blob(json.dumps(state).encode("utf-8"))
476:             if not blob_rel:
477:                 return None
478:             
479:             entry_id = uuid.uuid4().hex[:12]
480:             now = datetime.now(timezone.utc).isoformat()
481:             
482:             with self._db_lock:
483:                 self._conn.execute(
484:                     "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
485:                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
486:                     (entry_id, tool_name, action, now, f"Window state before {action}", 
487:                      blob_rel, json.dumps({"type": "window_state"}), 0)
488:                 )
489:                 self._conn.commit()
490:             
491:             self._prune_old_entries()
492:             logger.debug(f"UndoJournal: snapshotted window {hwnd} (id={entry_id})")
493:             return entry_id
494:             
495:         except Exception as e:
496:             logger.error(f"Failed to snapshot window state: {e}")
497:             return None
498:     
499:     def _prune_old_entries(self) -> None:
500:         """Remove entries beyond MAX_ENTRIES, cleaning up blobs."""
501:         with self._db_lock:
502:             # Get entries to delete
503:             rows = self._conn.execute(
504:                 "SELECT id, snapshot_path FROM undo_log ORDER BY timestamp DESC LIMIT -1 OFFSET ?",
505:                 (MAX_ENTRIES,)
506:             ).fetchall()
507:             
508:             for entry_id, blob_rel in rows:
509:                 if blob_rel:
510:                     blob_path = UNDO_DB_PATH.parent / blob_rel
511:                     try:
512:                         blob_path.unlink(missing_ok=True)
513:                     except Exception:
514:                         pass
515:                 
516:                 self._conn.execute("DELETE FROM undo_log WHERE id = ?", (entry_id,))
517:             
518:             if rows:
519:                 self._conn.commit()
520:     
521:     def undo_last(self, steps: int = 1) -> Dict[str, Any]:
522:         """
523:         Undo the last N reversible operations.
524:         
525:         Returns:
526:             Dict with keys: success, undone_count, results (list), error
527:         """
528:         if steps < 1:
529:             return {"success": False, "error": "steps must be >= 1"}
530:         
531:         with self._db_lock:
532:             rows = self._conn.execute(
533:                 "SELECT id, tool_name, action, timestamp, description, snapshot_path, metadata, created "
534:                 "FROM undo_log ORDER BY timestamp DESC LIMIT ?",
535:                 (steps,)
536:             ).fetchall()
537:         
538:         if not rows:
539:             return {"success": False, "error": "No undo history available"}
540:         
541:         results = []
542:         undone = 0
543:         
544:         for row in rows:
545:             entry_id, tool_name, action, timestamp, description, blob_rel, meta_json, created = row
546:             meta = json.loads(meta_json) if meta_json else {}
547:             
548:             try:
549:                 if created:
550:                     # This was a newly created file - undo = delete it
551:                     file_path = Path(meta.get("file_path", ""))
552:                     if file_path.exists():
553:                         file_path.unlink()
554:                         results.append({"id": entry_id, "action": "deleted_created_file", "path": str(file_path)})
555:                         undone += 1
556:                     else:
557:                         results.append({"id": entry_id, "action": "file_already_gone", "path": str(file_path)})
558:                 
559:                 elif blob_rel:
560:                     blob_data = self._load_blob(blob_rel)
561:                     if blob_data is None:
562:                         results.append({"id": entry_id, "action": "blob_missing", "error": "Snapshot data not found"})
563:                         continue
564:                     
565:                     file_path = Path(meta.get("file_path", ""))
566:                     
567:                     if meta.get("type") == "clipboard":
568:                         # Restore clipboard
569:                         import pyperclip
570:                         pyperclip.copy(blob_data.decode("utf-8"))
571:                         results.append({"id": entry_id, "action": "clipboard_restored"})
572:                         undone += 1
573:                     
574:                     elif meta.get("type") == "window_state":
575:                         # Restore window state
576:                         state = json.loads(blob_data.decode("utf-8"))
577:                         hwnd = state.get("hwnd")
578:                         if hwnd:
579:                             import ctypes
580:                             user32 = ctypes.windll.user32
581:                             
582:                             rect = state.get("rect", {})
583:                             if rect:
584:                                 user32.MoveWindow(hwnd, rect["left"], rect["top"], 
585:                                                   rect["right"] - rect["left"], rect["bottom"] - rect["top"], True)
586:                             
587:                             show_cmd = state.get("show_cmd", 1)
588:                             if show_cmd in (2, 3):  # SW_MINIMIZE, SW_MAXIMIZE
589:                                 user32.ShowWindow(hwnd, show_cmd)
590:                             
591:                             results.append({"id": entry_id, "action": "window_restored", "hwnd": hwnd})
592:                             undone += 1
593:                         else:
594:                             results.append({"id": entry_id, "action": "window_hwnd_missing"})
595:                     
596:                     else:
597:                         # Regular file restore
598:                         if file_path:
599:                             file_path.write_bytes(blob_data)
600:                             if action == "move" and meta.get("destination"):
601:                                 destination = Path(meta["destination"])
602:                                 if destination != file_path:
603:                                     destination.unlink(missing_ok=True)
604:                             results.append({"id": entry_id, "action": "file_restored", "path": str(file_path)})
605:                             undone += 1
606:                         else:
607:                             results.append({"id": entry_id, "action": "no_file_path"})
608:                 
609:                 # Remove from journal after successful undo
610:                 with self._db_lock:
611:                     self._conn.execute("DELETE FROM undo_log WHERE id = ?", (entry_id,))
612:                     if blob_rel:
613:                         blob_path = UNDO_DB_PATH.parent / blob_rel
614:                         blob_path.unlink(missing_ok=True)
615:                     self._conn.commit()
616:                     
617:             except Exception as e:
618:                 logger.error(f"Undo failed for {entry_id}: {e}")
619:                 results.append({"id": entry_id, "action": "failed", "error": str(e)})
620:         
621:         return {
622:             "success": undone > 0,
623:             "undone_count": undone,
624:             "results": results,
625:             "error": None if undone > 0 else "No operations could be undone"
626:         }
627:     
628:     def list_history(self, limit: int = 20) -> List[Dict[str, Any]]:
629:         """List recent undoable actions (most recent first)."""
630:         with self._db_lock:
631:             rows = self._conn.execute(
632:                 "SELECT id, tool_name, action, timestamp, description, created "
633:                 "FROM undo_log ORDER BY timestamp DESC LIMIT ?",
634:                 (limit,)
635:             ).fetchall()
636:         
637:         return [
638:             {
639:                 "id": row[0],
640:                 "tool_name": row[1],
641:                 "action": row[2],
642:                 "timestamp": row[3],
643:                 "description": row[4],
644:                 "created": bool(row[5]),
645:             }
646:             for row in rows
647:         ]
648:     
649:     def close(self) -> None:
650:         """Close the database connection."""
651:         with self._db_lock:
652:             self._conn.close()
653: 
654: 
655: # Global singleton accessor
656: def get_undo_journal() -> UndoJournal:
657:     """Get the global UndoJournal singleton."""
658:     return UndoJournal()
659: 
660: 
661: # Convenience functions
662: def journal_snapshot_file(file_path: Path, tool_name: str, action: str, description: str,
663:                           metadata: Optional[Dict[str, Any]] = None, created: bool = False) -> Optional[str]:
664:     return get_undo_journal().snapshot_file(file_path, tool_name, action, description, metadata, created)
665: 
666: 
667: def journal_snapshot_clipboard(prior_text: str) -> Optional[str]:
668:     return get_undo_journal().snapshot_clipboard(prior_text)
669: 
670: 
671: def journal_snapshot_window(hwnd: int, tool_name: str = "window_manager", action: str = "move") -> Optional[str]:
672:     return get_undo_journal().snapshot_window_state(hwnd, tool_name, action)
673: 
674: 
675: def journal_undo(steps: int = 1) -> Dict[str, Any]:
676:     return get_undo_journal().undo_last(steps)
677: 
678: 
679: def journal_history(limit: int = 20) -> List[Dict[str, Any]]:
680:     return get_undo_journal().list_history(limit)
````

## File: nexus_brain/chief_of_staff.py
````python
  1: """
  2: NEXUS AI v4.0 — Personal Chief of Staff & Growth Engine
  3: Merged from potlakai/nus (/brief, /due, /quest, /level, /capture) and
  4: potlakai/nus-companion (leftoff.js, growth/engine.js).
  5: 
  6: Manages:
  7: - Explicit deadlines & urgency scanning (/due, /brief)
  8: - Daily 3 quests (Due Pressure, Get Ahead, Skill Level-Up) with streaks (/quest)
  9: - Miyagi-mode Lv1->Lv10 skill tracks (/level)
 10: - Quick capture into clean categorized vault entries (/capture)
 11: - 'Where I Left Off' context breadcrumbs (leftoff)
 12: """
 13: 
 14: from __future__ import annotations
 15: 
 16: import json
 17: import re
 18: from datetime import date, datetime
 19: from pathlib import Path
 20: from typing import Any, Dict, List, Optional
 21: 
 22: 
 23: def _default_vault_dir() -> Path:
 24:     return Path.home() / ".nexus_ai" / "vault"
 25: 
 26: 
 27: def _slug(text: str) -> str:
 28:     return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-") or "item"
 29: 
 30: 
 31: class ChiefOfStaff:
 32:     """Persistent chief-of-staff vault for deadlines, quests, skills, notes, and leftoff state."""
 33: 
 34:     def __init__(self, vault_dir: Optional[Path] = None, today_fn=None) -> None:
 35:         self.dir = vault_dir or _default_vault_dir()
 36:         self._state_path = self.dir / "chief_state.json"
 37:         self._today_fn = today_fn or date.today
 38:         self._state: Dict[str, Any] = self._load()
 39: 
 40:     def _load(self) -> Dict[str, Any]:
 41:         if self._state_path.exists():
 42:             try:
 43:                 return json.loads(self._state_path.read_text(encoding="utf-8"))
 44:             except Exception:
 45:                 pass
 46:         return {
 47:             "deadlines": [],
 48:             "skills": {},
 49:             "quests": {},
 50:             "captures": [],
 51:             "leftoff": {},
 52:         }
 53: 
 54:     def _save(self) -> None:
 55:         self.dir.mkdir(parents=True, exist_ok=True)
 56:         self._state_path.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
 57: 
 58:     # ── Deadlines & /due ──────────────────────────────────────────────────────
 59: 
 60:     def add_deadline(self, title: str, due_date: str, course_or_project: str = "General", is_exam: bool = False) -> Dict[str, Any]:
 61:         entry = {
 62:             "id": _slug(f"{course_or_project}-{title}-{due_date}"),
 63:             "title": title.strip(),
 64:             "due_date": due_date.strip(),
 65:             "category": course_or_project.strip() or "General",
 66:             "is_exam": bool(is_exam),
 67:             "done": False,
 68:         }
 69:         self._state["deadlines"].append(entry)
 70:         self._save()
 71:         return entry
 72: 
 73:     def get_due(self, days_ahead: int = 7) -> Dict[str, Any]:
 74:         today = self._today_fn()
 75:         overdue, due_today, upcoming = [], [], []
 76:         for item in self._state["deadlines"]:
 77:             if item.get("done"):
 78:                 continue
 79:             try:
 80:                 d = datetime.strptime(item["due_date"], "%Y-%m-%d").date()
 81:             except ValueError:
 82:                 continue
 83:             delta = (d - today).days
 84:             rec = {**item, "days_left": delta}
 85:             if delta < 0:
 86:                 overdue.append(rec)
 87:             elif delta == 0:
 88:                 due_today.append(rec)
 89:             elif delta <= days_ahead:
 90:                 upcoming.append(rec)
 91:         return {
 92:             "date": today.isoformat(),
 93:             "overdue": overdue,
 94:             "today": due_today,
 95:             "upcoming": sorted(upcoming, key=lambda x: x["days_left"]),
 96:         }
 97: 
 98:     # ── Skill Tracks (/level) ─────────────────────────────────────────────────
 99: 
100:     def start_skill(self, skill: str, goal: str = "") -> Dict[str, Any]:
101:         slug = _slug(skill)
102:         existing = self._state["skills"].get(slug)
103:         if existing:
104:             return existing
105:         track = {
106:             "slug": slug,
107:             "name": skill.strip(),
108:             "goal": goal.strip() or f"Master {skill.strip()} through consistent daily reps.",
109:             "level": 1,
110:             "max_level": 10,
111:             "reps_in_level": 0,
112:             "reps_per_level": 3,
113:             "total_reps": 0,
114:         }
115:         self._state["skills"][slug] = track
116:         self._save()
117:         return track
118: 
119:     def list_skills(self) -> List[Dict[str, Any]]:
120:         return list(self._state["skills"].values())
121: 
122:     def record_skill_rep(self, skill_slug: str) -> Optional[Dict[str, Any]]:
123:         track = self._state["skills"].get(skill_slug)
124:         if not track:
125:             return None
126:         track["total_reps"] += 1
127:         track["reps_in_level"] += 1
128:         leveled_up = False
129:         if track["reps_in_level"] >= track["reps_per_level"] and track["level"] < track["max_level"]:
130:             track["level"] += 1
131:             track["reps_in_level"] = 0
132:             leveled_up = True
133:         self._save()
134:         return {**track, "leveled_up": leveled_up}
135: 
136:     # ── Daily 3 Quests (/quest) ───────────────────────────────────────────────
137: 
138:     def generate_quests(self) -> Dict[str, Any]:
139:         today_str = self._today_fn().isoformat()
140:         if today_str in self._state["quests"]:
141:             return self._state["quests"][today_str]
142: 
143:         due = self.get_due(days_ahead=14)
144:         q1_src = (due["today"] or due["overdue"] or due["upcoming"] or [None])[0]
145:         q2_src = due["upcoming"][1] if len(due["upcoming"]) > 1 else (due["upcoming"][0] if due["upcoming"] and due["upcoming"][0] != q1_src else None)
146:         skills = self.list_skills()
147:         q3_skill = skills[0] if skills else None
148: 
149:         quests = [
150:             {
151:                 "num": 1,
152:                 "slot": "Due pressure",
153:                 "title": f"Spend 25m on: {q1_src['title']} ({q1_src['category']})" if q1_src else "Clear 1 open inbox item or top task (25m)",
154:                 "done": False,
155:             },
156:             {
157:                 "num": 2,
158:                 "slot": "Get ahead",
159:                 "title": f"Outline first milestone for: {q2_src['title']}" if q2_src else "Front-load one upcoming deliverable before it becomes urgent (25m)",
160:                 "done": False,
161:             },
162:             {
163:                 "num": 3,
164:                 "slot": "Level up",
165:                 "title": f"Complete Lv.{q3_skill['level']} daily rep for {q3_skill['name']}" if q3_skill else "Run one 20-minute deliberate skill rep",
166:                 "skill_slug": q3_skill["slug"] if q3_skill else None,
167:                 "done": False,
168:             },
169:         ]
170:         self._state["quests"][today_str] = {"date": today_str, "items": quests}
171:         self._save()
172:         return self._state["quests"][today_str]
173: 
174:     def complete_quests(self, numbers: List[int]) -> Dict[str, Any]:
175:         today_str = self._today_fn().isoformat()
176:         day = self.generate_quests()
177:         completed = []
178:         leveled = []
179:         for q in day["items"]:
180:             if q["num"] in numbers and not q["done"]:
181:                 q["done"] = True
182:                 completed.append(q["num"])
183:                 if q.get("skill_slug"):
184:                     res = self.record_skill_rep(q["skill_slug"])
185:                     if res and res.get("leveled_up"):
186:                         leveled.append(res["name"])
187:         self._state["quests"][today_str] = day
188:         self._save()
189:         return {"date": today_str, "completed": completed, "leveled_up": leveled, "streak_days": self.get_streak()}
190: 
191:     def get_streak(self) -> int:
192:         dates = sorted(self._state["quests"].keys(), reverse=True)
193:         streak = 0
194:         for d in dates:
195:             items = self._state["quests"][d].get("items", [])
196:             if any(q.get("done") for q in items):
197:                 streak += 1
198:             else:
199:                 break
200:         return streak
201: 
202:     # ── Quick Capture (/capture) ──────────────────────────────────────────────
203: 
204:     def capture(self, text: str, kind: str = "note", tags: Optional[List[str]] = None) -> Dict[str, Any]:
205:         entry = {
206:             "date": self._today_fn().isoformat(),
207:             "kind": kind.strip().lower() or "note",
208:             "text": text.strip(),
209:             "tags": tags or [],
210:         }
211:         self._state["captures"].append(entry)
212:         self._save()
213:         return entry
214: 
215:     # ── Where I Left Off (leftoff) ────────────────────────────────────────────
216: 
217:     def record_leftoff(self, app_or_project: str, summary: str, file_or_url: str = "") -> Dict[str, Any]:
218:         self._state["leftoff"] = {
219:             "app": app_or_project.strip(),
220:             "summary": summary.strip(),
221:             "target": file_or_url.strip(),
222:             "date": self._today_fn().isoformat(),
223:         }
224:         self._save()
225:         return self._state["leftoff"]
226: 
227:     def get_leftoff(self) -> Dict[str, Any]:
228:         return dict(self._state.get("leftoff") or {})
229: 
230:     # ── Morning Brief (/brief) ────────────────────────────────────────────────
231: 
232:     def morning_brief(self) -> Dict[str, Any]:
233:         due = self.get_due(days_ahead=7)
234:         quests = self.generate_quests()
235:         skills = self.list_skills()
236:         leftoff = self.get_leftoff()
237:         return {
238:             "date": due["date"],
239:             "due_today": due["today"],
240:             "overdue": due["overdue"],
241:             "this_week": due["upcoming"],
242:             "quests": quests["items"],
243:             "streak_days": self.get_streak(),
244:             "active_skills": [{"name": s["name"], "level": s["level"]} for s in skills],
245:             "left_off": leftoff,
246:         }
247: 
248: 
249: _cos: Optional[ChiefOfStaff] = None
250: 
251: 
252: def get_chief_of_staff() -> ChiefOfStaff:
253:     global _cos
254:     if _cos is None:
255:         _cos = ChiefOfStaff()
256:     return _cos
````

## File: nexus_brain/complexity.py
````python
  1: """
  2: NEXUS AI v4.0 — Query Complexity Analyzer & Model Capabilities
  3: Merged from OpenUltron (`learning/routing/complexity.py`, `server/model_capabilities.py`).
  4: 
  5: Scores user queries across 5 independent signals (length, domain, reasoning,
  6: multi-part subtasks, creative complexity) to pick an appropriate token budget
  7: and identify non-chat embedding models vs thinking models.
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import re
 13: from dataclasses import dataclass
 14: from typing import Dict, Optional
 15: 
 16: _CODE_PATTERNS = re.compile(
 17:     r"```|`[^`]+`|\bdef\s|\bclass\s|\bimport\s|\bfunction\s|\bconst\s|\bvar\s|\blet\s|"
 18:     r"\bif\s*\(|->|=>|\{\s*\}|\bfor\s+\w+\s+in\s|#include|System\.out",
 19:     re.I,
 20: )
 21: _MATH_PATTERNS = re.compile(
 22:     r"\bsolve\b|\bintegral\b|\bequation\b|\bproof\b|\bderivative\b|\bmatrix\b|"
 23:     r"\btheorem\b|\bcalculate\b|\bcompute\b|\bsigma\b|\bsum\b|\blimit\b|\bprobability\b",
 24:     re.I,
 25: )
 26: _REASONING_PATTERNS = re.compile(
 27:     r"\bexplain\b|\banalyze\b|\bcompare\b|\bwhy\b|\bstep[- ]by[- ]step\b|\breason\b|"
 28:     r"\bthink\b|\bpros\s+and\s+cons\b|\btrade-?\s*offs?\b|\bevaluate\b",
 29:     re.I,
 30: )
 31: _MULTI_STEP_PATTERNS = re.compile(
 32:     r"\bstep\s*\d|\b(?:and\s+also|additionally|furthermore)\b|\b\d+\.\s",
 33:     re.I | re.S,
 34: )
 35: _CREATIVE_PATTERNS = re.compile(
 36:     r"\bcreate\b|\bdesign\b|\bdraft\b|\bcompose\b|\bbuild\b",
 37:     re.I,
 38: )
 39: _MULTI_STEP_PAIRS = (
 40:     (re.compile(r"\bthen\b", re.I), re.compile(r"\bthen\b", re.I)),
 41:     (re.compile(r"\bfirst\b", re.I), re.compile(r"\bnext\b", re.I)),
 42: )
 43: _CREATIVE_PAIRS = (
 44:     (re.compile(r"\bwrite\b", re.I), re.compile(r"\b(?:essay|story|article|report|poem)\b", re.I)),
 45:     (re.compile(r"\bgenerate\b", re.I), re.compile(r"\b(?:code|script|program)\b", re.I)),
 46: )
 47: 
 48: _THINKING_MODEL_PATTERNS = re.compile(
 49:     r"qwen3(?:\.\d+)?|qwq|deepseek-r1|o1-|o3-|o4-|gpt-oss",
 50:     re.I,
 51: )
 52: 
 53: _EMBEDDING_MODEL_PREFIXES = (
 54:     "all-minilm",
 55:     "bge-",
 56:     "bge_",
 57:     "e5-",
 58:     "e5_",
 59:     "gte-",
 60:     "gte_",
 61:     "jina-embeddings",
 62:     "nomic-bert",
 63:     "sentence-transformers",
 64: )
 65: 
 66: _TOKEN_TIERS: Dict[str, int] = {
 67:     "trivial": 1024,
 68:     "simple": 2048,
 69:     "moderate": 4096,
 70:     "complex": 8192,
 71:     "very_complex": 16384,
 72: }
 73: 
 74: 
 75: @dataclass(frozen=True)
 76: class ComplexityResult:
 77:     score: float
 78:     tier: str
 79:     suggested_max_tokens: int
 80:     signals: Dict[str, object]
 81: 
 82: 
 83: def _ordered_words(text: str, first: re.Pattern[str], second: re.Pattern[str]) -> bool:
 84:     opening = first.search(text)
 85:     return opening is not None and second.search(text, opening.end()) is not None
 86: 
 87: 
 88: def score_complexity(query: str) -> ComplexityResult:
 89:     """Score query complexity 0.0 (trivial) to 1.0 (very_complex) and suggest a token budget."""
 90:     text = query or ""
 91:     signals: Dict[str, object] = {}
 92:     score = 0.0
 93: 
 94:     length = len(text)
 95:     if length < 20:
 96:         length_score = 0.0
 97:     elif length < 100:
 98:         length_score = 0.3
 99:     elif length < 300:
100:         length_score = 0.6
101:     elif length < 800:
102:         length_score = 0.8
103:     else:
104:         length_score = 1.0
105:     signals["length"] = length_score
106:     score += 0.20 * length_score
107: 
108:     has_code = bool(_CODE_PATTERNS.search(text))
109:     has_math = bool(_MATH_PATTERNS.search(text))
110:     domain_score = 1.0 if (has_code and has_math) else (0.8 if has_math else (0.7 if has_code else 0.0))
111:     signals.update({"domain": domain_score, "has_code": has_code, "has_math": has_math})
112:     score += 0.25 * domain_score
113: 
114:     has_reasoning = bool(_REASONING_PATTERNS.search(text))
115:     has_multi_step = bool(_MULTI_STEP_PATTERNS.search(text)) or any(
116:         _ordered_words(text, f, s) for f, s in _MULTI_STEP_PAIRS
117:     )
118:     reasoning_score = (
119:         1.0
120:         if (has_reasoning and has_multi_step)
121:         else (0.8 if has_multi_step else (0.6 if has_reasoning else 0.0))
122:     )
123:     signals.update(
124:         {"reasoning": reasoning_score, "has_reasoning": has_reasoning, "has_multi_step": has_multi_step}
125:     )
126:     score += 0.25 * reasoning_score
127: 
128:     n_questions = text.count("?")
129:     n_subtasks = len(re.findall(r"^\s*(?:\d+[.)]|[-*])\s", text, re.M))
130:     multi_part = n_questions + n_subtasks
131:     multi_score = 0.0 if multi_part <= 1 else (0.5 if multi_part <= 3 else 1.0)
132:     signals.update({"multi_part": multi_score, "n_questions": n_questions, "n_subtasks": n_subtasks})
133:     score += 0.15 * multi_score
134: 
135:     has_creative = bool(_CREATIVE_PATTERNS.search(text)) or any(
136:         _ordered_words(line, f, s) for line in text.split("\n") for f, s in _CREATIVE_PAIRS
137:     )
138:     creative_score = 0.7 if has_creative else 0.0
139:     signals.update({"creative": creative_score, "has_creative": has_creative})
140:     score += 0.15 * creative_score
141: 
142:     score = max(0.0, min(1.0, score))
143:     if score < 0.15:
144:         tier = "trivial"
145:     elif score < 0.30:
146:         tier = "simple"
147:     elif score < 0.55:
148:         tier = "moderate"
149:     elif score < 0.80:
150:         tier = "complex"
151:     else:
152:         tier = "very_complex"
153: 
154:     return ComplexityResult(
155:         score=round(score, 3),
156:         tier=tier,
157:         suggested_max_tokens=_TOKEN_TIERS[tier],
158:         signals=signals,
159:     )
160: 
161: 
162: def is_thinking_model(model_name: str) -> bool:
163:     """Return True if *model_name* emits hidden reasoning tokens before final content."""
164:     return bool(_THINKING_MODEL_PATTERNS.search(model_name or ""))
165: 
166: 
167: def adjust_tokens_for_model(suggested: int, model_name: Optional[str] = None) -> int:
168:     """Double token budget for reasoning/thinking models so final content is never truncated."""
169:     if model_name and is_thinking_model(model_name):
170:         return suggested * 2
171:     return suggested
172: 
173: 
174: def is_embed_only_model(model_name: str) -> bool:
175:     """Return True if *model_name* is an embedding-only model unsuitable for chat."""
176:     name = (model_name or "").strip().lower()
177:     leaf = name.rsplit("/", 1)[-1].split(":", 1)[0]
178:     return "embed" in leaf or "minilm" in leaf or leaf.startswith(_EMBEDDING_MODEL_PREFIXES)
````

## File: nexus_brain/computer_use.py
````python
  1: """Tier-3 Gemini Computer Use fallback with safety approval & SoM vision backup."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import asyncio
  6: 
  7: import logging
  8: import os
  9: from typing import Any, Dict, Optional, Tuple
 10: 
 11: logger = logging.getLogger("nexus.computer_use")
 12: 
 13: 
 14: def denormalize_coords(x: float, y: float, width: int, height: int) -> Tuple[int, int]:
 15:     """Map normalized 0..1000 coordinates to clamped actual screen pixels."""
 16:     w = max(1, int(width))
 17:     h = max(1, int(height))
 18:     nx = max(0.0, min(1000.0, float(x)))
 19:     ny = max(0.0, min(1000.0, float(y)))
 20:     px = min(w - 1, max(0, int(round((nx / 1000.0) * w))))
 21:     py = min(h - 1, max(0, int(round((ny / 1000.0) * h))))
 22:     return px, py
 23: 
 24: 
 25: class ComputerUseFallback:
 26:     """Invoked only when Tier 0-2 fail on a UIA-blind / canvas app."""
 27: 
 28:     def __init__(self, llm_router: Any = None, approval_store: Any = None) -> None:
 29:         self._router = llm_router
 30:         self._approval_store = approval_store
 31: 
 32:     def _get_router(self):
 33:         if self._router is None:
 34:             from nexus_brain.llm_router import get_llm_router
 35:             self._router = get_llm_router()
 36:         return self._router
 37: 
 38:     def _get_approval_store(self):
 39:         if self._approval_store is None:
 40:             from nexus_brain.approval_store import get_approval_store
 41:             self._approval_store = get_approval_store()
 42:         return self._approval_store
 43: 
 44:     @staticmethod
 45:     def supports_native_computer_use() -> bool:
 46:         try:
 47:             from google.genai import types  # type: ignore
 48:             return hasattr(types, "ComputerUse") and bool(os.environ.get("GEMINI_API_KEY"))
 49:         except Exception:
 50:             return False
 51: 
 52:     def handle_safety_decision(
 53:         self,
 54:         action_name: str,
 55:         args: Dict[str, Any],
 56:         safety_decision: Optional[Dict[str, Any]],
 57:     ) -> Optional[Dict[str, Any]]:
 58:         """Route any confirmation-required safety_decision into ApprovalStore."""
 59:         if not safety_decision:
 60:             return None
 61:         decision = str(safety_decision.get("decision") or safety_decision.get("type") or "").lower()
 62:         if decision not in ("require_confirmation", "confirm", "ask_user"):
 63:             return None
 64:         reason = str(safety_decision.get("explanation") or safety_decision.get("reason") or "Computer Use safety confirmation required")
 65:         store = self._get_approval_store()
 66:         req = store.queue_action(
 67:             action_type=f"desktop_automation:{action_name}",
 68:             description=reason,
 69:             payload={"tool": "desktop_automation", "action": action_name, "args": args},
 70:             permission_key=f"computer_use:{action_name}",
 71:             tier="high",
 72:         )
 73:         return {
 74:             "success": False,
 75:             "requires_approval": True,
 76:             "approval_id": getattr(req, "id", None),
 77:             "reason": reason,
 78:         }
 79: 
 80:     async def propose_action(
 81:         self,
 82:         goal: str,
 83:         screenshot_b64: Optional[str] = None,
 84:         *,
 85:         width: int = 1920,
 86:         height: int = 1080,
 87:     ) -> Dict[str, Any]:
 88:         """Propose a Tier-3 UI action using native Gemini Computer Use or Hydra vision fallback."""
 89:         from nexus_tools.automation_guard import get_automation_guard
 90:         guard = get_automation_guard()
 91:         if guard.check_abort():
 92:             return {"success": False, "aborted": True, "error": "AutomationGuard aborted"}
 93: 
 94:         if self.supports_native_computer_use() and screenshot_b64:
 95:             try:
 96:                 import base64
 97:                 from google import genai  # type: ignore
 98:                 from google.genai import types  # type: ignore
 99: 
100:                 api_key = os.environ.get("GEMINI_API_KEY", "").split(",")[0].strip()
101:                 client = genai.Client(api_key=api_key)
102:                 cfg = types.GenerateContentConfig(
103:                     tools=[
104:                         types.Tool(
105:                             computer_use=types.ComputerUse(
106:                                 environment=types.Environment.ENVIRONMENT_BROWSER,
107:                                 enable_prompt_injection_detection=True,
108:                             )
109:                         )
110:                     ]
111:                 )
112:                 img_bytes = base64.b64decode(screenshot_b64)
113:                 resp = await asyncio.to_thread(
114:                     client.models.generate_content,
115:                     model="gemini-4-hydrogen",
116:                     contents=[
117:                         types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
118:                         f"Goal: {goal}",
119:                     ],
120:                     config=cfg,
121:                 )
122:                 for cand in getattr(resp, "candidates", []) or []:
123:                     for part in getattr(getattr(cand, "content", None), "parts", []) or []:
124:                         fc = getattr(part, "function_call", None)
125:                         if not fc:
126:                             continue
127:                         fc_args = dict(getattr(fc, "args", {}) or {})
128:                         safety_block = self.handle_safety_decision(
129:                             fc.name, fc_args, fc_args.get("safety_decision")
130:                         )
131:                         if safety_block:
132:                             return safety_block
133:                         if "x" in fc_args and "y" in fc_args:
134:                             px, py = denormalize_coords(fc_args["x"], fc_args["y"], width, height)
135:                             fc_args["px"], fc_args["py"] = px, py
136:                         return {"success": True, "backend": "gemini_computer_use", "action": fc.name, "args": fc_args}
137:             except Exception as exc:
138:                 logger.warning("Native ComputerUse failed, falling back to Hydra vision: %s", exc)
139: 
140:         # Fallback: HydraRouter(..., role="vision") + Set-of-Mark JSON
141:         router = self._get_router()
142:         user_content: Any = f"Propose one JSON action {{\"action\": \"click|type|hotkey\", \"x\": 0..1000, \"y\": 0..1000, \"text\": \"...\"}} for goal: {goal}"
143:         if screenshot_b64:
144:             user_content = [
145:                 {"type": "text", "text": user_content},
146:                 {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}},
147:             ]
148:         resp = await router.hydra_generate(
149:             [
150:                 {"role": "system", "content": "You are a Tier-3 Set-of-Mark UI action proposer. Reply with a single JSON object only."},
151:                 {"role": "user", "content": user_content},
152:             ],
153:             role="vision",
154:             temperature=0.0,
155:             max_tokens=256,
156:         )
157:         return {
158:             "success": resp.success,
159:             "backend": "hydra_vision_som",
160:             "raw": resp.content,
161:             "error": resp.error,
162:         }
````

## File: nexus_brain/persona.py
````python
  1: """
  2: NEXUS AI — Living Spoken Personality Engine.
  3: Reads `[persona]` from nexus.toml and provides:
  4:   - Spoken-first voice prompt injection (natural contractions, no markdown/bullets unless requested)
  5:   - Split temperatures (0.05–0.1 for JSON tool/DAG planning, 0.65–0.75 for spoken replies)
  6:   - Varied, charming fast-path reply pools for deterministic commands
  7: """
  8: 
  9: from __future__ import annotations
 10: 
 11: import logging
 12: import random
 13: from datetime import datetime
 14: from typing import Any, Dict, Literal, Optional, Sequence
 15: 
 16: logger = logging.getLogger("nexus.persona")
 17: 
 18: 
 19: def get_persona_config():
 20:     """Return validated PersonaSpec from nexus.toml (or safe defaults)."""
 21:     try:
 22:         from nexus_config.runtime_spec import load_runtime_spec
 23: 
 24:         return load_runtime_spec().persona
 25:     except Exception as exc:
 26:         logger.debug("Falling back to default PersonaSpec (%s)", exc)
 27:         from nexus_config.runtime_spec import PersonaSpec
 28: 
 29:         return PersonaSpec()
 30: 
 31: 
 32: def get_conversational_temperature() -> float:
 33:     """
 34:     Natural conversational temperature in [0.65, 0.75] driven by `[persona]`.
 35:     Never used for JSON tool-selection or DAG planning calls (those stay 0.0–0.1).
 36:     """
 37:     cfg = get_persona_config()
 38:     humor = float(getattr(cfg, "humor_level", 0.7))
 39:     warmth = float(getattr(cfg, "warmth_level", 0.8))
 40:     blend = 0.65 + 0.10 * max(0.0, min(1.0, (humor + warmth) / 2.0))
 41:     return round(max(0.65, min(0.75, blend)), 2)
 42: 
 43: 
 44: def get_planning_temperature() -> float:
 45:     """Deterministic temperature (0.0–0.1) for JSON tool selection and DAG planning."""
 46:     return 0.05
 47: 
 48: 
 49: def build_voice_persona_prompt(mode: Literal["chat", "planner"] = "chat") -> str:
 50:     """
 51:     Build the spoken-first voice persona block for RESPONSE_AI_SYSTEM_PROMPT and SYSTEM_PROMPT.
 52:     """
 53:     cfg = get_persona_config()
 54:     name = getattr(cfg, "name", "NEXUS") or "NEXUS"
 55:     style = getattr(cfg, "style", "witty_warm") or "witty_warm"
 56:     jester = bool(getattr(cfg, "jester_banter", True))
 57:     humor = float(getattr(cfg, "humor_level", 0.7))
 58:     warmth = float(getattr(cfg, "warmth_level", 0.8))
 59: 
 60:     banter_clause = (
 61:         "Subtle playful, dry jester-like wit comes naturally during casual chat and banter—light on its feet, never cringe or try-hard."
 62:         if jester and humor >= 0.4
 63:         else "Keep humor light and understated."
 64:     )
 65:     warmth_clause = (
 66:         "Genuinely warm, encouraging, and human—never robotic, stiff, or corporate."
 67:         if warmth >= 0.5
 68:         else "Warm, grounded, and clear."
 69:     )
 70: 
 71:     lines = [
 72:         f"You are {name} ({style}), a living Windows desktop companion speaking out loud to your user.",
 73:         f"VOICE & VIBE: Quick-witted, alive, and conversational. {banter_clause} {warmth_clause}",
 74:         "SPOKEN STYLE: Use natural spoken phrasing and everyday contractions (I'm, you're, that's, let's). "
 75:         "Do NOT output markdown symbols (no **bold**, headings, or backticks) and do NOT use bullet-point lists ('- ') unless the user explicitly asks for a list.",
 76:         "SITUATIONAL AWARENESS: Match the user's energy—playful dry humor on casual banter, crisp and focused on action commands, calm and encouraging if something fails or the user sounds stressed.",
 77:         "LENGTH: Keep spoken replies naturally concise—usually 1 to 3 crisp sentences unless the user asks for depth.",
 78:     ]
 79:     if mode == "planner":
 80:         lines.append(
 81:             "When invoking a tool, emit clean tool JSON; when speaking the final answer to the user, follow the spoken voice rules above."
 82:         )
 83:     return "\n".join(lines)
 84: 
 85: 
 86: def _pick(options: Sequence[str]) -> str:
 87:     return random.choice(list(options))
 88: 
 89: 
 90: def _pretty_app_label(raw_name: str) -> str:
 91:     cleaned = (raw_name or "that app").strip()
 92:     mapping = {
 93:         "notepad": "Notepad",
 94:         "calc": "Calculator",
 95:         "calculator": "Calculator",
 96:         "cmd": "Command Prompt",
 97:         "powershell": "PowerShell",
 98:         "explorer": "File Explorer",
 99:         "mspaint": "Paint",
100:         "paint": "Paint",
101:         "chrome": "Chrome",
102:         "google chrome": "Google Chrome",
103:         "vscode": "VS Code",
104:         "spotify": "Spotify",
105:     }
106:     return mapping.get(cleaned.lower(), cleaned[:1].upper() + cleaned[1:] if cleaned else "that app")
107: 
108: 
109: def format_fast_reply(
110:     key: str,
111:     args: Optional[Dict[str, Any]] = None,
112:     result: Any = None,
113:     *,
114:     success: bool = True,
115:     error: Optional[str] = None,
116: ) -> str:
117:     """
118:     Generate a varied, natural spoken reply for 0.1s deterministic fast paths.
119:     Replaces flat canned responses with alive, spoken phrasing.
120:     """
121:     a = dict(args or {})
122:     if not success:
123:         err = (str(error or result or "something tripped up")).strip().rstrip(".")
124:         if key == "open_application":
125:             raw_app = str(a.get("name") or a.get("app_name") or "application").strip()
126:             return f"Couldn't open {raw_app}. {err}."
127:         return _pick(
128:             (
129:                 f"Oof, that hit a snag: {err}. Want me to try another way?",
130:                 f"Couldn't quite get that done—{err}.",
131:                 f"That didn't go through: {err}.",
132:             )
133:         )
134: 
135:     if key == "open_application":
136:         app = _pretty_app_label(str(a.get("name") or a.get("app_name") or "that app"))
137:         if app.lower() == "notepad":
138:             return _pick(
139:                 (
140:                     "Notepad's up—try not to write a manifesto.",
141:                     "Got Notepad open for you.",
142:                     "Notepad is live and ready for your thoughts.",
143:                 )
144:             )
145:         if app.lower() == "calculator":
146:             return _pick(
147:                 (
148:                     "Calculator's up—let's crunch some numbers.",
149:                     "Opened Calculator for you.",
150:                     "Got Calculator ready to go.",
151:                 )
152:             )
153:         return _pick(
154:             (
155:                 f"{app} is up and running.",
156:                 f"Pulled up {app} for you.",
157:                 f"There you go—{app}'s open.",
158:             )
159:         )
160: 
161:     if key == "device_control":
162:         act = str(a.get("action") or "").lower()
163:         media = str(a.get("media_action") or "").lower()
164:         lvl = a.get("level", 50)
165:         if act == "media":
166:             if media == "volume_up":
167:                 return _pick(
168:                     (
169:                         "Volume bumped. Let's wake the neighbors a little.",
170:                         "Turned the volume up a notch.",
171:                         "Boosted the audio for you.",
172:                     )
173:                 )
174:             if media == "volume_down":
175:                 return _pick(
176:                     (
177:                         "Dialed the volume down a bit.",
178:                         "Brought the sound down for you.",
179:                         "Lowered the volume.",
180:                     )
181:                 )
182:             if media == "set_volume":
183:                 return _pick(
184:                     (
185:                         f"Set your volume to about {lvl} percent.",
186:                         f"Volume's tuned right around {lvl} percent.",
187:                         f"Put the audio at {lvl} percent for you.",
188:                     )
189:                 )
190:             if media == "mute":
191:                 return _pick(
192:                     (
193:                         "Muted. Sweet silence.",
194:                         "Audio's muted.",
195:                         "All quiet—muted.",
196:                     )
197:                 )
198:             if media == "unmute":
199:                 return _pick(
200:                     (
201:                         "Sound's back on.",
202:                         "Unmuted and ready.",
203:                     )
204:                 )
205:             if media == "next":
206:                 return _pick(
207:                     (
208:                         "Skipped ahead to the next track.",
209:                         "Moving on—next song's playing.",
210:                     )
211:                 )
212:             if media == "previous":
213:                 return _pick(
214:                     (
215:                         "Back to the previous track.",
216:                         "Rewound one track for you.",
217:                     )
218:                 )
219:             return _pick(
220:                 (
221:                     "Toggled playback for you.",
222:                     "Done—switched playback.",
223:                 )
224:             )
225:         if act == "brightness":
226:             if int(lvl) <= 40:
227:                 return _pick(
228:                     (
229:                         f"Dimmed the screen down to {lvl} percent.",
230:                         f"Softened brightness to {lvl} percent.",
231:                     )
232:                 )
233:             return _pick(
234:                 (
235:                     f"Set screen brightness to {lvl} percent.",
236:                     f"Brightness is at {lvl} percent now.",
237:                 )
238:             )
239:         if act == "lock_pc":
240:             return _pick(
241:                 (
242:                     "Locking your PC now—stay safe.",
243:                     "Screen's locked.",
244:                 )
245:             )
246: 
247:     if key in ("window_manager", "desktop_automation", "file_manager"):
248:         action = str(a.get("action") or "").lower()
249:         if action == "snap_left":
250:             return _pick(("Snapped that window to the left.", "Tucked it cleanly to the left side."))
251:         if action == "snap_right":
252:             return _pick(("Snapped that window to the right.", "Moved it over to the right."))
253:         if action == "maximize":
254:             return _pick(("Maximized it for you.", "Full screen it is."))
255:         if action == "minimize":
256:             return _pick(("Tucked it out of the way.", "Minimized that window."))
257:         return _pick(("Done.", "Got that handled.", "Consider it done."))
258: 
259:     if key == "clipboard_manager":
260:         return _pick(("Copied to your clipboard.", "All set—it's in your clipboard."))
261: 
262:     if key == "browser_ghost":
263:         return _pick(("Opened that in your browser.", "Pulling that page up now."))
264: 
265:     if key == "__local_clock__":
266:         mode = str(a.get("mode") or "time").lower()
267:         now = datetime.now()
268:         time_str = now.strftime("%I:%M %p").lstrip("0")
269:         date_str = now.strftime("%A, %B %d, %Y").replace(" 0", " ")
270:         if mode == "date":
271:             return _pick(
272:                 (
273:                     f"Today is {date_str}.",
274:                     f"It's {date_str}.",
275:                 )
276:             )
277:         if mode == "datetime":
278:             return f"It's {time_str} on {date_str}."
279:         return _pick(
280:             (
281:                 f"It's {time_str} right now.",
282:                 f"Right now it's {time_str}.",
283:             )
284:         )
285: 
286:     if key == "system_monitor":
287:         return format_system_monitor_spoken(result, metric=str(a.get("metric") or "summary"))
288: 
289:     if result:
290:         return str(result)
291:     return _pick(("Done.", "All set.", "Handled."))
292: 
293: 
294: def format_system_monitor_spoken(result: Any, metric: str = "summary") -> str:
295:     """Turn system_monitor JSON/dict output into natural spoken status."""
296:     data = result
297:     if isinstance(data, str):
298:         import json
299: 
300:         try:
301:             parsed = json.loads(data)
302:             if isinstance(parsed, dict) and "result" in parsed:
303:                 data = parsed["result"]
304:             else:
305:                 data = parsed
306:         except Exception:
307:             return data
308: 
309:     if not isinstance(data, dict):
310:         return str(data or "System metrics checked.")
311: 
312:     if metric == "battery" or "battery" in data:
313:         bat = data.get("battery", data)
314:         if isinstance(bat, dict):
315:             if bat.get("available") is False or bat.get("percent") is None:
316:                 return _pick(
317:                     (
318:                         "No battery sensor showed up—looks like you're running on AC power.",
319:                         "I couldn't read a battery here; sounds like desktop or direct wall power.",
320:                     )
321:                 )
322:             pct = round(float(bat["percent"]))
323:             plugged = bat.get("power_plugged")
324:             if plugged is True:
325:                 return f"Battery's at {pct} percent and plugged in."
326:             if plugged is False:
327:                 mins = bat.get("secsleft_minutes")
328:                 if mins and mins > 0:
329:                     return f"You're at {pct} percent on battery, with about {int(mins)} minutes left."
330:                 return f"You're at {pct} percent and running on battery."
331: 
332:     if metric == "cpu" or ("cpu" in data and isinstance(data["cpu"], dict)):
333:         cpu = data.get("cpu", {})
334:         pct = cpu.get("percent_total")
335:         if pct is not None:
336:             return f"Your CPU's running at {round(float(pct))} percent right now."
337: 
338:     cpu_pct = data.get("cpu_percent")
339:     ram_pct = data.get("ram_percent")
340:     if cpu_pct is not None and ram_pct is not None:
341:         return f"CPU is at {round(float(cpu_pct))} percent, and memory is at {round(float(ram_pct))} percent."
342: 
343:     return str(data)
````

## File: nexus_brain/routine_compiler.py
````python
  1: """Self-Healing Routine Compiler & 0-LLM Runner."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import json
  6: import logging
  7: import re
  8: import time
  9: import uuid
 10: from dataclasses import dataclass, field
 11: from typing import Any, Dict, List, Optional
 12: 
 13: logger = logging.getLogger("nexus.routine_compiler")
 14: 
 15: _PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")
 16: 
 17: 
 18: @dataclass
 19: class RoutineSpec:
 20:     routine_id: str
 21:     name: str
 22:     steps: List[Dict[str, Any]]
 23:     description: str = ""
 24:     trigger_phrases: List[str] = field(default_factory=list)
 25:     params_schema: Dict[str, Any] = field(default_factory=dict)
 26:     version: int = 1
 27:     run_count: int = 0
 28:     heal_count: int = 0
 29:     last_run_ms: float = 0.0
 30: 
 31: 
 32: def _extract_placeholders(obj: Any) -> List[str]:
 33:     found: List[str] = []
 34:     if isinstance(obj, str):
 35:         for m in _PLACEHOLDER_RE.finditer(obj):
 36:             if m.group(1) not in found:
 37:                 found.append(m.group(1))
 38:     elif isinstance(obj, dict):
 39:         for v in obj.values():
 40:             for p in _extract_placeholders(v):
 41:                 if p not in found:
 42:                     found.append(p)
 43:     elif isinstance(obj, list):
 44:         for item in obj:
 45:             for p in _extract_placeholders(item):
 46:                 if p not in found:
 47:                     found.append(p)
 48:     return found
 49: 
 50: 
 51: def _render_placeholders(obj: Any, params: Dict[str, Any]) -> Any:
 52:     if isinstance(obj, str):
 53:         def _repl(match: re.Match[str]) -> str:
 54:             key = match.group(1)
 55:             if key not in params:
 56:                 raise KeyError(key)
 57:             return str(params[key])
 58: 
 59:         return _PLACEHOLDER_RE.sub(_repl, obj)
 60:     if isinstance(obj, dict):
 61:         return {k: _render_placeholders(v, params) for k, v in obj.items()}
 62:     if isinstance(obj, list):
 63:         return [_render_placeholders(v, params) for v in obj]
 64:     return obj
 65: 
 66: 
 67: def _apply_param_hints(obj: Any, hints: Dict[str, str]) -> Any:
 68:     if isinstance(obj, str):
 69:         out = obj
 70:         for param_name, literal in hints.items():
 71:             if literal and str(literal) in out:
 72:                 out = out.replace(str(literal), f"{{{{{param_name}}}}}")
 73:         return out
 74:     if isinstance(obj, dict):
 75:         return {k: _apply_param_hints(v, hints) for k, v in obj.items()}
 76:     if isinstance(obj, list):
 77:         return [_apply_param_hints(v, hints) for v in obj]
 78:     return obj
 79: 
 80: 
 81: class RoutineCompiler:
 82:     """Compiles completed task steps or explicit step lists into 0-LLM SQLite routines."""
 83: 
 84:     def __init__(self, memory_store: Any = None, llm_router: Any = None) -> None:
 85:         self._memory = memory_store
 86:         self._router = llm_router
 87: 
 88:     def _get_memory(self):
 89:         if self._memory is None:
 90:             from nexus_memory.memory_store import get_memory_store
 91:             self._memory = get_memory_store()
 92:         return self._memory
 93: 
 94:     def _get_router(self):
 95:         if self._router is None:
 96:             from nexus_brain.llm_router import get_llm_router
 97:             self._router = get_llm_router()
 98:         return self._router
 99: 
100:     def compile_from_steps(
101:         self,
102:         name: str,
103:         steps: List[Dict[str, Any]],
104:         *,
105:         description: str = "",
106:         trigger_phrases: Optional[List[str]] = None,
107:         param_hints: Optional[Dict[str, str]] = None,
108:     ) -> RoutineSpec:
109:         normalized: List[Dict[str, Any]] = []
110:         hints = param_hints or {}
111:         for idx, raw in enumerate(steps):
112:             if not isinstance(raw, dict) or not raw.get("tool"):
113:                 continue
114:             args = _apply_param_hints(dict(raw.get("args") or {}), hints)
115:             step: Dict[str, Any] = {
116:                 "step_id": str(raw.get("step_id") or f"s{idx+1}"),
117:                 "tier": int(raw.get("tier", 0)),
118:                 "tool": str(raw["tool"]),
119:                 "args": args,
120:             }
121:             if raw.get("watch"):
122:                 step["watch"] = dict(raw["watch"])
123:             if raw.get("expect"):
124:                 step["expect"] = dict(raw["expect"])
125:             normalized.append(step)
126: 
127:         if not normalized:
128:             raise ValueError("Cannot compile routine with zero valid steps")
129: 
130:         placeholders = _extract_placeholders(normalized)
131:         params_schema = {p: {"type": "string", "required": True} for p in placeholders}
132:         rid = f"rt_{uuid.uuid4().hex[:12]}"
133:         row = self._get_memory().save_routine(
134:             routine_id=rid,
135:             name=name,
136:             description=description,
137:             trigger_phrases=trigger_phrases or [],
138:             params_schema=params_schema,
139:             steps=normalized,
140:         )
141:         return RoutineSpec(
142:             routine_id=row["routine_id"],
143:             name=row["name"],
144:             steps=json.loads(row["steps_json"]),
145:             description=row.get("description", ""),
146:             trigger_phrases=json.loads(row.get("trigger_phrases_json", "[]")),
147:             params_schema=json.loads(row.get("params_schema_json", "{}")),
148:             version=int(row.get("version", 1)),
149:             run_count=int(row.get("run_count", 0)),
150:             heal_count=int(row.get("heal_count", 0)),
151:             last_run_ms=float(row.get("last_run_ms", 0.0)),
152:         )
153: 
154:     def compile_from_task(
155:         self,
156:         task_id: str,
157:         name: str,
158:         *,
159:         description: str = "",
160:         trigger_phrases: Optional[List[str]] = None,
161:         param_hints: Optional[Dict[str, str]] = None,
162:     ) -> RoutineSpec:
163:         mem = self._get_memory()
164:         raw_steps = mem.get_task_steps(task_id)
165:         extracted: List[Dict[str, Any]] = []
166:         for idx, row in enumerate(raw_steps):
167:             if str(row.get("status") or "").lower() not in ("completed", "done", "success"):
168:                 continue
169:             try:
170:                 out = json.loads(row.get("output_json") or "{}")
171:             except Exception:
172:                 out = {}
173:             tool = out.get("tool")
174:             if not tool or str(tool).startswith("milestone:"):
175:                 continue
176:             extracted.append({
177:                 "step_id": row.get("step_id") or f"s{idx+1}",
178:                 "tier": int(out.get("tier", 0)),
179:                 "tool": str(tool),
180:                 "args": dict(out.get("args") or {}),
181:             })
182:         if not extracted:
183:             raise ValueError(f"No completed tool steps found for task_id '{task_id}'")
184:         return self.compile_from_steps(
185:             name,
186:             extracted,
187:             description=description,
188:             trigger_phrases=trigger_phrases,
189:             param_hints=param_hints,
190:         )
191: 
192: 
193: class RoutineRunner:
194:     """Executes compiled routines with 0 LLM calls and single-step self-healing on drift."""
195: 
196:     def __init__(self, memory_store: Any = None, tool_registry: Any = None, llm_router: Any = None) -> None:
197:         self._memory = memory_store
198:         self._registry = tool_registry
199:         self._router = llm_router
200: 
201:     def _get_memory(self):
202:         if self._memory is None:
203:             from nexus_memory.memory_store import get_memory_store
204:             self._memory = get_memory_store()
205:         return self._memory
206: 
207:     def _get_registry(self):
208:         if self._registry is None:
209:             from nexus_tools.registry import get_tool_registry
210:             self._registry = get_tool_registry()
211:         return self._registry
212: 
213:     def _get_router(self):
214:         if self._router is None:
215:             from nexus_brain.llm_router import get_llm_router
216:             self._router = get_llm_router()
217:         return self._router
218: 
219:     @staticmethod
220:     def _parse_tool_output(raw: Any) -> Dict[str, Any]:
221:         if isinstance(raw, dict):
222:             return raw
223:         if isinstance(raw, str):
224:             try:
225:                 parsed = json.loads(raw)
226:                 if isinstance(parsed, dict):
227:                     return parsed
228:             except Exception:
229:                 pass
230:         return {"success": True, "verified": True, "raw": str(raw)}
231: 
232:     @staticmethod
233:     def _check_expect(expect: Optional[Dict[str, Any]], parsed: Dict[str, Any]) -> bool:
234:         if not expect:
235:             return True
236:         post = parsed.get("post_state") or {}
237:         for k, v in expect.items():
238:             if post.get(k) != v and parsed.get(k) != v:
239:                 return False
240:         return True
241: 
242:     async def _heal_single_step(
243:         self,
244:         step: Dict[str, Any],
245:         error_msg: str,
246:     ) -> Optional[Dict[str, Any]]:
247:         router = self._get_router()
248:         role = "vision" if int(step.get("tier", 0)) >= 2 else "executor"
249:         prompt = (
250:             "Repair ONLY this single failed routine step. Return ONLY one JSON object "
251:             '{"tool": "<canonical_tool>", "args": {...}}.\n'
252:             f"Failed step: {json.dumps(step, ensure_ascii=False)}\n"
253:             f"Error: {error_msg[:600]}"
254:         )
255:         resp = await router.hydra_generate(
256:             [
257:                 {"role": "system", "content": "You repair a single failed desktop automation step. Output JSON only."},
258:                 {"role": "user", "content": prompt},
259:             ],
260:             role=role,  # type: ignore[arg-type]
261:             temperature=0.0,
262:             max_tokens=300,
263:         )
264:         if not resp.success or not resp.content:
265:             return None
266:         text = resp.content.strip()
267:         i, j = text.find("{"), text.rfind("}")
268:         if i == -1 or j <= i:
269:             return None
270:         try:
271:             repaired = json.loads(text[i : j + 1])
272:         except Exception:
273:             return None
274:         if not isinstance(repaired, dict) or not repaired.get("tool"):
275:             return None
276:         return {
277:             "step_id": step.get("step_id", "s1"),
278:             "tier": int(step.get("tier", 0)),
279:             "tool": str(repaired["tool"]),
280:             "args": dict(repaired.get("args") or {}),
281:             **({"expect": step["expect"]} if step.get("expect") else {}),
282:         }
283: 
284:     async def run_routine(
285:         self,
286:         name: str,
287:         params: Optional[Dict[str, Any]] = None,
288:         *,
289:         auto_heal: bool = True,
290:     ) -> Dict[str, Any]:
291:         t0 = time.perf_counter()
292:         mem = self._get_memory()
293:         row = mem.get_routine(name)
294:         if not row:
295:             return {"success": False, "error": f"Routine '{name}' not found", "llm_calls": 0}
296: 
297:         steps: List[Dict[str, Any]] = json.loads(row["steps_json"])
298:         provided = params or {}
299:         try:
300:             rendered_steps = _render_placeholders(steps, provided)
301:         except KeyError as missing:
302:             return {
303:                 "success": False,
304:                 "error": f"Missing required routine parameter: {missing.args[0]}",
305:                 "llm_calls": 0,
306:             }
307: 
308:         registry = self._get_registry()
309:         from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
310: 
311:         clocks = get_six_clocks()
312:         results: List[Dict[str, Any]] = []
313:         llm_calls = 0
314:         healed = False
315:         cur_version = int(row.get("version", 1))
316:         cur_heal_count = int(row.get("heal_count", 0))
317: 
318:         for idx, step in enumerate(rendered_steps):
319:             tool_name = str(step["tool"])
320:             tool_args = dict(step.get("args") or {})
321:             is_ui = int(step.get("tier", 0)) >= 2
322:             if step.get("watch"):
323:                 try:
324:                     import nexus_brain.watchers as watchers
325:                     watch_name = str(step["watch"].get("name") or step["watch"].get("type") or "")
326:                     watch_method = getattr(watchers, f"watch_{watch_name}", None)
327:                     if watch_method is not None:
328:                         await watch_method(**dict(step["watch"].get("args") or {}))
329:                 except Exception as exc:
330:                     return {"success": False, "failed_step": idx, "error": f"Watch failed: {exc}", "llm_calls": llm_calls}
331:             s0 = time.perf_counter()
332:             raw = await registry.execute(tool_name, tool_args, is_ui=is_ui)
333:             dispatch_ms = (time.perf_counter() - s0) * 1000.0
334:             parsed = self._parse_tool_output(raw)
335:             step_ok = bool(parsed.get("success", True)) and parsed.get("verified", True) is not False and self._check_expect(step.get("expect"), parsed)
336: 
337:             if not step_ok:
338:                 # Never auto-heal user abort / yield / approval gates
339:                 if parsed.get("aborted") or parsed.get("yielded_to_user") or parsed.get("requires_approval"):
340:                     return {
341:                         "success": False,
342:                         "failed_step": idx,
343:                         "error": parsed.get("error") or "Halted by safety/approval gate",
344:                         "results": results,
345:                         "llm_calls": llm_calls,
346:                     }
347:                 if not auto_heal:
348:                     return {
349:                         "success": False,
350:                         "failed_step": idx,
351:                         "error": parsed.get("error") or "Step failed",
352:                         "results": results,
353:                         "llm_calls": llm_calls,
354:                     }
355: 
356:                 # De-optimize ONLY Step k
357:                 inf0 = time.perf_counter()
358:                 repaired = await self._heal_single_step(steps[idx], str(parsed.get("error") or "Step failed"))
359:                 inf_ms = (time.perf_counter() - inf0) * 1000.0
360:                 llm_calls += 1
361:                 if not repaired:
362:                     return {
363:                         "success": False,
364:                         "failed_step": idx,
365:                         "error": parsed.get("error") or "Self-healing failed",
366:                         "results": results,
367:                         "llm_calls": llm_calls,
368:                     }
369: 
370:                 r_args = _render_placeholders(repaired["args"], provided)
371:                 s1 = time.perf_counter()
372:                 raw2 = await registry.execute(repaired["tool"], r_args, is_ui=is_ui)
373:                 disp2_ms = (time.perf_counter() - s1) * 1000.0
374:                 parsed2 = self._parse_tool_output(raw2)
375:                 ok2 = bool(parsed2.get("success", True)) and parsed2.get("verified", True) is not False and self._check_expect(repaired.get("expect"), parsed2)
376:                 clocks.record(
377:                     ActionClockRecord(
378:                         tool=repaired["tool"],
379:                         action="routine_heal",
380:                         tier=int(repaired.get("tier", 0)),
381:                         provider_slot="hydra_heal",
382:                         inference_ms=round(inf_ms, 3),
383:                         dispatch_ms=round(disp2_ms, 3),
384:                         verified=ok2,
385:                         success=ok2,
386:                         zero_llm=False,
387:                         task_id=row["routine_id"],
388:                     )
389:                 )
390:                 if not ok2:
391:                     return {
392:                         "success": False,
393:                         "failed_step": idx,
394:                         "error": parsed2.get("error") or "Repaired step failed",
395:                         "results": results,
396:                         "llm_calls": llm_calls,
397:                     }
398: 
399:                 # Persist repaired Step k into SQLite routines (version += 1, heal_count += 1)
400:                 steps[idx] = repaired
401:                 healed = True
402:                 cur_version += 1
403:                 cur_heal_count += 1
404:                 mem.save_routine(
405:                     routine_id=row["routine_id"],
406:                     name=name,
407:                     description=row.get("description", ""),
408:                     trigger_phrases=json.loads(row.get("trigger_phrases_json", "[]")),
409:                     params_schema=json.loads(row.get("params_schema_json", "{}")),
410:                     steps=steps,
411:                     version=cur_version,
412:                     heal_count=cur_heal_count,
413:                 )
414:                 results.append({"step": idx, "tool": repaired["tool"], "healed": True, "result": parsed2})
415:                 continue
416: 
417:             clocks.record(
418:                 ActionClockRecord(
419:                     tool=tool_name,
420:                     action="routine_step",
421:                     tier=int(step.get("tier", 0)),
422:                     provider_slot="routine_0llm",
423:                     inference_ms=0.0,
424:                     dispatch_ms=round(dispatch_ms, 3),
425:                     verified=True,
426:                     success=True,
427:                     zero_llm=True,
428:                     task_id=row["routine_id"],
429:                 )
430:             )
431:             results.append({"step": idx, "tool": tool_name, "healed": False, "result": parsed})
432: 
433:         total_ms = round((time.perf_counter() - t0) * 1000.0, 3)
434:         mem.record_routine_run(name, total_ms, healed=False)
435:         updated = mem.get_routine(name) or row
436:         return {
437:             "success": True,
438:             "routine": name,
439:             "version": int(updated.get("version", 1)),
440:             "heal_count": int(updated.get("heal_count", 0)),
441:             "healed": healed,
442:             "llm_calls": llm_calls,
443:             "duration_ms": total_ms,
444:             "steps_executed": len(results),
445:             "results": results,
446:         }
````

## File: nexus_brain/scheduler.py
````python
  1: """
  2: NEXUS AI v4.0 — Persistent Background Task Scheduler
  3: Inspired by OpenJarvis scheduler primitives.
  4: 
  5: Supports:
  6:   - "once": relative duration ("60", "5m", "2h") or ISO-8601 timestamp
  7:   - "interval": recurring every N seconds/minutes/hours ("300", "10m", "1h")
  8:   - "daily": recurring daily at HH:MM (local time)
  9: Persisted to APP_ROOT/schedules.json.
 10: """
 11: 
 12: from __future__ import annotations
 13: 
 14: from dataclasses import dataclass, field
 15: from datetime import datetime, timedelta
 16: from functools import lru_cache
 17: import json
 18: import logging
 19: from pathlib import Path
 20: import re
 21: import threading
 22: import uuid
 23: from typing import Callable, Dict, List, Optional
 24: 
 25: from nexus_config.settings import APP_ROOT
 26: 
 27: logger = logging.getLogger("nexus.scheduler")
 28: 
 29: _DURATION_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([smhd]?)\s*$", re.I)
 30: 
 31: 
 32: def _parse_duration_seconds(value: str) -> Optional[float]:
 33:     m = _DURATION_RE.match(value or "")
 34:     if not m:
 35:         return None
 36:     amount = float(m.group(1))
 37:     unit = m.group(2).lower()
 38:     multiplier = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
 39:     return max(1.0, amount * multiplier)
 40: 
 41: 
 42: def compute_next_run(
 43:     schedule_type: str, schedule_value: str, now: Optional[datetime] = None
 44: ) -> Optional[datetime]:
 45:     """Compute the next run datetime (local naive) for a schedule."""
 46:     now = now or datetime.now()
 47:     stype = (schedule_type or "").strip().lower()
 48:     val = (schedule_value or "").strip()
 49: 
 50:     if stype == "once":
 51:         secs = _parse_duration_seconds(val)
 52:         if secs is not None:
 53:             return now + timedelta(seconds=secs)
 54:         try:
 55:             return datetime.fromisoformat(val)
 56:         except ValueError:
 57:             return None
 58: 
 59:     if stype == "interval":
 60:         secs = _parse_duration_seconds(val)
 61:         if secs is None:
 62:             return None
 63:         return now + timedelta(seconds=secs)
 64: 
 65:     if stype == "daily":
 66:         try:
 67:             hour_s, min_s = val.split(":", 1)
 68:             target = now.replace(
 69:                 hour=int(hour_s), minute=int(min_s), second=0, microsecond=0
 70:             )
 71:             if target <= now:
 72:                 target += timedelta(days=1)
 73:             return target
 74:         except Exception:
 75:             return None
 76: 
 77:     return None
 78: 
 79: 
 80: @dataclass
 81: class ScheduledTask:
 82:     id: str
 83:     prompt: str
 84:     schedule_type: str  # "once" | "interval" | "daily"
 85:     schedule_value: str
 86:     status: str = "active"  # "active" | "completed" | "cancelled"
 87:     next_run: Optional[str] = None
 88:     last_run: Optional[str] = None
 89:     created_at: str = field(default_factory=lambda: datetime.now().isoformat())
 90: 
 91:     def to_dict(self) -> Dict[str, Optional[str]]:
 92:         return {
 93:             "id": self.id,
 94:             "prompt": self.prompt,
 95:             "schedule_type": self.schedule_type,
 96:             "schedule_value": self.schedule_value,
 97:             "status": self.status,
 98:             "next_run": self.next_run,
 99:             "last_run": self.last_run,
100:             "created_at": self.created_at,
101:         }
102: 
103:     @classmethod
104:     def from_dict(cls, data: Dict) -> "ScheduledTask":
105:         return cls(
106:             id=data["id"],
107:             prompt=data["prompt"],
108:             schedule_type=data["schedule_type"],
109:             schedule_value=data["schedule_value"],
110:             status=data.get("status", "active"),
111:             next_run=data.get("next_run"),
112:             last_run=data.get("last_run"),
113:             created_at=data.get("created_at", datetime.now().isoformat()),
114:         )
115: 
116: 
117: class TaskScheduler:
118:     """JSON-backed background scheduler for timed and recurring prompts."""
119: 
120:     def __init__(
121:         self,
122:         store_path: Optional[Path] = None,
123:         poll_interval: float = 15.0,
124:     ) -> None:
125:         self._store_path = store_path or (APP_ROOT / "schedules.json")
126:         self._poll_interval = poll_interval
127:         self._lock = threading.Lock()
128:         self._tasks: Dict[str, ScheduledTask] = {}
129:         self._callback: Optional[Callable[[ScheduledTask], None]] = None
130:         self._stop_event = threading.Event()
131:         self._thread: Optional[threading.Thread] = None
132:         self._load()
133: 
134:     def set_callback(self, callback: Callable[[ScheduledTask], None]) -> None:
135:         self._callback = callback
136: 
137:     def schedule(
138:         self,
139:         prompt: str,
140:         schedule_type: str = "once",
141:         schedule_value: str = "60",
142:     ) -> ScheduledTask:
143:         next_dt = compute_next_run(schedule_type, schedule_value)
144:         if next_dt is None:
145:             raise ValueError(
146:                 f"Invalid schedule: type={schedule_type!r}, value={schedule_value!r}"
147:             )
148:         task = ScheduledTask(
149:             id=uuid.uuid4().hex[:8],
150:             prompt=prompt.strip(),
151:             schedule_type=schedule_type.lower().strip(),
152:             schedule_value=schedule_value.strip(),
153:             status="active",
154:             next_run=next_dt.isoformat(),
155:         )
156:         with self._lock:
157:             self._tasks[task.id] = task
158:             self._save()
159:         logger.info("Scheduled task %s (%s=%s)", task.id, task.schedule_type, task.schedule_value)
160:         return task
161: 
162:     def list_tasks(self, include_inactive: bool = False) -> List[ScheduledTask]:
163:         with self._lock:
164:             tasks = list(self._tasks.values())
165:         if not include_inactive:
166:             return [t for t in tasks if t.status == "active"]
167:         return tasks
168: 
169:     def cancel(self, task_id: str) -> bool:
170:         with self._lock:
171:             task = self._tasks.get(task_id)
172:             if not task or task.status != "active":
173:                 return False
174:             task.status = "cancelled"
175:             self._save()
176:         return True
177: 
178:     def run_due_tasks(self, now: Optional[datetime] = None) -> List[ScheduledTask]:
179:         now = now or datetime.now()
180:         due: List[ScheduledTask] = []
181:         with self._lock:
182:             for task in self._tasks.values():
183:                 if task.status != "active" or not task.next_run:
184:                     continue
185:                 try:
186:                     due_at = datetime.fromisoformat(task.next_run)
187:                 except ValueError:
188:                     continue
189:                 if due_at <= now:
190:                     task.last_run = now.isoformat()
191:                     if task.schedule_type == "once":
192:                         task.status = "completed"
193:                         task.next_run = None
194:                     else:
195:                         nxt = compute_next_run(task.schedule_type, task.schedule_value, now=now)
196:                         task.next_run = nxt.isoformat() if nxt else None
197:                     due.append(task)
198:             if due:
199:                 self._save()
200: 
201:         for task in due:
202:             if self._callback:
203:                 try:
204:                     self._callback(task)
205:                 except Exception as e:
206:                     logger.warning("Scheduled task %s callback error: %s", task.id, e)
207:         return due
208: 
209:     def start(self) -> None:
210:         if self._thread is not None and self._thread.is_alive():
211:             return
212:         self._stop_event.clear()
213:         self._thread = threading.Thread(
214:             target=self._poll_loop, daemon=True, name="nexus-scheduler"
215:         )
216:         self._thread.start()
217:         logger.info("TaskScheduler started (poll=%.1fs)", self._poll_interval)
218: 
219:     def stop(self) -> None:
220:         self._stop_event.set()
221:         if self._thread is not None and self._thread.is_alive():
222:             self._thread.join(timeout=2.0)
223: 
224:     def _poll_loop(self) -> None:
225:         while not self._stop_event.is_set():
226:             try:
227:                 self.run_due_tasks()
228:             except Exception as e:
229:                 logger.debug("Scheduler poll error: %s", e)
230:             self._stop_event.wait(self._poll_interval)
231: 
232:     def _load(self) -> None:
233:         if not self._store_path.exists():
234:             return
235:         try:
236:             data = json.loads(self._store_path.read_text(encoding="utf-8"))
237:             for item in data:
238:                 t = ScheduledTask.from_dict(item)
239:                 self._tasks[t.id] = t
240:         except Exception as e:
241:             logger.warning("Failed to load schedules from %s: %s", self._store_path, e)
242: 
243:     def _save(self) -> None:
244:         try:
245:             self._store_path.parent.mkdir(parents=True, exist_ok=True)
246:             payload = [t.to_dict() for t in self._tasks.values()]
247:             self._store_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
248:         except Exception as e:
249:             logger.warning("Failed to save schedules: %s", e)
250: 
251: 
252: @lru_cache(maxsize=1)
253: def get_task_scheduler() -> TaskScheduler:
254:     """Return the singleton TaskScheduler instance."""
255:     return TaskScheduler()
````

## File: nexus_brain/focus_guard.py
````python
  1: """
  2: NEXUS AI v4.0 — Focus Guard & Proctored Exam Detector
  3: Merged from potlakai/nus-companion (reflex/focus-guard.js & win/examguard.js).
  4: 
  5: Features:
  6: - Natural-language distraction blocker: 'keep me off Reels for 20 minutes',
  7:   'block TikTok until I close Word', 'ok let me back'.
  8: - Only inspects real browser processes whose title names a guarded feed.
  9: - Prevents tools/reflexes from opening guarded sites while active (refuse_url).
 10: - Detects LockDown Browser proctored exams (check_exam_lockdown).
 11: """
 12: 
 13: from __future__ import annotations
 14: 
 15: import re
 16: import subprocess
 17: import sys
 18: import time
 19: from dataclasses import dataclass, field
 20: from typing import Callable, Dict, List, Optional
 21: from urllib.parse import urlparse
 22: 
 23: DEFAULT_FEEDS = ["Instagram", "Reels", "TikTok", "Shorts"]
 24: DEFAULT_MINUTES = 20
 25: MAX_MINUTES = 480
 26: BACK_WINDOW_SECONDS = 10 * 60
 27: 
 28: BROWSER_PROCESS_RE = re.compile(
 29:     r"^(?:chrome|msedge|firefox|brave|opera|vivaldi|arc|waterfox)(?:\.exe)?$", re.I
 30: )
 31: EXAM_PROCESS_RE = re.compile(r"^lockdownbrowser(?:oem)?\.exe$", re.I)
 32: 
 33: _FEED_SPECS = [
 34:     {"name": "Instagram", "feeds": ["Instagram", "Reels"], "words": ["instagram", "insta", "ig", "reels", "reel"], "hosts": ["instagram.com"]},
 35:     {"name": "YouTube Shorts", "feeds": ["Shorts"], "words": ["youtube shorts", "shorts", "short"], "paths": [("youtube.com", "/shorts")]},
 36:     {"name": "TikTok", "feeds": ["TikTok"], "words": ["tiktok", "tik tok", "ticktock"], "hosts": ["tiktok.com"]},
 37:     {"name": "X", "feeds": ["X"], "words": ["twitter", "x", "x dot com"], "hosts": ["x.com", "twitter.com"], "title_re": re.compile(r"/ X(?:\s*[-|].*)?$|\bon X: |\bTwitter\b", re.I)},
 38: ]
 39: 
 40: _FEED_URLS = {
 41:     "instagram": "https://www.instagram.com/",
 42:     "reels": "https://www.instagram.com/reels/",
 43:     "tiktok": "https://www.tiktok.com/",
 44:     "shorts": "https://www.youtube.com/shorts/",
 45:     "x": "https://x.com/",
 46: }
 47: 
 48: _NUM_WORDS = {
 49:     "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
 50:     "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
 51:     "forty-five": 45, "sixty": 60, "ninety": 90,
 52: }
 53: 
 54: _STOP_RE = re.compile(r"\b(?:stop|turn off|disable|end|cancel)\s+(?:the\s+)?(?:focus\s*guard|guard|blocking)\b", re.I)
 55: _BACK_RE = re.compile(r"\b(?:ok\s+|okay\s+|please\s+)?let me back(?:\s+(?:on|in))?\b", re.I)
 56: _DUR_RE = re.compile(r"(?:for\s+)?(?:the\s+next\s+)?(\d+(?:\.\d+)?|half(?:\s+an)?|[a-z-]+)\s*(minutes?|mins?|m|hours?|hrs?|h)\b", re.I)
 57: _UNTIL_RE = re.compile(r"\b(?:until|till)\s+(?:i\s+(?:close|quit|finish|am done with)\s+)?([a-z0-9][a-z0-9\s+.-]{1,30}?)(?:\s+is\s+closed)?$", re.I)
 58: 
 59: 
 60: def is_browser_process(process_name: str) -> bool:
 61:     return bool(BROWSER_PROCESS_RE.match((process_name or "").strip()))
 62: 
 63: 
 64: def match_feed(title: str, feeds: Optional[List[str]] = None) -> Optional[str]:
 65:     t = title or ""
 66:     if not t:
 67:         return None
 68:     active = feeds or DEFAULT_FEEDS
 69:     for f in active:
 70:         spec = next((s for s in _FEED_SPECS if f.lower() in [x.lower() for x in s["feeds"]]), None)
 71:         if spec and "title_re" in spec:
 72:             if spec["title_re"].search(t):
 73:                 return f
 74:             continue
 75:         if re.search(rf"(?:^|[^a-z0-9]){re.escape(f)}(?![a-z0-9])", t, re.I):
 76:             return f
 77:     return None
 78: 
 79: 
 80: def should_close_window(title: str, process_name: str, feeds: Optional[List[str]] = None) -> bool:
 81:     return is_browser_process(process_name) and match_feed(title, feeds) is not None
 82: 
 83: 
 84: def parse_duration_minutes(text: str) -> Optional[int]:
 85:     m = _DUR_RE.search(text or "")
 86:     if not m:
 87:         return None
 88:     raw_num, unit = m.group(1).lower().strip(), m.group(2).lower()
 89:     if raw_num.startswith("half"):
 90:         return 30
 91:     try:
 92:         val = float(raw_num)
 93:     except ValueError:
 94:         val = _NUM_WORDS.get(raw_num)
 95:         if val is None:
 96:             return None
 97:     mins = val * 60 if unit.startswith("h") else val
 98:     return max(1, min(MAX_MINUTES, round(mins)))
 99: 
100: 
101: def check_exam_lockdown(tasklist_csv: Optional[str] = None) -> Optional[str]:
102:     """Return LockDown Browser process name if active, else None."""
103:     if tasklist_csv is None:
104:         if sys.platform != "win32":
105:             return None
106:         try:
107:             creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
108:             res = subprocess.run(
109:                 ["tasklist", "/FI", "IMAGENAME eq lockdownbrowser*", "/FO", "CSV", "/NH"],
110:                 capture_output=True,
111:                 text=True,
112:                 timeout=4,
113:                 creationflags=creationflags,
114:             )
115:             tasklist_csv = res.stdout or ""
116:         except Exception:
117:             return None
118:     for line in tasklist_csv.splitlines():
119:         m = re.match(r'^"([^"]+)"', line.strip())
120:         if m and EXAM_PROCESS_RE.match(m.group(1)):
121:             return m.group(1)
122:     return None
123: 
124: 
125: @dataclass
126: class FocusGuard:
127:     now_fn: Callable[[], float] = time.time
128:     active: bool = False
129:     feeds: List[str] = field(default_factory=lambda: list(DEFAULT_FEEDS))
130:     expires_at: float = 0.0
131:     until_app: str = ""
132:     last_closed_feed: str = ""
133:     last_closed_at: float = 0.0
134: 
135:     def handle_command(self, command: str) -> Dict[str, str]:
136:         cmd = (command or "").strip()
137:         now = self.now_fn()
138: 
139:         if _STOP_RE.search(cmd):
140:             self.active = False
141:             self.until_app = ""
142:             return {"status": "stopped", "message": "Focus guard turned off."}
143: 
144:         if _BACK_RE.search(cmd):
145:             self.active = False
146:             self.until_app = ""
147:             url = _FEED_URLS.get(self.last_closed_feed.lower(), "")
148:             if url and (now - self.last_closed_at) <= BACK_WINDOW_SECONDS:
149:                 return {"status": "reopen", "url": url, "message": f"Letting you back on {self.last_closed_feed}."}
150:             return {"status": "stopped", "message": "Focus guard off."}
151: 
152:         # Extract specific feeds requested, or all default feeds
153:         chosen: List[str] = []
154:         low = cmd.lower()
155:         for spec in _FEED_SPECS:
156:             if any(re.search(rf"\b{re.escape(w)}\b", low) for w in spec["words"]):
157:                 for f in spec["feeds"]:
158:                     if f not in chosen:
159:                         chosen.append(f)
160:         self.feeds = chosen or list(DEFAULT_FEEDS)
161: 
162:         mins = parse_duration_minutes(cmd)
163:         until_m = _UNTIL_RE.search(cmd) if mins is None else None
164:         if until_m:
165:             self.until_app = until_m.group(1).strip()
166:             self.expires_at = now + MAX_MINUTES * 60
167:             self.active = True
168:             return {"status": "active", "message": f"Guarding {', '.join(self.feeds)} until you close {self.until_app}."}
169: 
170:         dur = mins or DEFAULT_MINUTES
171:         self.until_app = ""
172:         self.expires_at = now + dur * 60
173:         self.active = True
174:         return {"status": "active", "message": f"Guarding {', '.join(self.feeds)} for {dur} minutes."}
175: 
176:     def check_window(self, title: str, process_name: str, open_processes: Optional[List[str]] = None) -> Dict[str, str]:
177:         if not self.active:
178:             return {"action": "none"}
179:         now = self.now_fn()
180:         if self.expires_at and now >= self.expires_at:
181:             self.active = False
182:             return {"action": "expired", "message": "Focus session ended."}
183:         if self.until_app and open_processes is not None:
184:             if not any(self.until_app.lower() in p.lower() for p in open_processes):
185:                 self.active = False
186:                 return {"action": "expired", "message": f"{self.until_app} closed; focus guard ended."}
187: 
188:         matched = match_feed(title, self.feeds) if is_browser_process(process_name) else None
189:         if matched:
190:             self.last_closed_feed = matched
191:             self.last_closed_at = now
192:             return {"action": "close_tab", "feed": matched}
193:         return {"action": "none"}
194: 
195:     def refuse_url(self, url: str) -> Optional[str]:
196:         """If active and URL belongs to a guarded feed, return refusal reason; else None."""
197:         if not self.active:
198:             return None
199:         if self.expires_at and self.now_fn() >= self.expires_at:
200:             self.active = False
201:             return None
202:         parsed = urlparse((url or "").lower())
203:         host = parsed.netloc.removeprefix("www.")
204:         path = parsed.path or "/"
205:         for f in self.feeds:
206:             spec = next((s for s in _FEED_SPECS if f.lower() in [x.lower() for x in s["feeds"]]), None)
207:             if not spec:
208:                 continue
209:             for h in spec.get("hosts", []):
210:                 if host == h or host.endswith("." + h):
211:                     return f"{f} is guarded right now."
212:             for h, prefix in spec.get("paths", []):
213:                 if (host == h or host.endswith("." + h)) and path.startswith(prefix):
214:                     return f"{f} is guarded right now."
215:         return None
216: 
217: 
218: _guard: Optional[FocusGuard] = None
219: 
220: 
221: def get_focus_guard() -> FocusGuard:
222:     global _guard
223:     if _guard is None:
224:         _guard = FocusGuard()
225:     return _guard
````

## File: nexus_brain/app_tracker.py
````python
  1: """
  2: NEXUS AI v4.0 — Privacy-Preserving Windows App Usage Tracker
  3: Merged from OpenUltron (`server/app_tracker.py`).
  4: 
  5: Samples the active foreground executable every 5s when the user is active
  6: (idle limit: 120s via Win32 GetLastInputInfo). Never stores window titles so
  7: private document names or email subjects are never leaked.
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import logging
 13: import sqlite3
 14: import sys
 15: import threading
 16: from datetime import date, timedelta
 17: from functools import lru_cache
 18: from pathlib import Path
 19: from typing import Any, Dict, List, Optional
 20: 
 21: from nexus_config.settings import APP_ROOT
 22: 
 23: logger = logging.getLogger("nexus.app_tracker")
 24: 
 25: DB_PATH = APP_ROOT / "db" / "app_usage.db"
 26: INTERVAL_S = 5
 27: IDLE_LIMIT_S = 120
 28: 
 29: FRIENDLY_APP_NAMES: Dict[str, str] = {
 30:     "msedge": "Microsoft Edge",
 31:     "chrome": "Google Chrome",
 32:     "firefox": "Firefox",
 33:     "brave": "Brave",
 34:     "opera": "Opera",
 35:     "code": "VS Code",
 36:     "cursor": "Cursor",
 37:     "devenv": "Visual Studio",
 38:     "idea64": "IntelliJ IDEA",
 39:     "pycharm64": "PyCharm",
 40:     "windowsterminal": "Windows Terminal",
 41:     "cmd": "Command Prompt",
 42:     "powershell": "PowerShell",
 43:     "pwsh": "PowerShell",
 44:     "explorer": "File Explorer",
 45:     "claude": "Claude",
 46:     "winword": "Word",
 47:     "excel": "Excel",
 48:     "powerpnt": "PowerPoint",
 49:     "outlook": "Outlook",
 50:     "olk": "Outlook",
 51:     "onenote": "OneNote",
 52:     "teams": "Microsoft Teams",
 53:     "ms-teams": "Microsoft Teams",
 54:     "telegram": "Telegram",
 55:     "whatsapp": "WhatsApp",
 56:     "spotify": "Spotify",
 57:     "vlc": "VLC",
 58:     "notepad": "Notepad",
 59:     "unity": "Unity",
 60:     "slack": "Slack",
 61:     "discord": "Discord",
 62:     "zoom": "Zoom",
 63:     "obs64": "OBS Studio",
 64:     "photoshop": "Photoshop",
 65:     "afterfx": "After Effects",
 66:     "premiere": "Premiere Pro",
 67: }
 68: 
 69: _IGNORE_EXES = {
 70:     "lockapp",
 71:     "searchhost",
 72:     "shellexperiencehost",
 73:     "startmenuexperiencehost",
 74:     "applicationframehost",
 75: }
 76: 
 77: _started = False
 78: _lock = threading.Lock()
 79: _stop_event = threading.Event()
 80: _current = ""
 81: 
 82: 
 83: def _connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
 84:     p = Path(db_path) if db_path else DB_PATH
 85:     p.parent.mkdir(parents=True, exist_ok=True)
 86:     con = sqlite3.connect(str(p), timeout=10, check_same_thread=False)
 87:     con.execute(
 88:         "CREATE TABLE IF NOT EXISTS usage "
 89:         "(day TEXT, app TEXT, seconds INTEGER, PRIMARY KEY (day, app))"
 90:     )
 91:     return con
 92: 
 93: 
 94: def foreground_app_name() -> Optional[str]:
 95:     """Return friendly name of active foreground app (Windows), or None if idle/ignored."""
 96:     if sys.platform != "win32":
 97:         return None
 98:     import ctypes
 99:     import ctypes.wintypes as w
100:     import psutil
101: 
102:     user32 = ctypes.windll.user32
103:     kernel32 = ctypes.windll.kernel32
104: 
105:     class LASTINPUTINFO(ctypes.Structure):
106:         _fields_ = [("cbSize", w.UINT), ("dwTime", w.DWORD)]
107: 
108:     info = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
109:     if user32.GetLastInputInfo(ctypes.byref(info)):
110:         idle_ms = (kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF
111:         if idle_ms / 1000.0 > IDLE_LIMIT_S:
112:             return None
113: 
114:     hwnd = user32.GetForegroundWindow()
115:     if not hwnd:
116:         return None
117:     pid = w.DWORD()
118:     user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
119:     try:
120:         exe = psutil.Process(pid.value).name()
121:     except (psutil.Error, ValueError):
122:         return None
123:     key = exe.lower().removesuffix(".exe")
124:     if key in _IGNORE_EXES:
125:         return None
126:     return FRIENDLY_APP_NAMES.get(key, key.replace("_", " ").title())
127: 
128: 
129: def _sample_loop(stop_event: Optional[threading.Event] = None) -> None:
130:     global _current
131:     ev = stop_event or _stop_event
132:     con = _connect()
133:     try:
134:         while not ev.is_set():
135:             try:
136:                 app = foreground_app_name()
137:                 _current = app or ""
138:                 if app:
139:                     with con:
140:                         con.execute(
141:                             "INSERT INTO usage VALUES (?, ?, ?) "
142:                             "ON CONFLICT(day, app) DO UPDATE SET seconds = seconds + ?",
143:                             (date.today().isoformat(), app, INTERVAL_S, INTERVAL_S),
144:                         )
145:             except Exception:
146:                 logger.debug("App tracker sample failed", exc_info=True)
147:             if ev.wait(INTERVAL_S):
148:                 break
149:     finally:
150:         con.close()
151: 
152: 
153: def start() -> None:
154:     """Start the background foreground app sampler once (Windows only)."""
155:     global _started
156:     with _lock:
157:         if _started or sys.platform != "win32":
158:             return
159:         _started = True
160:         _stop_event.clear()
161:     threading.Thread(target=_sample_loop, name="nexus-app-tracker", daemon=True).start()
162: 
163: 
164: def stop() -> None:
165:     """Stop the background foreground app sampler."""
166:     global _started
167:     with _lock:
168:         _stop_event.set()
169:         _started = False
170: 
171: 
172: class AppTracker:
173:     """Lifecycle & query wrapper around the foreground app SQLite sampler."""
174: 
175:     def __init__(self, db_path: Optional[Path] = None) -> None:
176:         self._db_path = Path(db_path) if db_path else None
177:         self._stop_event = threading.Event()
178:         self._thread: Optional[threading.Thread] = None
179:         self._lock = threading.Lock()
180: 
181:     def start(self) -> None:
182:         if self._db_path is None:
183:             start()
184:             return
185:         with self._lock:
186:             if self._thread is not None and self._thread.is_alive():
187:                 return
188:             if sys.platform != "win32":
189:                 return
190:             self._stop_event.clear()
191:             self._thread = threading.Thread(
192:                 target=_sample_loop,
193:                 args=(self._stop_event,),
194:                 name="nexus-app-tracker",
195:                 daemon=True,
196:             )
197:             self._thread.start()
198: 
199:     def stop(self) -> None:
200:         if self._db_path is None:
201:             stop()
202:             return
203:         with self._lock:
204:             self._stop_event.set()
205:             self._thread = None
206: 
207:     def summary(self, days: int = 1, top: int = 12) -> List[Dict[str, Any]]:
208:         """Return aggregated foreground app usage `[{'app': ..., 'seconds': ...}]` over *days*."""
209:         n_days = max(1, min(int(days or 1), 90))
210:         since = (date.today() - timedelta(days=n_days - 1)).isoformat()
211:         con = _connect(self._db_path)
212:         try:
213:             rows = con.execute(
214:                 "SELECT app, SUM(seconds) AS total_sec FROM usage "
215:                 "WHERE day >= ? GROUP BY app ORDER BY total_sec DESC LIMIT ?",
216:                 (since, max(1, min(int(top or 12), 50))),
217:             ).fetchall()
218:         finally:
219:             con.close()
220:         return [{"app": str(app_name), "seconds": int(sec or 0)} for app_name, sec in rows]
221: 
222: 
223: @lru_cache(maxsize=1)
224: def get_app_tracker() -> AppTracker:
225:     """Return the singleton AppTracker instance."""
226:     return AppTracker()
227: 
228: 
229: def record_sample(app_name: str, seconds: int = INTERVAL_S, day: Optional[date] = None, db_path: Optional[Path] = None) -> None:
230:     """Record a foreground app sample explicitly (used for testing/manual hooks)."""
231:     d = (day or date.today()).isoformat()
232:     with _connect(db_path) as con:
233:         con.execute(
234:             "INSERT INTO usage VALUES (?, ?, ?) "
235:             "ON CONFLICT(day, app) DO UPDATE SET seconds = seconds + ?",
236:             (d, app_name, int(seconds), int(seconds)),
237:         )
238: 
239: 
240: def usage(day: str = "today", top: int = 10, db_path: Optional[Path] = None) -> Dict[str, Any]:
241:     """Return per-app usage minutes for 'today', 'yesterday', or YYYY-MM-DD."""
242:     raw = str(day or "today").lower().strip()
243:     d = {"today": date.today(), "yesterday": date.today() - timedelta(days=1)}.get(raw)
244:     if d is None:
245:         try:
246:             d = date.fromisoformat(raw)
247:         except ValueError:
248:             d = date.today()
249: 
250:     con = _connect(db_path)
251:     try:
252:         rows = con.execute(
253:             "SELECT app, seconds FROM usage WHERE day = ? ORDER BY seconds DESC LIMIT ?",
254:             (d.isoformat(), max(1, min(int(top or 10), 30))),
255:         ).fetchall()
256:     finally:
257:         con.close()
258: 
259:     return {
260:         "day": d.isoformat(),
261:         "total_minutes": round(sum(s for _, s in rows) / 60),
262:         "apps": [{"app": a, "minutes": round(s / 60, 1)} for a, s in rows],
263:         "current_app": _current or None,
264:     }
````

## File: nexus_brain/approval_store.py
````python
  1: """
  2: NEXUS AI v4.0 — SQLite Proactive Action Approval Store & Permission Memory
  3: Merged from OpenUltron (`tools/approval_store.py`, `tools/proactive_tools.py`).
  4: 
  5: Tracks proposed autonomous/risky actions across tiers (`trivial`, `low`, `medium`, `high`),
  6: remembers `always_approve` / `always_deny` permission patterns, and parses shorthand
  7: user confirmation messages (`yes <id>`, `always yes <id>`, `no all`).
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import json
 13: import re
 14: import sqlite3
 15: import threading
 16: import uuid
 17: from dataclasses import dataclass
 18: from datetime import datetime, timedelta, timezone
 19: from functools import lru_cache
 20: from pathlib import Path
 21: from typing import Any, Dict, List, Optional, Tuple
 22: 
 23: from nexus_config.settings import APP_ROOT
 24: 
 25: DECISION_ALWAYS_APPROVE = "always_approve"
 26: DECISION_ALWAYS_DENY = "always_deny"
 27: DECISION_ASK = "ask"
 28: 
 29: STATUS_PENDING = "pending"
 30: STATUS_APPROVED = "approved"
 31: STATUS_DENIED = "denied"
 32: STATUS_EXPIRED = "expired"
 33: STATUS_EXECUTED = "executed"
 34: 
 35: TIER_TRIVIAL = "trivial"
 36: TIER_LOW = "low"
 37: TIER_MEDIUM = "medium"
 38: TIER_HIGH = "high"
 39: 
 40: 
 41: @dataclass
 42: class PendingAction:
 43:     id: str
 44:     action_type: str
 45:     description: str
 46:     payload: Dict[str, Any]
 47:     permission_key: str
 48:     tier: str
 49:     status: str = STATUS_PENDING
 50:     created_at: str = ""
 51:     expires_at: str = ""
 52:     notification_sent: bool = False
 53:     decision_at: Optional[str] = None
 54: 
 55:     @classmethod
 56:     def from_row(cls, row: tuple) -> "PendingAction":
 57:         id_, atype, desc, payload_json, pkey, tier, status, cat, eat, notif, dat = row
 58:         return cls(
 59:             id=id_,
 60:             action_type=atype,
 61:             description=desc,
 62:             payload=json.loads(payload_json) if payload_json else {},
 63:             permission_key=pkey,
 64:             tier=tier,
 65:             status=status,
 66:             created_at=cat or "",
 67:             expires_at=eat or "",
 68:             notification_sent=bool(notif),
 69:             decision_at=dat,
 70:         )
 71: 
 72: 
 73: @dataclass
 74: class PermissionRule:
 75:     permission_key: str
 76:     decision: str
 77:     times_approved: int = 0
 78:     times_denied: int = 0
 79:     last_updated: str = ""
 80:     notes: str = ""
 81: 
 82:     @classmethod
 83:     def from_row(cls, row: tuple) -> "PermissionRule":
 84:         return cls(
 85:             permission_key=row[0],
 86:             decision=row[1],
 87:             times_approved=row[2],
 88:             times_denied=row[3],
 89:             last_updated=row[4] or "",
 90:             notes=row[5] or "",
 91:         )
 92: 
 93: 
 94: class ApprovalStore:
 95:     """SQLite store for pending confirmations and permission memory."""
 96: 
 97:     def __init__(self, db_path: Optional[str] = None) -> None:
 98:         p = Path(db_path) if db_path else (APP_ROOT / "db" / "approvals.db")
 99:         self._db_path = str(p)
100:         p.parent.mkdir(parents=True, exist_ok=True)
101:         self._lock = threading.Lock()
102:         self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
103:         self._conn.execute("PRAGMA journal_mode=WAL")
104:         self._create_tables()
105: 
106:     def _create_tables(self) -> None:
107:         self._conn.executescript(
108:             """
109:             CREATE TABLE IF NOT EXISTS pending_actions (
110:                 id TEXT PRIMARY KEY,
111:                 action_type TEXT NOT NULL,
112:                 description TEXT NOT NULL,
113:                 payload TEXT NOT NULL,
114:                 permission_key TEXT NOT NULL,
115:                 tier TEXT NOT NULL,
116:                 status TEXT NOT NULL DEFAULT 'pending',
117:                 created_at TEXT NOT NULL,
118:                 expires_at TEXT NOT NULL,
119:                 notification_sent INTEGER NOT NULL DEFAULT 0,
120:                 decision_at TEXT
121:             );
122:             CREATE TABLE IF NOT EXISTS permission_memory (
123:                 permission_key TEXT PRIMARY KEY,
124:                 decision TEXT NOT NULL,
125:                 times_approved INTEGER NOT NULL DEFAULT 0,
126:                 times_denied INTEGER NOT NULL DEFAULT 0,
127:                 last_updated TEXT NOT NULL,
128:                 notes TEXT NOT NULL DEFAULT ''
129:             );
130:             """
131:         )
132:         self._conn.commit()
133: 
134:     def queue_action(
135:         self,
136:         action_type: str,
137:         description: str,
138:         payload: Dict[str, Any],
139:         permission_key: str,
140:         tier: str = TIER_MEDIUM,
141:         ttl_hours: int = 24,
142:     ) -> PendingAction:
143:         now = datetime.now(timezone.utc)
144:         rule = self.get_permission(permission_key)
145:         initial_status = STATUS_PENDING
146:         if tier != TIER_HIGH and rule is not None:
147:             if rule.decision == DECISION_ALWAYS_APPROVE:
148:                 initial_status = STATUS_APPROVED
149:             elif rule.decision == DECISION_ALWAYS_DENY:
150:                 initial_status = STATUS_DENIED
151:         elif tier == TIER_TRIVIAL:
152:             initial_status = STATUS_APPROVED
153: 
154:         act = PendingAction(
155:             id=uuid.uuid4().hex[:12],
156:             action_type=action_type,
157:             description=description,
158:             payload=payload,
159:             permission_key=permission_key,
160:             tier=tier,
161:             status=initial_status,
162:             created_at=now.isoformat(),
163:             expires_at=(now + timedelta(hours=ttl_hours)).isoformat(),
164:         )
165:         with self._lock:
166:             self._conn.execute(
167:                 "INSERT OR REPLACE INTO pending_actions "
168:                 "(id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at) "
169:                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
170:                 (
171:                     act.id,
172:                     act.action_type,
173:                     act.description,
174:                     json.dumps(act.payload),
175:                     act.permission_key,
176:                     act.tier,
177:                     act.status,
178:                     act.created_at,
179:                     act.expires_at,
180:                     0,
181:                     None,
182:                 ),
183:             )
184:             self._conn.commit()
185:         return act
186: 
187:     def get_action(self, action_id: str) -> Optional[PendingAction]:
188:         with self._lock:
189:             row = self._conn.execute(
190:                 "SELECT id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at "
191:                 "FROM pending_actions WHERE id = ?",
192:                 (action_id,),
193:             ).fetchone()
194:         return PendingAction.from_row(row) if row else None
195: 
196:     def list_pending(self) -> List[PendingAction]:
197:         now = datetime.now(timezone.utc).isoformat()
198:         with self._lock:
199:             rows = self._conn.execute(
200:                 "SELECT id, action_type, description, payload, permission_key, tier, status, created_at, expires_at, notification_sent, decision_at "
201:                 "FROM pending_actions WHERE status = ? AND expires_at > ? ORDER BY created_at",
202:                 (STATUS_PENDING, now),
203:             ).fetchall()
204:         return [PendingAction.from_row(r) for r in rows]
205: 
206:     def update_payload(self, action_id: str, payload: Dict[str, Any]) -> bool:
207:         """Edit the proposed payload of a pending action before approval."""
208:         with self._lock:
209:             cur = self._conn.execute(
210:                 "UPDATE pending_actions SET payload = ? WHERE id = ?",
211:                 (json.dumps(payload), action_id),
212:             )
213:             self._conn.commit()
214:             return cur.rowcount > 0
215: 
216:     def update_status(self, action_id: str, status: str) -> None:
217:         now = datetime.now(timezone.utc).isoformat()
218:         with self._lock:
219:             self._conn.execute(
220:                 "UPDATE pending_actions SET status = ?, decision_at = ? WHERE id = ?",
221:                 (status, now, action_id),
222:             )
223:             self._conn.commit()
224: 
225:     def expire_stale(self) -> int:
226:         now = datetime.now(timezone.utc).isoformat()
227:         with self._lock:
228:             cur = self._conn.execute(
229:                 "UPDATE pending_actions SET status = ? WHERE status = ? AND expires_at <= ?",
230:                 (STATUS_EXPIRED, STATUS_PENDING, now),
231:             )
232:             self._conn.commit()
233:             return cur.rowcount
234: 
235:     def get_permission(self, permission_key: str) -> Optional[PermissionRule]:
236:         with self._lock:
237:             row = self._conn.execute(
238:                 "SELECT permission_key, decision, times_approved, times_denied, last_updated, notes "
239:                 "FROM permission_memory WHERE permission_key = ?",
240:                 (permission_key,),
241:             ).fetchone()
242:         return PermissionRule.from_row(row) if row else None
243: 
244:     def set_permission(
245:         self,
246:         permission_key: str,
247:         decision: str,
248:         *,
249:         approved: bool = False,
250:         notes: str = "",
251:     ) -> None:
252:         now = datetime.now(timezone.utc).isoformat()
253:         existing = self.get_permission(permission_key)
254:         with self._lock:
255:             if existing:
256:                 ta = existing.times_approved + (1 if approved else 0)
257:                 td = existing.times_denied + (0 if approved else 1)
258:                 self._conn.execute(
259:                     "UPDATE permission_memory SET decision = ?, times_approved = ?, times_denied = ?, last_updated = ?, notes = ? "
260:                     "WHERE permission_key = ?",
261:                     (decision, ta, td, now, notes or existing.notes, permission_key),
262:                 )
263:             else:
264:                 self._conn.execute(
265:                     "INSERT INTO permission_memory (permission_key, decision, times_approved, times_denied, last_updated, notes) "
266:                     "VALUES (?, ?, ?, ?, ?, ?)",
267:                     (permission_key, decision, 1 if approved else 0, 0 if approved else 1, now, notes),
268:                 )
269:             self._conn.commit()
270: 
271:     def record_decision(
272:         self, action_id: str, approved: bool, *, remember: bool = False, notes: str = ""
273:     ) -> Optional[PendingAction]:
274:         act = self.get_action(action_id)
275:         if not act:
276:             return None
277:         new_status = STATUS_APPROVED if approved else STATUS_DENIED
278:         self.update_status(action_id, new_status)
279:         if remember and act.tier != TIER_HIGH:
280:             self.set_permission(
281:                 act.permission_key,
282:                 DECISION_ALWAYS_APPROVE if approved else DECISION_ALWAYS_DENY,
283:                 approved=approved,
284:                 notes=notes,
285:             )
286:         return self.get_action(action_id)
287: 
288:     def parse_response(self, text: str) -> List[Tuple[str, str]]:
289:         """Parse messages like 'yes <id>', 'always yes <id>', 'yes all', 'no all'."""
290:         raw = (text or "").strip().lower()
291:         outcomes: List[Tuple[str, str]] = []
292:         if re.fullmatch(r"(?:yes|approve)\s+all", raw):
293:             for act in self.list_pending():
294:                 self.record_decision(act.id, True)
295:                 outcomes.append((act.id, STATUS_APPROVED))
296:             return outcomes
297:         if re.fullmatch(r"(?:no|deny|cancel)\s+all", raw):
298:             for act in self.list_pending():
299:                 self.record_decision(act.id, False)
300:                 outcomes.append((act.id, STATUS_DENIED))
301:             return outcomes
302: 
303:         m = re.match(r"^(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)\s+([a-f0-9]{6,16})$", raw)
304:         if not m:
305:             m = re.match(r"^([a-f0-9]{6,16})\s+(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)$", raw)
306:             if m:
307:                 aid, always, verb = m.group(1), m.group(2), m.group(3)
308:             else:
309:                 return outcomes
310:         else:
311:             always, verb, aid = m.group(1), m.group(2), m.group(3)
312: 
313:         approved = verb in ("yes", "approve", "ok")
314:         updated = self.record_decision(aid, approved, remember=bool(always))
315:         if updated:
316:             outcomes.append((aid, updated.status))
317:         return outcomes
318: 
319:     def close(self) -> None:
320:         with self._lock:
321:             self._conn.close()
322: 
323: 
324: @lru_cache(maxsize=1)
325: def get_approval_store() -> ApprovalStore:
326:     return ApprovalStore()
````

## File: nexus_brain/events.py
````python
  1: """
  2: NEXUS AI v4.0 — Typed event bus for backend↔UI communication.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: All events are typed dataclasses. The UI subscribes ONLY to:
  6:   - AssistantTextDelta / AssistantTextFinal (for chat rendering)
  7:   - UIStateChange (idle/listening/thinking/speaking/error)
  8:   - ToolProgress (optional, for DAG visualization)
  9: 
 10: ToolCall, ToolResult, Trace, Error go ONLY to audit/debug log — NEVER to chat.
 11: """
 12: 
 13: from dataclasses import dataclass, field
 14: from datetime import datetime, timezone
 15: from enum import Enum
 16: from typing import Any, Dict, Optional, List, Callable, Awaitable
 17: from uuid import uuid4
 18: import asyncio
 19: import logging
 20: 
 21: logger = logging.getLogger("nexus.events")
 22: 
 23: 
 24: class EventType(str, Enum):
 25:     # Chat rendering (UI sees these)
 26:     ASSISTANT_TEXT_DELTA = "assistant_text_delta"
 27:     ASSISTANT_TEXT_FINAL = "assistant_text_final"
 28:     USER_MESSAGE = "user_message"
 29:     
 30:     # UI state (UI sees these)
 31:     UI_STATE_CHANGE = "ui_state_change"
 32:     TOOL_PROGRESS = "tool_progress"
 33:     
 34:     # Backend-only (audit/debug log only)
 35:     TOOL_CALL = "tool_call"
 36:     TOOL_RESULT = "tool_result"
 37:     TRACE = "trace"
 38:     ERROR = "error"
 39:     AGENT_THINKING = "agent_thinking"
 40:     MEMORY_RETRIEVAL = "memory_retrieval"
 41:     LLM_REQUEST = "llm_request"
 42:     LLM_RESPONSE = "llm_response"
 43: 
 44: 
 45: class UIState(str, Enum):
 46:     IDLE = "idle"
 47:     LISTENING = "listening"
 48:     THINKING = "thinking"
 49:     SPEAKING = "speaking"
 50:     ERROR = "error"
 51: 
 52: 
 53: @dataclass
 54: class BaseEvent:
 55:     """Base class for all events."""
 56:     event_type: EventType = field(default=EventType.TRACE)
 57:     request_id: str = field(default_factory=lambda: uuid4().hex[:12])
 58:     timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
 59:     metadata: Dict[str, Any] = field(default_factory=dict)
 60: 
 61: 
 62: # ── Chat Events (UI RENDERED) ────────────────────────────────────────────────
 63: 
 64: @dataclass
 65: class AssistantTextDelta(BaseEvent):
 66:     """Streaming text chunk from response AI."""
 67:     content: str = ""
 68:     is_first: bool = False
 69:     
 70:     def __post_init__(self):
 71:         self.event_type = EventType.ASSISTANT_TEXT_DELTA
 72: 
 73: 
 74: @dataclass
 75: class AssistantTextFinal(BaseEvent):
 76:     """Final complete response from response AI."""
 77:     content: str = ""
 78:     intent: str = ""
 79:     
 80:     def __post_init__(self):
 81:         self.event_type = EventType.ASSISTANT_TEXT_FINAL
 82: 
 83: 
 84: @dataclass
 85: class UserMessage(BaseEvent):
 86:     """User message (typed or transcribed)."""
 87:     content: str = ""
 88:     source: str = "text"  # "text" | "voice"
 89:     
 90:     def __post_init__(self):
 91:         self.event_type = EventType.USER_MESSAGE
 92: 
 93: 
 94: # ── UI State Events (UI RENDERED) ────────────────────────────────────────────
 95: 
 96: @dataclass
 97: class UIStateChange(BaseEvent):
 98:     """UI state transition for HUD/overlay."""
 99:     state: UIState = UIState.IDLE
100:     detail: str = ""
101:     
102:     def __post_init__(self):
103:         self.event_type = EventType.UI_STATE_CHANGE
104: 
105: 
106: @dataclass
107: class ToolProgress(BaseEvent):
108:     """Tool execution progress for DAG visualization."""
109:     tool_name: str = ""
110:     status: str = "pending"  # "pending" | "running" | "success" | "failed" | "skipped"
111:     progress: float = 0.0
112:     message: str = ""
113:     
114:     def __post_init__(self):
115:         self.event_type = EventType.TOOL_PROGRESS
116: 
117: 
118: # ── Backend-Only Events (AUDIT LOG ONLY - NEVER TO CHAT) ─────────────────────
119: 
120: @dataclass
121: class ToolCall(BaseEvent):
122:     """Tool invocation (backend only)."""
123:     tool_name: str = ""
124:     arguments: Dict[str, Any] = field(default_factory=dict)
125:     is_ui: bool = False
126:     
127:     def __post_init__(self):
128:         self.event_type = EventType.TOOL_CALL
129: 
130: 
131: @dataclass
132: class ToolResult(BaseEvent):
133:     """Tool execution result (backend only)."""
134:     tool_name: str = ""
135:     success: bool = False
136:     result: Any = None
137:     error: Optional[str] = None
138:     duration_ms: float = 0.0
139:     verified: bool = False
140:     verification_detail: str = ""
141:     
142:     def __post_init__(self):
143:         self.event_type = EventType.TOOL_RESULT
144: 
145: 
146: @dataclass
147: class Trace(BaseEvent):
148:     """Internal trace/debug event (backend only)."""
149:     message: str = ""
150:     level: str = "debug"  # debug | info | warning
151:     component: str = ""
152:     
153:     def __post_init__(self):
154:         self.event_type = EventType.TRACE
155: 
156: 
157: @dataclass
158: class ErrorEvent(BaseEvent):
159:     """Error event (backend only)."""
160:     error: str = ""
161:     component: str = ""
162:     recoverable: bool = True
163:     user_message: str = ""
164:     
165:     def __post_init__(self):
166:         self.event_type = EventType.ERROR
167: 
168: 
169: @dataclass
170: class AgentThinking(BaseEvent):
171:     """Agent reasoning step (backend only)."""
172:     step: str = ""
173:     detail: str = ""
174:     
175:     def __post_init__(self):
176:         self.event_type = EventType.AGENT_THINKING
177: 
178: 
179: @dataclass
180: class MemoryRetrieval(BaseEvent):
181:     """Memory retrieval event (backend only)."""
182:     query: str = ""
183:     collections: List[str] = field(default_factory=list)
184:     result_count: int = 0
185:     duration_ms: float = 0.0
186:     
187:     def __post_init__(self):
188:         self.event_type = EventType.MEMORY_RETRIEVAL
189: 
190: 
191: @dataclass
192: class LLMRequest(BaseEvent):
193:     """LLM request sent (backend only)."""
194:     model: str = ""
195:     provider: str = ""
196:     role: str = ""
197:     messages_count: int = 0
198:     estimated_tokens: int = 0
199:     
200:     def __post_init__(self):
201:         self.event_type = EventType.LLM_REQUEST
202: 
203: 
204: @dataclass
205: class LLMResponse(BaseEvent):
206:     """LLM response received (backend only)."""
207:     model: str = ""
208:     provider: str = ""
209:     role: str = ""
210:     tokens_in: int = 0
211:     tokens_out: int = 0
212:     duration_ms: float = 0.0
213:     streamed: bool = False
214:     success: bool = False
215:     error: Optional[str] = None
216:     
217:     def __post_init__(self):
218:         self.event_type = EventType.LLM_RESPONSE
219: 
220: 
221: # ── Event Bus ────────────────────────────────────────────────────────────────
222: 
223: EventHandler = Callable[[BaseEvent], Awaitable[None]]
224: 
225: 
226: class EventBus:
227:     """
228:     Typed event bus with sync and async subscription.
229:     
230:     Separates UI events (delivered to UI queue) from backend events
231:     (delivered to audit log only).
232:     """
233:     
234:     UI_EVENT_TYPES = {
235:         EventType.ASSISTANT_TEXT_DELTA,
236:         EventType.ASSISTANT_TEXT_FINAL,
237:         EventType.USER_MESSAGE,
238:         EventType.UI_STATE_CHANGE,
239:         EventType.TOOL_PROGRESS,
240:     }
241:     
242:     BACKEND_EVENT_TYPES = {
243:         EventType.TOOL_CALL,
244:         EventType.TOOL_RESULT,
245:         EventType.TRACE,
246:         EventType.ERROR,
247:         EventType.AGENT_THINKING,
248:         EventType.MEMORY_RETRIEVAL,
249:         EventType.LLM_REQUEST,
250:         EventType.LLM_RESPONSE,
251:     }
252: 
253:     def __init__(self):
254:         self._subscribers: Dict[EventType, List[EventHandler]] = {}
255:         self._ui_queue: Optional[asyncio.Queue] = None
256:         self._audit_queue: Optional[asyncio.Queue] = None
257:         self._wildcard_handlers: List[EventHandler] = []
258: 
259:     def set_queues(self, ui_queue: asyncio.Queue, audit_queue: asyncio.Queue) -> None:
260:         self._ui_queue = ui_queue
261:         self._audit_queue = audit_queue
262: 
263:     def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
264:         handlers = self._subscribers.setdefault(event_type, [])
265:         if handler not in handlers:
266:             handlers.append(handler)
267: 
268:     def unsubscribe(self, event_type: EventType, handler: EventHandler) -> bool:
269:         handlers = self._subscribers.get(event_type)
270:         if not handlers or handler not in handlers:
271:             return False
272:         handlers.remove(handler)
273:         return True
274: 
275:     def subscribe_all(self, handler: EventHandler) -> None:
276:         if handler not in self._wildcard_handlers:
277:             self._wildcard_handlers.append(handler)
278: 
279:     def unsubscribe_all(self, handler: EventHandler) -> bool:
280:         if handler in self._wildcard_handlers:
281:             self._wildcard_handlers.remove(handler)
282:             return True
283:         return False
284: 
285:     async def emit(self, event: BaseEvent) -> None:
286:         """Emit event to all subscribers and appropriate queues."""
287:         # Type-specific handlers
288:         for handler in self._subscribers.get(event.event_type, []):
289:             try:
290:                 await handler(event)
291:             except Exception as e:
292:                 logger.error(f"Event handler error for {event.event_type}: {e}")
293: 
294:         # Wildcard handlers
295:         for handler in self._wildcard_handlers:
296:             try:
297:                 await handler(event)
298:             except Exception as e:
299:                 logger.error(f"Wildcard handler error: {e}")
300: 
301:         # Route to queues
302:         if event.event_type in self.UI_EVENT_TYPES and self._ui_queue:
303:             try:
304:                 self._ui_queue.put_nowait(event)
305:             except asyncio.QueueFull:
306:                 logger.warning(f"UI queue full, dropping {event.event_type}")
307: 
308:         if event.event_type in self.BACKEND_EVENT_TYPES and self._audit_queue:
309:             try:
310:                 self._audit_queue.put_nowait(event)
311:             except asyncio.QueueFull:
312:                 logger.warning(f"Audit queue full, dropping {event.event_type}")
313: 
314:     def emit_sync(self, event: BaseEvent) -> None:
315:         """Emit event synchronously (for non-async contexts)."""
316:         # Type-specific handlers
317:         for handler in self._subscribers.get(event.event_type, []):
318:             try:
319:                 if asyncio.iscoroutinefunction(handler):
320:                     asyncio.create_task(handler(event))
321:                 else:
322:                     handler(event)
323:             except Exception as e:
324:                 logger.error(f"Sync handler error for {event.event_type}: {e}")
325: 
326:         # Route to queues
327:         if event.event_type in self.UI_EVENT_TYPES and self._ui_queue:
328:             try:
329:                 self._ui_queue.put_nowait(event)
330:             except asyncio.QueueFull:
331:                 pass
332: 
333:         if event.event_type in self.BACKEND_EVENT_TYPES and self._audit_queue:
334:             try:
335:                 self._audit_queue.put_nowait(event)
336:             except asyncio.QueueFull:
337:                 pass
338: 
339: 
340: # Global event bus instance
341: _event_bus: Optional[EventBus] = None
342: 
343: 
344: def get_event_bus() -> EventBus:
345:     global _event_bus
346:     if _event_bus is None:
347:         _event_bus = EventBus()
348:     return _event_bus
349: 
350: 
351: def set_event_bus(bus: EventBus) -> None:
352:     global _event_bus
353:     _event_bus = bus
354: 
355: 
356: # Convenience emitters
357: async def emit_ui_text_delta(request_id: str, content: str, is_first: bool = False) -> None:
358:     await get_event_bus().emit(AssistantTextDelta(request_id=request_id, content=content, is_first=is_first))
359: 
360: 
361: async def emit_ui_text_final(request_id: str, content: str, intent: str = "") -> None:
362:     await get_event_bus().emit(AssistantTextFinal(request_id=request_id, content=content, intent=intent))
363: 
364: 
365: async def emit_ui_state(state: UIState, detail: str = "", request_id: str = "") -> None:
366:     await get_event_bus().emit(UIStateChange(request_id=request_id or uuid4().hex[:12], state=state, detail=detail))
367: 
368: 
369: async def emit_user_message(request_id: str, content: str, source: str = "text") -> None:
370:     await get_event_bus().emit(UserMessage(request_id=request_id, content=content, source=source))
371: 
372: 
373: async def emit_tool_call(request_id: str, tool_name: str, arguments: Dict[str, Any], is_ui: bool = False) -> None:
374:     await get_event_bus().emit(ToolCall(request_id=request_id, tool_name=tool_name, arguments=arguments, is_ui=is_ui))
375: 
376: 
377: async def emit_tool_result(
378:     request_id: str,
379:     tool_name: str,
380:     success: bool,
381:     result: Any = None,
382:     error: Optional[str] = None,
383:     duration_ms: float = 0.0,
384:     verified: bool = False,
385:     verification_detail: str = "",
386: ) -> None:
387:     await get_event_bus().emit(ToolResult(
388:         request_id=request_id,
389:         tool_name=tool_name,
390:         success=success,
391:         result=result,
392:         error=error,
393:         duration_ms=duration_ms,
394:         verified=verified,
395:         verification_detail=verification_detail,
396:     ))
397: 
398: 
399: async def emit_trace(request_id: str, message: str, level: str = "debug", component: str = "") -> None:
400:     await get_event_bus().emit(Trace(request_id=request_id, message=message, level=level, component=component))
401: 
402: 
403: async def emit_error(
404:     request_id: str,
405:     error: str,
406:     component: str = "",
407:     recoverable: bool = True,
408:     user_message: str = "",
409: ) -> None:
410:     await get_event_bus().emit(ErrorEvent(
411:         request_id=request_id,
412:         error=error,
413:         component=component,
414:         recoverable=recoverable,
415:         user_message=user_message,
416:     ))
````

## File: nexus_brain/loop_guard.py
````python
  1: """
  2: NEXUS AI v4.0 — Agent Loop Guard
  3: Inspired by OpenJarvis LoopGuard.
  4: 
  5: Detects and breaks degenerate tool-calling loops:
  6:   1. Identical-call repetition (SHA-256 of tool_name + arguments)
  7:   2. Ping-pong cycling (A-B-A-B or A-B-C-A-B-C)
  8:   3. Per-tool call budget cap
  9:   4. Warn-before-block on first cycle detection
 10: """
 11: 
 12: from __future__ import annotations
 13: 
 14: from collections import deque
 15: from dataclasses import dataclass, field
 16: import hashlib
 17: from typing import Any, Dict, Optional, Set
 18: 
 19: 
 20: @dataclass(slots=True)
 21: class LoopGuardConfig:
 22:     enabled: bool = True
 23:     max_identical_calls: int = 3
 24:     ping_pong_window: int = 6
 25:     per_tool_budget: int = 12
 26:     warn_before_block: bool = True
 27: 
 28: 
 29: @dataclass(slots=True)
 30: class LoopVerdict:
 31:     blocked: bool = False
 32:     warned: bool = False
 33:     reason: str = ""
 34:     _warn_key: str = field(default="", repr=False, compare=False)
 35: 
 36: 
 37: class LoopGuard:
 38:     """Tracks tool calls within a single agent run to prevent infinite loops."""
 39: 
 40:     def __init__(self, config: Optional[LoopGuardConfig] = None) -> None:
 41:         self._config = config or LoopGuardConfig()
 42:         self._call_counts: Dict[str, int] = {}
 43:         self._per_tool_counts: Dict[str, int] = {}
 44:         self._tool_seq: deque[str] = deque(maxlen=self._config.ping_pong_window * 2)
 45:         self._warned_keys: Set[str] = set()
 46: 
 47:     def check_call(self, tool_name: str, arguments: str = "") -> LoopVerdict:
 48:         if not self._config.enabled:
 49:             return LoopVerdict()
 50: 
 51:         call_hash = hashlib.sha256(f"{tool_name}:{arguments}".encode("utf-8", errors="ignore")).hexdigest()[:16]
 52:         self._call_counts[call_hash] = self._call_counts.get(call_hash, 0) + 1
 53:         if self._call_counts[call_hash] > self._config.max_identical_calls:
 54:             verdict = LoopVerdict(
 55:                 blocked=True,
 56:                 reason=(
 57:                     f"Identical call to '{tool_name}' repeated "
 58:                     f"{self._call_counts[call_hash]} times (max {self._config.max_identical_calls}). "
 59:                     f"Try a different tool or parameters."
 60:                 ),
 61:                 _warn_key=f"identical:{call_hash}",
 62:             )
 63:             return self._apply_warn_policy(verdict)
 64: 
 65:         self._per_tool_counts[tool_name] = self._per_tool_counts.get(tool_name, 0) + 1
 66:         if self._per_tool_counts[tool_name] > self._config.per_tool_budget:
 67:             verdict = LoopVerdict(
 68:                 blocked=True,
 69:                 reason=f"Tool '{tool_name}' exceeded per-run budget ({self._config.per_tool_budget}).",
 70:                 _warn_key=f"budget:{tool_name}",
 71:             )
 72:             return self._apply_warn_policy(verdict)
 73: 
 74:         self._tool_seq.append(tool_name)
 75:         cycle_len = self._detect_ping_pong()
 76:         if cycle_len:
 77:             verdict = LoopVerdict(
 78:                 blocked=True,
 79:                 reason=f"Detected ping-pong tool loop of cycle length {cycle_len} ending at '{tool_name}'.",
 80:                 _warn_key=f"pingpong:{cycle_len}:{tool_name}",
 81:             )
 82:             return self._apply_warn_policy(verdict)
 83: 
 84:         return LoopVerdict()
 85: 
 86:     @staticmethod
 87:     def _msg_role(msg: Any) -> str:
 88:         if isinstance(msg, dict):
 89:             return str(msg.get("role", "")).lower()
 90:         role = getattr(msg, "role", getattr(msg, "type", ""))
 91:         return str(getattr(role, "value", role)).lower()
 92: 
 93:     @staticmethod
 94:     def _replace_msg_content(msg: Any, new_content: str) -> Any:
 95:         if isinstance(msg, dict):
 96:             return {**msg, "content": new_content}
 97:         try:
 98:             copy = dict(getattr(msg, "__dict__", {}))
 99:             copy["content"] = new_content
100:             return type(msg)(**copy)
101:         except Exception:
102:             return {"role": LoopGuard._msg_role(msg) or "tool", "content": new_content}
103: 
104:     def compress_context(self, messages: list, max_messages: int = 100) -> list:
105:         """
106:         Apply OpenUltron 4-stage context overflow recovery to message lists:
107:           1. Truncate old tool/tool-result messages in the first half
108:           2. Sliding window keeping system + most recent non-system messages
109:           3. Drop middle tool call/result pairs
110:           4. Emergency fallback keeping system + last 4 messages
111:         """
112:         if not messages or len(messages) <= max_messages:
113:             return list(messages)
114: 
115:         # Stage 1: Truncate old tool messages
116:         half = len(messages) // 2
117:         compressed = []
118:         for idx, msg in enumerate(messages):
119:             role = self._msg_role(msg)
120:             content = msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
121:             is_old_tool = idx < half and (
122:                 role == "tool"
123:                 or (role == "user" and isinstance(content, str) and content.startswith("[Tool Result:"))
124:             )
125:             if is_old_tool:
126:                 compressed.append(self._replace_msg_content(msg, "[Tool result truncated]"))
127:             else:
128:                 compressed.append(msg)
129: 
130:         if len(compressed) <= max_messages:
131:             return compressed
132: 
133:         # Stage 2: Sliding window (system + recent)
134:         system_msgs = [m for m in compressed if self._msg_role(m) == "system"]
135:         non_system = [m for m in compressed if self._msg_role(m) != "system"]
136:         keep = max(4, max_messages - len(system_msgs))
137:         if len(non_system) > keep:
138:             non_system = non_system[-keep:]
139:         compressed = system_msgs + non_system
140:         if len(compressed) <= max_messages:
141:             return compressed
142: 
143:         # Stage 3: Drop middle section
144:         keep_start = max(len(system_msgs), len(compressed) // 10)
145:         keep_end = max(4, len(compressed) // 2)
146:         compressed = compressed[:keep_start] + compressed[-keep_end:]
147:         if len(compressed) <= max_messages:
148:             return compressed
149: 
150:         # Stage 4: System + last 2 exchanges
151:         tail = [m for m in compressed if self._msg_role(m) != "system"]
152:         return system_msgs + tail[-4:]
153: 
154:     def _apply_warn_policy(self, verdict: LoopVerdict) -> LoopVerdict:
155:         if verdict.blocked and self._config.warn_before_block:
156:             key = verdict._warn_key or verdict.reason
157:             if key not in self._warned_keys:
158:                 self._warned_keys.add(key)
159:                 return LoopVerdict(blocked=False, warned=True, reason=verdict.reason)
160:         return verdict
161: 
162:     def _detect_ping_pong(self) -> int:
163:         seq = list(self._tool_seq)
164:         n = len(seq)
165:         for k in (2, 3):
166:             if n >= k * 2:
167:                 tail = seq[-k:]
168:                 prev = seq[-2 * k : -k]
169:                 if tail == prev and len(set(tail)) > 1:
170:                     return k
171:         return 0
````

## File: nexus_brain/conversation_summarizer.py
````python
  1: # ==================================================================
  2: # NEXUS AI v4.0 - Sliding window & tiered context compression
  3: # Module: nexus_brain/conversation_summarizer.py
  4: # ==================================================================
  5: """
  6: Sliding window context management & progressive compression.
  7: Provides:
  8:   - Rule-based pre-compression (truncates oversized tool outputs, preserves JSON)
  9:   - Tiered progressive compression (L0 full -> L1 condensed -> L2 one-line)
 10:   - Structured multi-turn conversation summarization
 11: """
 12: 
 13: from functools import lru_cache
 14: import json
 15: import logging
 16: from typing import List, Dict, Any, Optional
 17: 
 18: logger = logging.getLogger("nexus.summarizer")
 19: 
 20: DEFAULT_TOOL_OUTPUT_MAX = 2000
 21: 
 22: 
 23: class ConversationSummarizer:
 24:     """Manages sliding window context, pre-compression, and summarization."""
 25: 
 26:     def __init__(self, window_size: int = 10, tool_output_max: int = DEFAULT_TOOL_OUTPUT_MAX):
 27:         """Initialize the conversation summarizer."""
 28:         self.window_size = window_size
 29:         self.tool_output_max = tool_output_max
 30:         self.summary_cache: Dict[str, str] = {}
 31:         logger.debug("ConversationSummarizer initialized")
 32: 
 33:     def precompress_tool_outputs(
 34:         self,
 35:         conversation: List[Dict[str, Any]],
 36:         max_chars: Optional[int] = None,
 37:     ) -> List[Dict[str, Any]]:
 38:         """
 39:         Rule-based pre-compression (zero LLM calls):
 40:         Truncates oversized tool outputs while preserving compact JSON when valid.
 41:         """
 42:         limit = max_chars if max_chars is not None else self.tool_output_max
 43:         compressed: List[Dict[str, Any]] = []
 44:         for msg in conversation:
 45:             role = str(msg.get("role", "")).lower()
 46:             content = str(msg.get("content", ""))
 47:             if (role == "tool" or content.startswith("[Tool Result:")) and len(content) > limit:
 48:                 suffix = "\n[...truncated]"
 49:                 try:
 50:                     parsed = json.loads(content)
 51:                     compact = json.dumps(parsed, separators=(",", ":"))
 52:                     truncated = compact[:limit] + suffix if len(compact) > limit else compact
 53:                 except (json.JSONDecodeError, TypeError):
 54:                     truncated = content[:limit] + suffix
 55:                 compressed.append({**msg, "content": truncated})
 56:             else:
 57:                 compressed.append(msg)
 58:         return compressed
 59: 
 60:     def tiered_compress(
 61:         self,
 62:         conversation: List[Dict[str, Any]],
 63:         threshold: float = 0.6,
 64:     ) -> List[Dict[str, Any]]:
 65:         """
 66:         Progressive compression:
 67:           - L2 (oldest): condensed single-line digest
 68:           - L1 (middle): short per-turn bullet summary
 69:           - L0 (newest): full verbatim messages
 70:         """
 71:         if not conversation:
 72:             return []
 73:         pre = self.precompress_tool_outputs(conversation)
 74:         n = len(pre)
 75:         if n <= 4:
 76:             return pre
 77: 
 78:         threshold = max(0.1, min(0.9, threshold))
 79:         l2_end = int(n * threshold * 0.5)
 80:         l1_end = int(n * threshold)
 81: 
 82:         l2_msgs = pre[:l2_end]
 83:         l1_msgs = pre[l2_end:l1_end]
 84:         l0_msgs = pre[l1_end:]
 85: 
 86:         result: List[Dict[str, Any]] = []
 87:         if l2_msgs:
 88:             one_liners = "; ".join(
 89:                 f"{m.get('role', 'msg')}: {' '.join(str(m.get('content', '')).split())[:60]}"
 90:                 for m in l2_msgs
 91:                 if str(m.get("content", "")).strip()
 92:             )
 93:             if one_liners:
 94:                 result.append({"role": "system", "content": f"[Oldest context] {one_liners}"})
 95: 
 96:         if l1_msgs:
 97:             bullets = "\n".join(
 98:                 f"- {m.get('role', 'msg')}: {' '.join(str(m.get('content', '')).split())[:200]}"
 99:                 for m in l1_msgs
100:                 if str(m.get("content", "")).strip()
101:             )
102:             if bullets:
103:                 result.append({"role": "system", "content": f"[Earlier context]\n{bullets}"})
104: 
105:         result.extend(l0_msgs)
106:         return result
107: 
108:     def summarize(self, conversation: List[Dict[str, Any]], max_items: int = 8) -> str:
109:         """
110:         Summarize a conversation into concise bullet points of recent turns.
111:         """
112:         if not conversation:
113:             return "No conversation history."
114: 
115:         lines = []
116:         recent = conversation[-max_items:]
117:         for msg in recent:
118:             role = str(msg.get("role", "user")).upper()
119:             content = " ".join(str(msg.get("content", "")).split())
120:             if not content:
121:                 continue
122:             snippet = content[:140] + ("..." if len(content) > 140 else "")
123:             lines.append(f"- [{role}] {snippet}")
124: 
125:         if not lines:
126:             return f"Summary of {len(conversation)} messages"
127:         return f"Conversation summary ({len(conversation)} turns):\n" + "\n".join(lines)
128: 
129:     def get_window(
130:         self, conversation: List[Dict[str, Any]], size: Optional[int] = None
131:     ) -> List[Dict[str, Any]]:
132:         """Get the sliding window of recent messages (with tool output pre-compression)."""
133:         if size is None:
134:             size = self.window_size
135:         window = conversation[-size:] if len(conversation) > size else list(conversation)
136:         return self.precompress_tool_outputs(window)
137: 
138: 
139: @lru_cache(maxsize=1)
140: def get_conversation_summarizer() -> ConversationSummarizer:
141:     """Return the singleton ConversationSummarizer instance."""
142:     return ConversationSummarizer()
````

## File: nexus_brain/__init__.py
````python
 1: """NEXUS AI v4.0 - Brain package public exports."""
 2: 
 3: from __future__ import annotations
 4: 
 5: from typing import TYPE_CHECKING, Any
 6: 
 7: __all__ = [
 8:     "AgentOrchestrator",
 9:     "EventBus",
10:     "EventType",
11:     "LLMRouter",
12:     "NexusState",
13:     "UIState",
14:     "get_event_bus",
15:     "get_llm_router",
16:     "get_orchestrator",
17:     "create_initial_state",
18: ]
19: 
20: _EXPORT_MAP = {
21:     "AgentOrchestrator": ("nexus_brain.orchestrator", "AgentOrchestrator"),
22:     "get_orchestrator": ("nexus_brain.orchestrator", "get_orchestrator"),
23:     "NexusState": ("nexus_brain.orchestrator", "NexusState"),
24:     "create_initial_state": ("nexus_brain.orchestrator", "create_initial_state"),
25:     "EventBus": ("nexus_brain.events", "EventBus"),
26:     "EventType": ("nexus_brain.events", "EventType"),
27:     "UIState": ("nexus_brain.events", "UIState"),
28:     "get_event_bus": ("nexus_brain.events", "get_event_bus"),
29:     "LLMRouter": ("nexus_brain.llm_router", "LLMRouter"),
30:     "get_llm_router": ("nexus_brain.llm_router", "get_llm_router"),
31: }
32: 
33: if TYPE_CHECKING:
34:     from nexus_brain.events import EventBus, EventType, UIState, get_event_bus
35:     from nexus_brain.llm_router import LLMRouter, get_llm_router
36:     from nexus_brain.orchestrator import AgentOrchestrator, NexusState, create_initial_state, get_orchestrator
37: 
38: 
39: def __getattr__(name: str) -> Any:
40:     target = _EXPORT_MAP.get(name)
41:     if target is None:
42:         raise AttributeError(f"module 'nexus_brain' has no attribute {name!r}")
43:     module_name, attr_name = target
44:     import importlib
45: 
46:     module = importlib.import_module(module_name)
47:     value = getattr(module, attr_name)
48:     globals()[name] = value
49:     return value
````

## File: nexus_brain/reflex_router.py
````python
  1: """
  2: NEXUS AI v4.0 — Zero-LLM Reflex Router, Phonetic Matcher & 'Did You Mean?'
  3: Merged from potlakai/nus-companion (reflex/router.js, reflex/soundslike.js, did-you-mean.js).
  4: 
  5: Handles instant deterministic voice/text commands without waiting for an LLM,
  6: recovers from Whisper STT mishearings ('NordPad' -> Notepad, 'oogle crome' -> Google Chrome),
  7: and splits multi-action utterances safely ('open Notepad and snap left').
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import re
 13: import time
 14: from dataclasses import dataclass
 15: from typing import Any, Dict, List, Optional, Sequence, Tuple
 16: 
 17: _ROUTINE_TRIGGER_CACHE: Optional[List[Dict[str, Any]]] = None
 18: _ROUTINE_TRIGGER_CACHE_AT: float = 0.0
 19: 
 20: _VERB_PREFIX_RE = re.compile(
 21:     r"^\s*(?:(?:hey|ok|okay|so|um+|uh+|please|pls|nexus|nus|can you|could you|would you|can u)[\s,]+)*"
 22:     r"(?:open(?: up)?|launch|start|go to|switch to|bring up|pull up|close|quit)\s+(?:the\s+|my\s+|a\s+|an\s+)?",
 23:     re.I,
 24: )
 25: _TAIL_NOISE_RE = re.compile(
 26:     r"\s+(?:app|application|program|window|for me|please|now|real quick)[\s.,!?]*$",
 27:     re.I,
 28: )
 29: 
 30: _VERBS_CLAUSE = (
 31:     r"(?:can you |could you |please |lets |let's |now )*"
 32:     r"(?:open|launch|start|search|google|look up|type|write|create|make|close|switch|"
 33:     r"snap|move|take|go to|play|pause|mute|turn|add|remember|remind|what|help|show|"
 34:     r"teach|walk me|guide me|explain|maximize|minimize|keep me off|block|let me back|"
 35:     r"lower|raise|dim|brighten|lock|set|unmute|check|skip)"
 36: )
 37: _CLAUSE_SPLIT_RE = re.compile(
 38:     rf"\s*(?:[,.;!?]+\s+(?={_VERBS_CLAUSE}\b)|(?:,?\s*\band then\b|,?\s*\bthen\b|,?\s*\band\b)\s+(?={_VERBS_CLAUSE}\b))",
 39:     re.I,
 40: )
 41: 
 42: _COURTESY_PREFIX_RE = re.compile(
 43:     r"^(?:(?:hey|hi|ok|okay|yo|please|pls|nexus|jarvis|can you|could you|would you|tell me|check)\s+)+",
 44:     re.I,
 45: )
 46: _COURTESY_SUFFIX_RE = re.compile(r"[\s,!?.]+(?:please|now|right now|for me)[\s,!?.]*$", re.I)
 47: 
 48: QUICK_COMMANDS: Tuple[str, ...] = (
 49:     "pause",
 50:     "play",
 51:     "next song",
 52:     "previous track",
 53:     "turn the volume up",
 54:     "turn the volume down",
 55:     "mute",
 56:     "unmute",
 57:     "dim screen",
 58:     "lock my pc",
 59:     "what time is it",
 60:     "what's today's date",
 61:     "battery level",
 62:     "cpu usage",
 63:     "take a screenshot",
 64:     "new tab",
 65:     "close tab",
 66:     "minimize this window",
 67:     "maximize this window",
 68:     "snap left",
 69:     "snap right",
 70:     "morning brief",
 71:     "what's due today",
 72:     "where did i leave off",
 73: )
 74: 
 75: COMMON_SITES: Dict[str, str] = {
 76:     "youtube": "https://www.youtube.com",
 77:     "gmail": "https://mail.google.com",
 78:     "github": "https://github.com",
 79:     "reddit": "https://www.reddit.com",
 80:     "instagram": "https://www.instagram.com",
 81:     "claude": "https://claude.ai",
 82:     "chatgpt": "https://chatgpt.com",
 83:     "calendar": "https://calendar.google.com",
 84:     "drive": "https://drive.google.com",
 85:     "docs": "https://docs.google.com",
 86:     "linkedin": "https://www.linkedin.com",
 87:     "amazon": "https://www.amazon.com",
 88:     "netflix": "https://www.netflix.com",
 89:     "spotify": "https://open.spotify.com",
 90:     "x": "https://x.com",
 91:     "twitter": "https://x.com",
 92: }
 93: 
 94: DEFAULT_APPS: List[Dict[str, str]] = [
 95:     {"name": "Notepad", "aliases": "notepad, note pad, notes, nordpad"},
 96:     {"name": "Google Chrome", "aliases": "chrome, google chrome, browser"},
 97:     {"name": "Microsoft Edge", "aliases": "edge, microsoft edge"},
 98:     {"name": "Visual Studio Code", "aliases": "vscode, vs code, code, visual studio code"},
 99:     {"name": "Calculator", "aliases": "calculator, calc"},
100:     {"name": "File Explorer", "aliases": "explorer, files, file explorer"},
101:     {"name": "Terminal", "aliases": "terminal, powershell, cmd, command prompt"},
102:     {"name": "Spotify", "aliases": "spotify, music"},
103:     {"name": "Microsoft Word", "aliases": "word, winword, microsoft word"},
104:     {"name": "Microsoft Excel", "aliases": "excel, spreadsheet, microsoft excel"},
105: ]
106: 
107: 
108: def _squash(s: str) -> str:
109:     return re.sub(r"[^a-z0-9]", "", (s or "").lower())
110: 
111: 
112: def levenshtein(a: str, b: str) -> int:
113:     m, n = len(a), len(b)
114:     if not m:
115:         return n
116:     if not n:
117:         return m
118:     prev = list(range(n + 1))
119:     for i in range(1, m + 1):
120:         cur = [i]
121:         for j in range(1, n + 1):
122:             cost = 0 if a[i - 1] == b[j - 1] else 1
123:             cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
124:         prev = cur
125:     return prev[n]
126: 
127: 
128: def similarity(a: str, b: str) -> float:
129:     x, y = _squash(a), _squash(b)
130:     if not x or not y:
131:         return 0.0
132:     return 1.0 - levenshtein(x, y) / max(len(x), len(y))
133: 
134: 
135: def _app_spoken_names(app: Dict[str, str]) -> List[str]:
136:     names = [app.get("name", "")]
137:     aliases = app.get("aliases", "")
138:     if aliases:
139:         names.extend(p.strip() for p in aliases.split(","))
140:     return [n for n in names if len(_squash(n)) >= 4]
141: 
142: 
143: def sounds_like_app(
144:     clause: str,
145:     apps: Optional[Sequence[Dict[str, str]]] = None,
146:     min_score: float = 0.6,
147:     margin: float = 0.1,
148: ) -> Optional[Dict[str, Any]]:
149:     """
150:     Match a spoken 'open <garbled>' clause against known apps using edit distance.
151:     Returns {'app': app_dict, 'score': float, 'heard': str} or None.
152:     """
153:     text = (clause or "").strip()
154:     m = _VERB_PREFIX_RE.match(text)
155:     if not m:
156:         return None
157:     heard = _TAIL_NOISE_RE.sub("", text[m.end():]).strip(".,!? ")
158:     if len(_squash(heard)) < 4 or len(heard.split()) > 3:
159:         return None
160: 
161:     catalog = list(apps) if apps is not None else DEFAULT_APPS
162:     heard_sq = _squash(heard)
163:     scored: List[Dict[str, Any]] = []
164:     for app in catalog:
165:         top = 0.0
166:         for name in _app_spoken_names(app):
167:             top = max(top, similarity(heard, name))
168:             first = _squash(name.split()[0])
169:             if first == heard_sq and _squash(name) != heard_sq:
170:                 top = max(top, 0.92)
171:         scored.append({"app": app, "score": top, "heard": heard})
172: 
173:     scored.sort(key=lambda r: (-r["score"], len(r["app"].get("name", ""))))
174:     if not scored or scored[0]["score"] < min_score:
175:         return None
176: 
177:     best = scored[0]
178:     best_sq = _squash(best["app"].get("name", ""))
179:     for rival in scored[1:]:
180:         rival_sq = _squash(rival["app"].get("name", ""))
181:         if not (best_sq.startswith(rival_sq) or rival_sq.startswith(best_sq)):
182:             if best["score"] - rival["score"] < margin:
183:                 return None
184:             break
185:     return best
186: 
187: 
188: def suggest_did_you_mean(
189:     heard: str,
190:     apps: Optional[Sequence[Dict[str, str]]] = None,
191:     recent: Optional[Sequence[str]] = None,
192:     limit: int = 3,
193: ) -> List[Dict[str, str]]:
194:     """Offer up to 3 'Did you mean ...?' recovery choices on noisy STT input."""
195:     cleaned = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s'.]", " ", (heard or "").lower())).strip()
196:     if not cleaned:
197:         return []
198:     m = _VERB_PREFIX_RE.match(cleaned)
199:     target = _TAIL_NOISE_RE.sub("", cleaned[m.end():] if m else cleaned).strip()
200: 
201:     candidates: List[Tuple[float, str, str]] = []
202:     seen = set()
203: 
204:     def _add(score: float, label: str, command: str) -> None:
205:         key = command.lower()
206:         if key not in seen:
207:             seen.add(key)
208:             candidates.append((score, label, command))
209: 
210:     for app in (apps if apps is not None else DEFAULT_APPS):
211:         best = max((similarity(target, n) for n in _app_spoken_names(app)), default=0.0)
212:         if best >= 0.5:
213:             _add(best, f"Open {app['name']}", f"open {app['name']}")
214: 
215:     for site_key, _url in COMMON_SITES.items():
216:         score = similarity(target, site_key)
217:         if score >= 0.55:
218:             _add(score, f"Open {site_key.title()}", f"open {site_key}")
219: 
220:     for qc in QUICK_COMMANDS:
221:         score = similarity(cleaned, qc)
222:         if score >= 0.55:
223:             _add(score, qc.capitalize(), qc)
224: 
225:     for prev in (recent or []):
226:         score = similarity(cleaned, prev)
227:         if score >= 0.5:
228:             _add(score, prev, prev)
229: 
230:     candidates.sort(key=lambda x: -x[0])
231:     return [{"label": lbl, "command": cmd} for _, lbl, cmd in candidates[:limit]]
232: 
233: 
234: def split_clauses(text: str) -> List[str]:
235:     """Split compound utterances ('open Chrome and snap left') without breaking phrases."""
236:     raw = (text or "").strip()
237:     if not raw:
238:         return []
239:     return [c.strip() for c in _CLAUSE_SPLIT_RE.split(raw) if c and c.strip()]
240: 
241: 
242: @dataclass
243: class ReflexDecision:
244:     intent: str
245:     tool_name: str
246:     tool_args: Dict[str, Any]
247:     confidence: float
248:     clause: str
249: 
250: 
251: class ReflexRouter:
252:     """Zero-LLM instant router for local reversible desktop actions."""
253: 
254:     def match_clause(
255:         self,
256:         clause: str,
257:         apps: Optional[Sequence[Dict[str, str]]] = None,
258:     ) -> Optional[ReflexDecision]:
259:         c = (clause or "").strip()
260:         low = c.lower()
261:         if not c or len(c.split()) > 20:
262:             return None
263: 
264:         # Normalize polite filler for clean single-intent commands (without stripping meaningful nouns)
265:         stripped = _COURTESY_SUFFIX_RE.sub("", _COURTESY_PREFIX_RE.sub("", low)).strip(" ?!.,")
266: 
267:         # 0. Deterministic undo reflex (0.1s instant)
268:         if re.fullmatch(r"(?:please\s+)?(?:undo\s+(?:that|last\s+(?:action|change)?|it)|revert\s+(?:last\s+(?:action|change)?|it)|ctrl\s*z|control\s*z)", stripped):
269:             return ReflexDecision("undo", "personal_ops", {"action": "undo"}, 0.99, c)
270: 
271:         # 0. Local time / date (0.1ms instant desktop clock; avoid timezones/scheduled events)
272:         if not re.search(r"\b(?:in|at|for|for the|meeting|event|due|timezone|alarm|timer|flight)\b", stripped):
273:             if re.fullmatch(r"(?:what(?:'s| is)?\s+(?:the\s+|current\s+)?)?(?:time\s+and\s+date|date\s+and\s+time)(?:\s+(?:is\s+it|now|today))?", stripped):
274:                 return ReflexDecision("datetime", "__local_clock__", {"mode": "datetime"}, 0.96, c)
275:             if re.fullmatch(r"(?:what\s+time\s+is\s+it|what(?:'s| is)\s+(?:the\s+)?(?:current\s+)?time(?:\s+right\s+now)?|(?:current\s+)?time(?:\s+now)?)", stripped):
276:                 return ReflexDecision("time_now", "__local_clock__", {"mode": "time"}, 0.96, c)
277:             if re.fullmatch(r"(?:what(?:'s| is)\s+(?:today'?s\s+)?(?:date|day(?:\s+of\s+the\s+week)?)|today'?s\s+date|what\s+day\s+is\s+(?:it|today)|what\s+date\s+is\s+(?:it|today)|current\s+date)", stripped):
278:                 return ReflexDecision("date_today", "__local_clock__", {"mode": "date"}, 0.96, c)
279: 
280:         # 1. Media & Volume (single-intent only; never hijack "play <specific song>" or "mute after ...")
281:         m_vol = re.fullmatch(
282:             r"(?:(?:set|turn|put|change|adjust)\s+(?:the\s+)?)?volume\s*(?:to|at|=)?\s*(\d{1,3})\s*%?",
283:             stripped,
284:         )
285:         if m_vol:
286:             lvl = max(0, min(int(m_vol.group(1)), 100))
287:             return ReflexDecision("set_volume", "device_control", {"action": "media", "media_action": "set_volume", "level": lvl}, 0.96, c)
288:         if re.fullmatch(r"(?:(?:turn\s+(?:the\s+)?|raise\s+|increase\s+|pump\s+)?volume\s+up|turn\s+up\s+(?:the\s+)?volume|increase\s+(?:the\s+)?volume|raise\s+(?:the\s+)?volume|louder)", stripped):
289:             return ReflexDecision("volume_up", "device_control", {"action": "media", "media_action": "volume_up"}, 0.96, c)
290:         if re.fullmatch(r"(?:(?:turn\s+(?:the\s+)?|lower\s+|decrease\s+)?volume\s+down|turn\s+down\s+(?:the\s+)?volume|decrease\s+(?:the\s+)?volume|lower\s+(?:the\s+)?volume|quieter|softer)", stripped):
291:             return ReflexDecision("volume_down", "device_control", {"action": "media", "media_action": "volume_down"}, 0.96, c)
292:         if re.fullmatch(r"unmute(?:\s+(?:the\s+)?(?:audio|sound|volume|mic))?", stripped):
293:             return ReflexDecision("unmute", "device_control", {"action": "media", "media_action": "unmute"}, 0.96, c)
294:         if re.fullmatch(r"mute(?:\s+(?:the\s+)?(?:audio|sound|volume|pc|computer|it))?", stripped):
295:             return ReflexDecision("mute", "device_control", {"action": "media", "media_action": "mute"}, 0.96, c)
296:         if re.fullmatch(r"(?:pause|play|resume)(?:\s+(?:the\s+)?(?:music|audio|song|track|video|media|playback))?", stripped):
297:             return ReflexDecision("play_pause", "device_control", {"action": "media", "media_action": "play_pause"}, 0.95, c)
298:         if re.fullmatch(r"(?:next\s+(?:song|track)|skip(?:\s+(?:this\s+)?(?:song|track))?)", stripped):
299:             return ReflexDecision("next_track", "device_control", {"action": "media", "media_action": "next"}, 0.95, c)
300:         if re.fullmatch(r"(?:previous|prev|last)\s+(?:song|track)", stripped):
301:             return ReflexDecision("prev_track", "device_control", {"action": "media", "media_action": "previous"}, 0.95, c)
302: 
303:         # 2. Screen Brightness
304:         m_bright = re.fullmatch(
305:             r"(?:(?:set|turn|adjust|change)\s+(?:the\s+)?(?:screen\s+)?)?brightness\s*(?:to|at|=)?\s*(\d{1,3})\s*%?",
306:             stripped,
307:         )
308:         if m_bright:
309:             lvl = max(0, min(int(m_bright.group(1)), 100))
310:             return ReflexDecision("brightness_set", "device_control", {"action": "brightness", "level": lvl}, 0.95, c)
311:         if re.fullmatch(r"(?:dim\s+(?:the\s+)?(?:screen|display)|(?:lower|decrease)\s+(?:the\s+)?(?:screen\s+)?brightness|brightness\s+down)", stripped):
312:             return ReflexDecision("brightness_dim", "device_control", {"action": "brightness", "level": 30}, 0.94, c)
313:         if re.fullmatch(r"(?:brighten\s+(?:the\s+)?(?:screen|display)|(?:increase|raise)\s+(?:the\s+)?(?:screen\s+)?brightness|brightness\s+up)", stripped):
314:             return ReflexDecision("brightness_up", "device_control", {"action": "brightness", "level": 85}, 0.94, c)
315: 
316:         # 3. Lock PC
317:         if re.fullmatch(r"lock\s+(?:my\s+|the\s+)?(?:pc|computer|screen|workstation|laptop|windows)", stripped):
318:             return ReflexDecision("lock_pc", "device_control", {"action": "lock_pc"}, 0.96, c)
319: 
320:         # 4. Quick system check (battery, CPU)
321:         if re.fullmatch(r"(?:(?:what(?:'s| is)\s+(?:my\s+|the\s+)?|check\s+(?:my\s+|the\s+)?)?battery(?:\s+level|\s+percentage|\s+status)?|how\s+much\s+battery(?:\s+(?:do\s+i\s+have|is\s+left))?)", stripped):
322:             return ReflexDecision("battery_level", "system_monitor", {"metric": "battery"}, 0.95, c)
323:         if re.fullmatch(r"(?:(?:what(?:'s| is)\s+(?:my\s+|the\s+)?|check\s+(?:my\s+|the\s+)?)?cpu(?:\s+usage|\s+load)?)", stripped):
324:             return ReflexDecision("cpu_usage", "system_monitor", {"metric": "cpu"}, 0.95, c)
325: 
326:         # Focus guard shortcuts
327:         if re.search(r"\b(?:keep me off|block|no more)\b.*\b(?:reels|instagram|tiktok|shorts|twitter|x|socials?)\b", low) or re.search(r"\b(?:ok\s+)?let me back\b", low):
328:             return ReflexDecision("focus_guard", "focus_guard", {"command": c}, 0.95, c)
329: 
330:         # Window management / quick desktop hotkeys
331:         if re.search(r"\b(?:snap|slide|move)\b.*\bleft\b", low):
332:             return ReflexDecision("snap_left", "window_manager", {"action": "snap_left"}, 0.94, c)
333:         if re.search(r"\b(?:snap|slide|move)\b.*\bright\b", low):
334:             return ReflexDecision("snap_right", "window_manager", {"action": "snap_right"}, 0.94, c)
335:         if re.search(r"^(?:please\s+)?maximi[sz]e\b", low):
336:             return ReflexDecision("maximize", "window_manager", {"action": "maximize"}, 0.9, c)
337:         if re.search(r"^(?:please\s+)?minimi[sz]e\b", low):
338:             return ReflexDecision("minimize", "window_manager", {"action": "minimize"}, 0.9, c)
339:         if re.fullmatch(r"(?:please\s+)?(?:close|exit)\s+(?:this|the|current|active)?\s*(?:window|app|application)", stripped):
340:             return ReflexDecision("close_window", "desktop_automation", {"action": "hotkey", "text": "alt+f4"}, 0.95, c)
341:         if re.fullmatch(r"(?:please\s+)?(?:open\s+)?(?:a\s+)?new\s+tab(?:\s+please)?", stripped):
342:             return ReflexDecision("new_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+t"}, 0.95, c)
343:         if re.fullmatch(r"(?:please\s+)?close\s+(?:this\s+|the\s+|current\s+)?tab(?:\s+please)?", stripped):
344:             return ReflexDecision("close_tab", "desktop_automation", {"action": "hotkey", "text": "ctrl+w"}, 0.95, c)
345:         if re.fullmatch(r"(?:please\s+)?(?:switch|next|change)\s+(?:window|app|application)", stripped):
346:             return ReflexDecision("switch_window", "desktop_automation", {"action": "hotkey", "text": "alt+tab"}, 0.94, c)
347: 
348:         # Chief of staff shortcuts
349:         if re.search(r"\b(?:morning brief|daily brief|my brief|what'?s on my plate|my agenda)\b", low):
350:             return ReflexDecision("brief", "chief_of_staff", {"action": "brief"}, 0.9, c)
351:         if re.search(r"\b(?:my quests?|daily quests?|today'?s quests?)\b", low):
352:             return ReflexDecision("quests", "chief_of_staff", {"action": "quest"}, 0.9, c)
353:         if re.search(r"\bwhere (?:did i|was i) leave off\b", low):
354:             return ReflexDecision("leftoff", "chief_of_staff", {"action": "leftoff"}, 0.9, c)
355: 
356:         # Quick note/document creation (single-intent)
357:         if re.fullmatch(r"(?:please\s+)?(?:create|make|open|start)\s+(?:a\s+)?(?:new\s+)?(?:note|file|document|doc)(?:\s+please)?", stripped):
358:             return ReflexDecision("new_note", "desktop_automation", {"action": "hotkey", "text": "ctrl+n"}, 0.95, c)
359: 
360:         # Quick typing clause (single-intent) - preserves casing/punctuation from original clause
361:         m_type = re.match(r"^(?:please\s+)?(?:type|write)\s+(?:this\s+|the\s+following\s+)?(?P<txt>.+)$", c.strip(), re.I)
362:         if m_type:
363:             txt = m_type.group("txt").strip()
364:             # avoid hijacking complex instructions like "write a python script ..." (heuristic: long or has 'that/which/about')
365:             if txt and len(txt) <= 220 and not re.search(r"\b(?:script|program|code|function|essay|email\s+to|about|that|which|explain|summarize)\b", txt.lower()):
366:                 return ReflexDecision("quick_type", "desktop_automation", {"action": "paste", "text": txt}, 0.94, c)
367: 
368:         # Direct real-browser search reflexes (zero-LLM, opens in user's default browser)
369:         m_yt = re.search(r"\b(?:search\s+(?:in|on)\s+youtube(?:\s+for)?|youtube\s+search(?:\s+for)?|search\s+youtube(?:\s+for)?)\s+(?P<q>.+)$", c, re.I)
370:         if m_yt:
371:             q = m_yt.group("q").strip().strip('"\'')
372:             if q:
373:                 return ReflexDecision("youtube_search", "open_application", {"name": f"__url__https://www.youtube.com/results?search_query={__import__('urllib.parse').parse.quote_plus(q)}"}, 0.96, c)
374:         m_github = re.search(r"\bsearch\s+(?:in|on)\s+github(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
375:         if m_github:
376:             q = m_github.group("q").strip().strip('"\'')
377:             if q:
378:                 return ReflexDecision("github_search", "open_application", {"name": f"__url__https://github.com/search?q={__import__('urllib.parse').parse.quote_plus(q)}&type=repositories"}, 0.96, c)
379:         m_spotify = re.search(r"\bsearch\s+(?:in|on)\s+spotify(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
380:         if m_spotify:
381:             q = m_spotify.group("q").strip().strip('"\'')
382:             if q:
383:                 return ReflexDecision("spotify_search", "open_application", {"name": f"__url__https://open.spotify.com/search/{__import__('urllib.parse').parse.quote(q)}"}, 0.96, c)
384:         m_amazon = re.search(r"\bsearch\s+(?:in|on)\s+amazon(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
385:         if m_amazon:
386:             q = m_amazon.group("q").strip().strip('"\'')
387:             if q:
388:                 return ReflexDecision("amazon_search", "open_application", {"name": f"__url__https://www.amazon.com/s?k={__import__('urllib.parse').parse.quote_plus(q)}"}, 0.96, c)
389:         m_google = re.search(r"\b(?:google|search\s+(?:for|on\s+google|google\s+for)?|look\s+up)\s+(?P<q>.+)$", c, re.I)
390:         if m_google:
391:             if re.search(
392:                 r"\b(?:my\s+(?:files?|emails?|inbox|drive|folder|folders|computer|pc|laptop|disk|memory|notes?|vault)|"
393:                 r"in\s+(?:my\s+)?(?:files?|emails?|inbox|drive|folder|folders|memory|vault)|"
394:                 r"(?:local|files?|folders?|emails?|memory|config\.json|\.py|\.txt|\.md|\.json|\.toml)\b)",
395:                 c,
396:                 re.I,
397:             ):
398:                 return None
399:             q = m_google.group("q").strip().strip('"\'')
400:             # don't hijack "search in youtube/github/spotify/amazon ..." (already handled) or very generic desktop commands
401:             if q and not re.match(r"^(?:in|on)\s+(?:youtube|github|spotify|amazon)\b", q, re.I) and not re.search(r"\b(file|folder|window|app|computer|pc)\b", q, re.I):
402:                 return ReflexDecision("google_search", "open_application", {"name": f"__url__https://www.google.com/search?q={__import__('urllib.parse').parse.quote_plus(q)}"}, 0.95, c)
403: 
404:         # Sites (open directly in user's real default browser)
405:         m_site = _VERB_PREFIX_RE.match(low)
406:         if m_site:
407:             target = _TAIL_NOISE_RE.sub("", low[m_site.end():]).strip(".,!? ")
408:             if target in COMMON_SITES:
409:                 return ReflexDecision("open_site", "open_application", {"name": f"__url__{COMMON_SITES[target]}"}, 0.94, c)
410: 
411:         # Compiled 0-LLM routines with trigger phrases
412:         try:
413:             from nexus_memory.memory_store import get_memory_store
414:             global _ROUTINE_TRIGGER_CACHE, _ROUTINE_TRIGGER_CACHE_AT
415:             now = time.monotonic()
416:             if _ROUTINE_TRIGGER_CACHE is None or now - _ROUTINE_TRIGGER_CACHE_AT > 5.0:
417:                 _ROUTINE_TRIGGER_CACHE = get_memory_store().list_routines()
418:                 _ROUTINE_TRIGGER_CACHE_AT = now
419:             for row in _ROUTINE_TRIGGER_CACHE:
420:                 phrases = __import__("json").loads(row.get("trigger_phrases_json") or "[]")
421:                 for phrase in phrases:
422:                     p_low = str(phrase or "").strip().lower()
423:                     if p_low and (low == p_low or p_low in low):
424:                         return ReflexDecision(
425:                             "run_routine",
426:                             "task_runner",
427:                             {"action": "run_routine", "name": row["name"]},
428:                             0.97,
429:                             c,
430:                         )
431:         except Exception:
432:             pass
433: 
434:         # Phonetic app recovery ('NordPad' -> Notepad)
435:         hit = sounds_like_app(c, apps=apps)
436:         if hit and hit["score"] >= 0.72:
437:             return ReflexDecision("open_app", "open_application", {"app_name": hit["app"]["name"]}, hit["score"], c)
438: 
439:         return None
440: 
441:     def route(self, utterance: str, apps: Optional[Sequence[Dict[str, str]]] = None) -> List[ReflexDecision]:
442:         clauses = split_clauses(utterance)
443:         if not clauses:
444:             return []
445:         decisions: List[ReflexDecision] = []
446:         for clause in clauses:
447:             dec = self.match_clause(clause, apps=apps)
448:             if dec is None:
449:                 # Partial match in a multi-clause command is unsafe to execute as a chain.
450:                 # Return empty so the orchestrator falls back to the planner.
451:                 return [] if len(clauses) > 1 else []
452:             decisions.append(dec)
453:         return decisions
````

## File: nexus_brain/live_session.py
````python
   1: """
   2: NEXUS AI v4.0 — Native full-duplex Gemini Live audio/vision spine.
   3: 
   4: This module owns:
   5:   * a schema-clean `LiveConnectConfig` setup frame for gemini-4-live
   6:   * raw 16 kHz microphone streaming and persistent 24 kHz PCM playback
   7:   * sub-50ms barge-in by clearing a callback-driven PCM ring buffer
   8:   * non-blocking local tool dispatch (asyncio tasks) and cancellation
   9:   * LOCAL/private mode (immediate disconnect + no screen egress)
  10:   * EYE screen vision (single fresh JPEG or 1 FPS watched JPEGs)
  11: 
  12: The local orchestrator/reflex path remains available as the offline fallback;
  13: this class is only instantiated when `[live].enabled = true`.
  14: """
  15: 
  16: from __future__ import annotations
  17: 
  18: import asyncio
  19: import io
  20: import json
  21: import logging
  22: import os
  23: import queue
  24: import re
  25: import threading
  26: import time
  27: import uuid
  28: from dataclasses import dataclass
  29: from datetime import datetime
  30: from typing import Any, Callable, Dict, List, Optional, Tuple
  31: 
  32: from websockets.exceptions import ConnectionClosed
  33: 
  34: logger = logging.getLogger("nexus.live")
  35: 
  36: try:
  37:     from google import genai
  38:     from google.genai import types
  39: except ImportError:  # pragma: no cover - SDK is bundled, but keep imports soft
  40:     genai = None  # type: ignore[assignment]
  41:     types = None  # type: ignore[assignment]
  42: 
  43: 
  44: # Tools that must never stall the spoken turn.
  45: NON_BLOCKING_TOOLS = frozenset(
  46:     {
  47:         "open_application",
  48:         "screen_probe",
  49:         "file_manager",
  50:         "web_tools",
  51:         "device_control",
  52:         "knowledge_memory",
  53:         "personal_ops",
  54:         "mcp_bridge",
  55:         "task_runner",
  56:     }
  57: )
  58: 
  59: BLOCKING_TOOLS = frozenset(
  60:     {
  61:         "desktop_automation",
  62:         "run_system_command",
  63:         "python_interpreter",
  64:     }
  65: )
  66: 
  67: LOCAL_FUNCTION_TOOLS = (
  68:     "open_application",
  69:     "desktop_automation",
  70:     "screen_probe",
  71:     "file_manager",
  72:     "run_system_command",
  73:     "python_interpreter",
  74:     "web_tools",
  75:     "device_control",
  76:     "knowledge_memory",
  77:     "personal_ops",
  78:     "mcp_bridge",
  79:     "task_runner",
  80: )
  81: 
  82: TOOL_DESCRIPTIONS = {
  83:     "open_application": "Open an installed application or URL in the default browser.",
  84:     "window_manager": "List, focus, minimize, maximize, move, or close desktop windows.",
  85:     "desktop_automation": "Control the desktop with safe keyboard, mouse, and hotkey actions.",
  86:     "screen_probe": "Inspect UIA/OCR screen state, or send an explicit Live vision frame.",
  87:     "file_manager": "Read, write, search, list, patch, and manage local files.",
  88:     "run_system_command": "Run a whitelisted system command with strict validation.",
  89:     "python_interpreter": "Execute a short sandboxed Python snippet.",
  90:     "web_tools": "Search, fetch, request, check weather, or use the browser.",
  91:     "device_control": "Control local device settings such as volume, brightness, or power state.",
  92:     "knowledge_memory": "Manage facts, USER.md, Knowledge Graph, vector recall, and clipboard.",
  93:     "personal_ops": "Manage reminders, briefs, focus guard, email/calendar, and approvals.",
  94:     "mcp_bridge": "Connect to MCP servers and call registered remote tools.",
  95: }
  96: 
  97: VALID_STATES = frozenset({"idle", "listening", "thinking", "speaking", "error"})
  98: 
  99: 
 100: @dataclass
 101: class LiveSessionCallbacks:
 102:     """Optional hooks used by the overlay bridge. All are best-effort."""
 103: 
 104:     on_state: Optional[Callable[[str], None]] = None
 105:     on_user_transcript: Optional[Callable[[str], None]] = None
 106:     on_subtitle_delta: Optional[Callable[[str, bool], None]] = None
 107:     on_tool_event: Optional[Callable[[str, str, Optional[float]], None]] = None
 108:     on_status: Optional[Callable[[Dict[str, Any]], None]] = None
 109:     on_vision_status: Optional[Callable[[bool], None]] = None
 110:     on_audio_output: Optional[Callable[[bytes], None]] = None
 111:     on_mic_frame: Optional[Callable[[bytes], None]] = None
 112:     on_error: Optional[Callable[[str], None]] = None
 113: 
 114: 
 115: @dataclass
 116: class LiveRuntimeConfig:
 117:     """Resolved runtime values for one Live session."""
 118: 
 119:     enabled: bool = True
 120:     model: str = "gemini-4-live"
 121:     fallback_model: str = "gemini-3.8-live"
 122:     voice: str = "Puck"
 123:     thinking_level: str = "MINIMAL"
 124:     affective_dialog: bool = False
 125:     vision_enabled: bool = False
 126:     proactive_video_enabled: bool = True
 127:     google_search_grounding: bool = False
 128:     silence_stop_s: float = 0.8
 129:     no_speech_timeout_s: float = 6.0
 130:     api_key: Optional[str] = None
 131: 
 132:     @classmethod
 133:     def from_spec(
 134:         cls,
 135:         spec: Any = None,
 136:         *,
 137:         api_key: Optional[str] = None,
 138:     ) -> "LiveRuntimeConfig":
 139:         if spec is None:
 140:             from nexus_config.runtime_spec import load_runtime_spec
 141: 
 142:             spec = load_runtime_spec().live
 143:         live = getattr(spec, "live", spec)
 144:         key = api_key
 145:         if not key:
 146:             try:
 147:                 from nexus_config.settings import get_settings
 148: 
 149:                 settings = get_settings()
 150:                 key = getattr(settings, "GEMINI_API_KEY", None) or getattr(
 151:                     settings, "GOOGLE_API_KEY", None
 152:                 )
 153:             except Exception:
 154:                 key = None
 155:         key = key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
 156:         return cls(
 157:             enabled=bool(getattr(live, "enabled", True)),
 158:             model=str(getattr(live, "model", "gemini-4-live") or "gemini-4-live"),
 159:             fallback_model=str(
 160:                 getattr(live, "fallback_model", "gemini-3.8-live") or "gemini-3.8-live"
 161:             ),
 162:             voice=str(getattr(live, "voice", "Puck") or "Puck"),
 163:             thinking_level=str(getattr(live, "thinking_level", "MINIMAL") or "MINIMAL").upper(),
 164:             affective_dialog=bool(getattr(live, "affective_dialog", False)),
 165:             vision_enabled=bool(getattr(live, "vision_enabled", False)),
 166:             proactive_video_enabled=bool(getattr(live, "proactive_video_enabled", True)),
 167:             google_search_grounding=bool(
 168:                 getattr(live, "google_search_grounding", False)
 169:             ),
 170:             silence_stop_s=float(getattr(live, "silence_stop_s", 0.8)),
 171:             no_speech_timeout_s=float(getattr(live, "no_speech_timeout_s", 6.0)),
 172:             api_key=key,
 173:         )
 174: 
 175: 
 176: _TOOL_SCHEMAS_LOADED = False
 177: 
 178: 
 179: def _ensure_tool_schemas_loaded() -> None:
 180:     """Load built-in tool schemas once (lazy; never blocks the Live loop)."""
 181:     global _TOOL_SCHEMAS_LOADED
 182:     if _TOOL_SCHEMAS_LOADED:
 183:         return
 184:     _TOOL_SCHEMAS_LOADED = True
 185:     try:
 186:         from nexus_tools.registry import get_tool_registry
 187: 
 188:         registry = get_tool_registry()
 189:         if not registry.list_tools("builtin"):
 190:             registry.load_builtin_tools()
 191:     except Exception as exc:  # pragma: no cover - defensive
 192:         logger.debug("Live tool schema preload skipped: %s", exc)
 193: 
 194: 
 195: def _tool_properties(name: str) -> Dict[str, Any]:
 196:     """
 197:     Extract a clean typed `properties` map for one local tool from ToolRegistry.
 198: 
 199:     LangChain `@tool` functions expose `.args` (pydantic-v1 style) or
 200:     `.args_schema`; plain functions are described from their signature. The
 201:     returned schema intentionally omits `additionalProperties` so Gemini Live
 202:     accepts the setup frame without schema warnings.
 203:     """
 204:     schema = _tool_json_schema(name)
 205:     properties = schema.get("properties")
 206:     return dict(properties) if isinstance(properties, dict) else {}
 207: 
 208: 
 209: def _tool_json_schema(name: str) -> Dict[str, Any]:
 210:     """Return a complete, typed object schema for a canonical or MCP tool."""
 211:     _ensure_tool_schemas_loaded()
 212:     try:
 213:         from nexus_tools.registry import get_tool_registry
 214: 
 215:         registry = get_tool_registry()
 216:         schema = registry.get_tool_schema(name)
 217:     except Exception as exc:  # pragma: no cover - defensive
 218:         logger.debug("Live tool schema lookup failed for %s: %s", name, exc)
 219:         schema = {}
 220: 
 221:     if not isinstance(schema, dict) or not schema:
 222:         schema = {"type": "object", "properties": {}}
 223:     schema = dict(schema)
 224:     schema.setdefault("type", "object")
 225:     properties = dict(schema.get("properties") or {})
 226:     if name == "device_control":
 227:         properties["level"] = {"type": "integer", "default": 50}
 228:         properties["confirm"] = {"type": "boolean", "default": False}
 229:     schema["properties"] = properties
 230:     # Gemini Live rejects a root additionalProperties field; retain all other
 231:     # typed MCP schema details for remote tools.
 232:     schema.pop("additionalProperties", None)
 233:     if not schema["properties"] and name in LOCAL_FUNCTION_TOOLS:
 234:         logger.warning("Live tool '%s' has no typed properties in ToolRegistry", name)
 235:     return schema
 236: 
 237: 
 238: def build_system_instruction() -> str:
 239:     """Build the Live persona block with local time and compact persistent memory."""
 240:     try:
 241:         from nexus_brain.persona import build_voice_persona_prompt
 242: 
 243:         persona = build_voice_persona_prompt("chat")
 244:     except Exception:  # pragma: no cover - defensive
 245:         persona = (
 246:             "You are NEXUS, a warm, witty Windows desktop companion. "
 247:             "Speak naturally and keep replies concise."
 248:         )
 249: 
 250:     try:
 251:         now = datetime.now().astimezone()
 252:         when = now.strftime("%A, %B %d, %Y %I:%M %p %Z").strip()
 253:     except Exception:  # pragma: no cover - defensive
 254:         when = time.strftime("%A, %B %d, %Y %I:%M %p")
 255: 
 256:     memory_lines: List[str] = []
 257:     try:
 258:         from nexus_memory.user_profile import get_user_profile
 259: 
 260:         facts = get_user_profile().recall(limit=8)
 261:         if facts:
 262:             memory_lines.append("Persistent user facts: " + "; ".join(facts[:8]))
 263:     except Exception:
 264:         pass
 265:     try:
 266:         from nexus_memory.knowledge_graph import get_knowledge_graph
 267: 
 268:         snap = get_knowledge_graph().snapshot(limit=8)
 269:         names = [str(e.get("name") or "").strip() for e in snap.get("entities", [])]
 270:         names = [n for n in names if n][:8]
 271:         if names:
 272:             memory_lines.append("Known people/topics: " + ", ".join(names))
 273:     except Exception:
 274:         pass
 275: 
 276:     parts = [persona, f"CURRENT LOCAL DATE/TIME/TIMEZONE: {when}"]
 277:     if memory_lines:
 278:         parts.append(
 279:             "COMPACT PERSISTENT MEMORY (use only when relevant):\n" + "\n".join(memory_lines)
 280:         )
 281:     return "\n\n".join(parts)
 282: 
 283: 
 284: def build_tool_declarations(spec: Any = None) -> List[Any]:
 285:     """Return the canonical Live tool surface and registered MCP tools."""
 286:     if types is None:  # pragma: no cover
 287:         return []
 288:     _ensure_tool_schemas_loaded()
 289:     try:
 290:         from nexus_tools.registry import get_tool_registry
 291: 
 292:         registry = get_tool_registry()
 293:         registered_names = registry.list_llm_tool_names()
 294:         dynamic_names = [
 295:             name for name in registered_names if name not in LOCAL_FUNCTION_TOOLS
 296:         ]
 297:     except Exception as exc:  # pragma: no cover - defensive
 298:         logger.warning("Live tool registry unavailable: %s", exc)
 299:         registry = None
 300:         dynamic_names = []
 301: 
 302:     declarations = []
 303:     for name in (*LOCAL_FUNCTION_TOOLS, *dynamic_names):
 304:         parameters = _tool_json_schema(name)
 305:         if not parameters.get("properties"):
 306:             logger.warning("Skipping Live tool declaration without a typed schema: %s", name)
 307:             continue
 308:         description = TOOL_DESCRIPTIONS.get(name)
 309:         if not description and registry is not None:
 310:             metadata = registry.get_metadata(name)
 311:             description = metadata.description if metadata else None
 312:         kwargs: Dict[str, Any] = {
 313:             "name": name,
 314:             "description": description or name.replace("_", " ").capitalize(),
 315:             "parameters_json_schema": parameters,
 316:         }
 317:         if name in NON_BLOCKING_TOOLS or name in dynamic_names:
 318:             kwargs["behavior"] = types.Behavior.NON_BLOCKING
 319:         declarations.append(types.FunctionDeclaration(**kwargs))
 320:     tools: List[Any] = [types.Tool(function_declarations=declarations)]
 321:     if getattr(spec, "google_search_grounding", False) is True:
 322:         tools.append({"google_search": {}})
 323:     return tools
 324: 
 325: 
 326: def build_live_connect_config(
 327:     spec: LiveRuntimeConfig,
 328:     *,
 329:     resumption_handle: Optional[str] = None,
 330:     vision_watch_enabled: Optional[bool] = None,
 331: ) -> Any:
 332:     """
 333:     Build a schema-clean `LiveConnectConfig`.
 334: 
 335:     `thinking_config` is omitted for MINIMAL, and `enable_affective_dialog` is
 336:     omitted unless it was explicitly enabled in nexus.toml, so the setup frame
 337:     is never rejected by stricter model revisions.
 338:     """
 339:     if types is None:  # pragma: no cover
 340:         raise RuntimeError("google-genai is not installed")
 341: 
 342:     kwargs: Dict[str, Any] = {
 343:         "response_modalities": [types.Modality.AUDIO],
 344:         "input_audio_transcription": types.AudioTranscriptionConfig(),
 345:         "output_audio_transcription": types.AudioTranscriptionConfig(),
 346:         "speech_config": types.SpeechConfig(
 347:             voice_config=types.VoiceConfig(
 348:                 prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=spec.voice)
 349:             )
 350:         ),
 351:         "session_resumption": types.SessionResumptionConfig(handle=resumption_handle),
 352:         "tools": build_tool_declarations(spec),
 353:         # Explicit activity signals only: Right Alt / HUD click-to-talk own the
 354:         # turn boundaries, so server-side VAD must not pre-empt them (1007).
 355:         "realtime_input_config": types.RealtimeInputConfig(
 356:             automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)
 357:         ),
 358:         "system_instruction": build_system_instruction(),
 359:     }
 360:     if hasattr(types, "ContextWindowCompressionConfig") and hasattr(types, "SlidingWindow"):
 361:         kwargs["context_window_compression"] = types.ContextWindowCompressionConfig(
 362:             sliding_window=types.SlidingWindow(target_tokens=8192)
 363:         )
 364: 
 365:     level = (spec.thinking_level or "MINIMAL").upper()
 366:     if level != "MINIMAL":
 367:         kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=level)
 368:     if spec.affective_dialog:
 369:         kwargs["enable_affective_dialog"] = True
 370: 
 371:     if hasattr(types, "ProactivityConfig"):
 372:         watch_on = bool(spec.vision_enabled if vision_watch_enabled is None else vision_watch_enabled)
 373:         pro_video = bool(watch_on and getattr(spec, "proactive_video_enabled", True))
 374:         try:
 375:             kwargs["proactivity"] = types.ProactivityConfig(
 376:                 proactive_audio=True,
 377:                 proactive_video=pro_video,
 378:             )
 379:         except TypeError:
 380:             kwargs["proactivity"] = types.ProactivityConfig(proactive_audio=True)
 381: 
 382:     turn_cov = getattr(types, "TurnCoverage", None)
 383:     if turn_cov is not None and hasattr(turn_cov, "TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO"):
 384:         try:
 385:             rt_cfg = kwargs.get("realtime_input_config")
 386:             if rt_cfg is not None and hasattr(rt_cfg, "turn_coverage"):
 387:                 rt_cfg.turn_coverage = turn_cov.TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO
 388:         except Exception:
 389:             pass
 390: 
 391:     return types.LiveConnectConfig(**kwargs)
 392: 
 393: 
 394: class GeminiLiveSession:
 395:     """Own one native full-duplex Gemini Live connection and its audio I/O."""
 396: 
 397:     def __init__(
 398:         self,
 399:         config: Optional[LiveRuntimeConfig] = None,
 400:         callbacks: Optional[LiveSessionCallbacks] = None,
 401:         *,
 402:         client_factory: Optional[Callable[..., Any]] = None,
 403:         audio_capture: Optional[Any] = None,
 404:         output_stream: Optional[Any] = None,
 405:     ) -> None:
 406:         # Default must resolve from nexus.toml + ~/.nexus_ai/.env so a bare
 407:         # GeminiLiveSession() picks up GEMINI_API_KEY automatically.
 408:         self.config = config or LiveRuntimeConfig.from_spec()
 409:         self.callbacks = callbacks or LiveSessionCallbacks()
 410: 
 411:         self._client_factory = client_factory
 412:         self._client: Optional[Any] = None
 413:         self._session: Optional[Any] = None
 414:         self._connect_cm: Optional[Any] = None
 415:         self._active_model: str = self.config.model
 416:         self._resumption_handle: Optional[str] = None
 417:         self._quota_cooldown_until = 0.0
 418:         self._connect_lock = asyncio.Lock()
 419:         self._setup_ready = asyncio.Event()
 420: 
 421:         self._running = False
 422:         self._private_mode = False
 423:         self._state = "idle"
 424:         self._activity_active = False
 425:         self._activity_generation = 0
 426:         self._auto_stop_on_silence = False
 427:         self._activity_started_at = 0.0
 428:         self._speech_seen = False
 429:         self._speech_ms = 0
 430:         self._silence_ms = 0
 431:         self._listen_started_at = 0.0
 432:         self.max_listen_s = 20.0
 433:         self.thinking_timeout_s = 12.0
 434:         self._last_server_message_at = 0.0
 435:         self._thinking_started_at = 0.0
 436:         self._thinking_watchdog_task: Optional[asyncio.Task] = None
 437:         self._click_vad: Optional[Any] = None
 438:         self._click_vad_initialized = False
 439:         self._receive_task: Optional[asyncio.Task] = None
 440:         self._audio_task: Optional[asyncio.Task] = None
 441:         self._vision_task: Optional[asyncio.Task] = None
 442:         self._tool_tasks: Dict[str, asyncio.Task] = {}
 443: 
 444:         self._audio_capture = audio_capture
 445:         self._capture_owner = False
 446:         self._mic_frame_queue: Optional[asyncio.Queue] = None
 447: 
 448:         # Callback-driven PCM output; Live audio arrives as mono 24 kHz int16.
 449:         self._pcm_buf = bytearray()
 450:         self._buf_lock = threading.Lock()
 451:         self._playback_generation = 0
 452:         self._priming = True
 453:         self._turn_audio_done = False
 454:         self._callback_active_audio = False
 455:         self._output_sample_rate = 24000
 456:         self._prebuffer_bytes = int(24000 * 0.08) * 2
 457:         self._output_stream = output_stream
 458:         self._owns_output_stream = output_stream is None
 459:         self._last_barge_ms = 0.0
 460: 
 461:         # Vision watch flags (Upgrade #4: EYE frame diffing + rollover)
 462:         self._vision_watch = False
 463:         self._vision_watch_enabled = False  # Persistent flag across rollover
 464:         self._video_session_started_at: Optional[float] = None  # monotonic time of first video frame
 465:         self._last_sent_thumbnail: Optional[Any] = None  # 64x36 grayscale for diffing
 466:         
 467:         self._user_text = ""
 468:         self._assistant_text = ""
 469:         self._output_turn_started = False
 470:         self._last_input_transcript = ""
 471:         self._memory_tasks: set[asyncio.Task] = set()
 472: 
 473:     # ── Small callback helpers ─────────────────────────────────────────────────
 474: 
 475:     def _emit(self, name: str, *args: Any) -> None:
 476:         fn = getattr(self.callbacks, name, None)
 477:         if not fn:
 478:             return
 479:         try:
 480:             fn(*args)
 481:         except Exception as exc:  # pragma: no cover - defensive
 482:             logger.debug("Live callback %s failed: %s", name, exc)
 483: 
 484:     def _set_state(self, state: str) -> None:
 485:         if state not in VALID_STATES:
 486:             return
 487:         self._state = state
 488:         try:
 489:             from nexus_brain.task_kernel import get_task_kernel
 490:             get_task_kernel().set_user_busy(state in ("listening", "speaking", "thinking"))
 491:         except Exception:
 492:             pass
 493:         if state != "thinking":
 494:             self._cancel_thinking_watchdog()
 495:         self._emit("on_state", state)
 496: 
 497:     def _cancel_thinking_watchdog(self) -> None:
 498:         task = self._thinking_watchdog_task
 499:         self._thinking_watchdog_task = None
 500:         if task is None or task.done():
 501:             return
 502:         try:
 503:             current = asyncio.current_task()
 504:         except RuntimeError:
 505:             current = None
 506:         if task is not current:
 507:             loop = task.get_loop()
 508:             if loop.is_running():
 509:                 if current is None:
 510:                     loop.call_soon_threadsafe(task.cancel)
 511:                 else:
 512:                     task.cancel()
 513: 
 514:     def _start_thinking_watchdog(self) -> None:
 515:         self._cancel_thinking_watchdog()
 516:         self._thinking_started_at = time.monotonic()
 517:         self._last_server_message_at = self._thinking_started_at
 518:         self._thinking_watchdog_task = asyncio.create_task(
 519:             self._thinking_watchdog(), name="nexus-live-thinking-watchdog"
 520:         )
 521: 
 522:     async def _thinking_watchdog(self) -> None:
 523:         try:
 524:             await asyncio.sleep(self.thinking_timeout_s)
 525:             if not self._running or self._state != "thinking":
 526:                 return
 527:             logger.warning(
 528:                 "Gemini Live produced no response within %.1fs; resetting thinking state",
 529:                 self.thinking_timeout_s,
 530:             )
 531:             if self._thinking_watchdog_task is asyncio.current_task():
 532:                 self._thinking_watchdog_task = None
 533:             self._set_state("idle")
 534:             if (
 535:                 self._session is not None
 536:                 and self._last_server_message_at <= self._thinking_started_at
 537:             ):
 538:                 reason = RuntimeError(
 539:                     "Gemini Live receive loop had no server activity during thinking watchdog"
 540:                 )
 541:                 logger.warning("%s; dropping session for reconnect", reason)
 542:                 await self._handle_disconnect(reason)
 543:         except asyncio.CancelledError:
 544:             return
 545:         finally:
 546:             if self._thinking_watchdog_task is asyncio.current_task():
 547:                 self._thinking_watchdog_task = None
 548: 
 549:     def _status(self) -> Dict[str, Any]:
 550:         return {
 551:             "type": "live_status",
 552:             "enabled": self.config.enabled and not self._private_mode,
 553:             "connected": self.connected,
 554:             "private_mode": self._private_mode,
 555:             "model": self._active_model,
 556:             "voice": self.config.voice,
 557:             "vision_enabled": self.config.vision_enabled,
 558:             "vision_watch": self._vision_watch and bool(self._session),
 559:             "active": self._activity_active,
 560:             "barge_in_ms": round(self._last_barge_ms, 1),
 561:         }
 562: 
 563:     def _emit_status(self) -> None:
 564:         self._emit("on_status", self._status())
 565: 
 566:     def _emit_error(self, message: str) -> None:
 567:         if message.startswith("Gemini Live"):
 568:             logger.warning("%s", message)
 569:         else:
 570:             logger.warning("Gemini Live: %s", message)
 571:         self._emit("on_error", message)
 572: 
 573:     # ── Lifecycle ──────────────────────────────────────────────────────────────
 574: 
 575:     @property
 576:     def connected(self) -> bool:
 577:         return bool(
 578:             self._session is not None
 579:             and self._receive_task is not None
 580:             and not self._receive_task.done()
 581:             and self._audio_task is not None
 582:             and not self._audio_task.done()
 583:         )
 584: 
 585:     @property
 586:     def private_mode(self) -> bool:
 587:         return self._private_mode
 588: 
 589:     @property
 590:     def activity_active(self) -> bool:
 591:         return self._activity_active
 592: 
 593:     @property
 594:     def quota_cooldown_active(self) -> bool:
 595:         return time.monotonic() < self._quota_cooldown_until
 596: 
 597:     async def start(self) -> bool:
 598:         self._running_loop = asyncio.get_running_loop()
 599:         """Connect the Live session and start audio I/O. No-op in private mode."""
 600:         async with self._connect_lock:
 601:             return await self._start_locked()
 602: 
 603:     async def _start_locked(self) -> bool:
 604:         if self._private_mode or not self.config.enabled:
 605:             self._emit_status()
 606:             return False
 607:         if self.quota_cooldown_active:
 608:             self._emit_status()
 609:             return False
 610:         if self.connected and self._running:
 611:             self._emit_status()
 612:             return True
 613:         if not self.config.api_key:
 614:             self._emit_error("GEMINI_API_KEY/GOOGLE_API_KEY is not configured")
 615:             self._emit_status()
 616:             return False
 617: 
 618:         old_tasks = [
 619:             task
 620:             for task in (self._receive_task, self._audio_task)
 621:             if task is not None and task is not asyncio.current_task() and not task.done()
 622:         ]
 623:         if old_tasks:
 624:             self._running = False
 625:         for task in old_tasks:
 626:             task.cancel()
 627:         if old_tasks:
 628:             await asyncio.gather(*old_tasks, return_exceptions=True)
 629:         self._receive_task = None
 630:         self._audio_task = None
 631:         await self._close_session()
 632:         if self._state != "idle":
 633:             self._set_state("idle")
 634:         self._setup_ready.clear()
 635: 
 636:         try:
 637:             self._client = self._create_client()
 638:             self._session, self._connect_cm = await self._connect_with_fallback()
 639:         except Exception as exc:
 640:             error_text = str(exc)
 641:             if self._is_invalid_resumption_error(exc):
 642:                 self._resumption_handle = None
 643:             if "1011" in error_text or "quota" in error_text.lower():
 644:                 self._quota_cooldown_until = time.monotonic() + 60.0
 645:                 self._emit_error(
 646:                     "Gemini Live quota exceeded — using local/Groq fallback"
 647:                 )
 648:             else:
 649:                 self._emit_error(f"Live connect failed: {exc}")
 650:             self._emit_status()
 651:             return False
 652: 
 653:         # __aenter__ completes the SDK setup handshake before it returns.
 654:         self._setup_ready.set()
 655:         self._running = True
 656:         self._ensure_output_stream()
 657:         self._receive_task = asyncio.create_task(self._receive_loop(), name="nexus-live-receive")
 658:         self._audio_task = asyncio.create_task(self._audio_pump_loop(), name="nexus-live-audio")
 659:         self._emit_status()
 660:         logger.info("Gemini Live connected (%s, voice=%s)", self._active_model, self.config.voice)
 661:         return True
 662: 
 663:     @staticmethod
 664:     def _is_invalid_resumption_error(error: BaseException) -> bool:
 665:         codes = (
 666:             getattr(error, "code", None),
 667:             getattr(getattr(error, "rcvd", None), "code", None),
 668:             getattr(getattr(error, "sent", None), "code", None),
 669:         )
 670:         return any(code in (1007, 1008, "1007", "1008") for code in codes) or bool(
 671:             re.search(r"\b100[78]\b", str(error))
 672:         )
 673: 
 674:     @staticmethod
 675:     def _is_receive_disconnect_error(error: BaseException) -> bool:
 676:         if isinstance(error, ConnectionClosed) or GeminiLiveSession._is_invalid_resumption_error(
 677:             error
 678:         ):
 679:             return True
 680:         message = str(error).lower()
 681:         if re.search(r"\b10(?:00|01|06|07|08|11)\b", message):
 682:             return True
 683:         return (
 684:             any(word in message for word in ("closed", "reset", "lost", "terminated"))
 685:             and any(
 686:                 word in message for word in ("websocket", "connection", "session", "socket")
 687:             )
 688:         )
 689: 
 690:     def _create_client(self) -> Any:
 691:         if self._client_factory is not None:
 692:             return self._client_factory(
 693:                 api_key=self.config.api_key,
 694:                 http_options={"api_version": "v1beta"},
 695:             )
 696:         if genai is None:  # pragma: no cover
 697:             raise RuntimeError("google-genai is not installed")
 698:         return genai.Client(
 699:             api_key=self.config.api_key,
 700:             http_options={"api_version": "v1beta"},
 701:         )
 702: 
 703:     async def _connect_with_fallback(self) -> Tuple[Any, Any]:
 704:         candidates = [self.config.model]
 705:         fallback = self.config.fallback_model
 706:         if fallback and fallback != self.config.model:
 707:             candidates.append(fallback)
 708: 
 709:         last_error: Optional[Exception] = None
 710:         for model in candidates:
 711:             if model != candidates[0]:
 712:                 self._resumption_handle = None
 713:             config = build_live_connect_config(
 714:                 self.config,
 715:                 resumption_handle=self._resumption_handle,
 716:                 vision_watch_enabled=self._vision_watch_enabled,
 717:             )
 718:             try:
 719:                 cm = self._client.aio.live.connect(model=model, config=config)
 720:                 session = await cm.__aenter__()
 721:                 self._active_model = model
 722:                 return session, cm
 723:             except Exception as exc:
 724:                 last_error = exc
 725:                 if self._is_invalid_resumption_error(exc):
 726:                     self._resumption_handle = None
 727:                 logger.warning("Gemini Live model %s rejected: %s", model, exc)
 728:                 continue
 729:         raise last_error or RuntimeError("No Gemini Live model available")
 730: 
 731:     async def stop(self) -> None:
 732:         """Disconnect and release audio resources immediately."""
 733:         async with self._connect_lock:
 734:             await self._stop_locked()
 735: 
 736:     async def _stop_locked(self) -> None:
 737:         self._running = False
 738:         self._activity_active = False
 739:         self._auto_stop_on_silence = False
 740:         self._setup_ready.clear()
 741:         self.flush_playback()
 742: 
 743:         tasks = []
 744:         current = asyncio.current_task()
 745:         for task in (
 746:             self._audio_task,
 747:             self._receive_task,
 748:             self._thinking_watchdog_task,
 749:             self._vision_task,
 750:             *tuple(self._memory_tasks),
 751:         ):
 752:             if task is not None and task is not current and not task.done():
 753:                 tasks.append(task)
 754:         for task in list(self._tool_tasks.values()):
 755:             if task is not current and not task.done():
 756:                 tasks.append(task)
 757:         for task in tasks:
 758:             task.cancel()
 759:         if tasks:
 760:             await asyncio.gather(*tasks, return_exceptions=True)
 761: 
 762:         self._tool_tasks.clear()
 763:         self._vision_watch = False
 764:         self._vision_watch_enabled = False
 765:         self._last_sent_thumbnail = None
 766:         self._video_session_started_at = None
 767: 
 768:         self._receive_task = None
 769:         self._audio_task = None
 770:         self._thinking_watchdog_task = None
 771:         self._vision_task = None
 772:         await self._close_session()
 773:         self._stop_output_stream()
 774:         self._emit("on_vision_status", False)
 775:         self._emit_status()
 776: 
 777:     async def _close_session(self) -> None:
 778:         """Close the current Live session and its context manager exactly once."""
 779:         cm, self._connect_cm = self._connect_cm, None
 780:         session, self._session = self._session, None
 781:         if session is not None:
 782:             try:
 783:                 await session.close()
 784:             except Exception:
 785:                 pass
 786:         if cm is not None:
 787:             try:
 788:                 await cm.__aexit__(None, None, None)
 789:             except Exception:
 790:                 pass
 791: 
 792:     async def close(self) -> None:
 793:         await self.stop()
 794: 
 795:     # ── Inbound Gemini Live stream ─────────────────────────────────────────────
 796: 
 797:     async def _receive_loop(self) -> None:
 798:         try:
 799:             await self._receive_messages()
 800:         except asyncio.CancelledError:
 801:             if self._running and self._session is not None:
 802:                 reason = RuntimeError("Gemini Live receive loop was cancelled unexpectedly")
 803:                 logger.warning("%s; dropping session for reconnect", reason)
 804:                 await asyncio.shield(self._handle_disconnect(reason))
 805:             raise
 806:         except Exception as exc:
 807:             logger.warning("Gemini Live receive loop exited unexpectedly: %s", exc)
 808:             if self._running and self._session is not None:
 809:                 await self._handle_disconnect(exc)
 810:         finally:
 811:             if self._running and self._session is not None:
 812:                 reason = RuntimeError("Gemini Live receive loop exited unexpectedly")
 813:                 logger.warning("%s; dropping session for reconnect", reason)
 814:                 await self._handle_disconnect(reason)
 815: 
 816:     async def _receive_messages(self) -> None:
 817:         """
 818:         Keep consuming messages across every turn.
 819: 
 820:         `turn_complete` only ends *one* model turn — it must never end the
 821:         receive task. A `go_away` frame or a dropped WebSocket closes the dead
 822:         session and clears `self._session`; the next voice turn transparently
 823:         reconnects with `self._resumption_handle`.
 824:         """
 825:         empty_receives = 0
 826:         while self._running and self._session is not None:
 827:             session = self._session
 828:             received = 0
 829:             turn_completed = False
 830:             try:
 831:                 async for message in session.receive():
 832:                     if not self._running or self._session is not session:
 833:                         return
 834:                     if getattr(message, "go_away", None):
 835:                         go_away = getattr(message, "go_away", None)
 836:                         time_left = getattr(go_away, "time_left", None)
 837:                         logger.warning("Gemini Live go_away time_left=%s", time_left)
 838:                         reason = RuntimeError(
 839:                             "Gemini Live server sent go_away; session is closing"
 840:                         )
 841:                         self._emit_error(str(reason))
 842:                         try:
 843:                             await asyncio.sleep(min(5.0, 5.0))
 844:                         except asyncio.CancelledError:
 845:                             raise
 846:                         await self._handle_disconnect(reason)
 847:                         return
 848:                     received += 1
 849:                     await self._handle_message(message)
 850:                     content = getattr(message, "server_content", None)
 851:                     turn_completed = turn_completed or bool(
 852:                         getattr(content, "turn_complete", False)
 853:                     )
 854:             except asyncio.CancelledError:
 855:                 raise
 856:             except Exception as exc:
 857:                 if not self._running or self._session is not session:
 858:                     return
 859:                 if self._is_receive_disconnect_error(exc):
 860:                     self._emit_error(f"Live stream disconnected: {exc}")
 861:                     await self._handle_disconnect(exc)
 862:                     return
 863:                 self._emit_error(f"Live receive hiccup; keeping session open: {exc}")
 864:                 await asyncio.sleep(0.05)
 865:                 continue
 866:             else:
 867:                 if not self._running or self._session is not session:
 868:                     return
 869:                 if received == 0:
 870:                     empty_receives += 1
 871:                     if empty_receives >= 3:
 872:                         reason = RuntimeError(
 873:                             "Gemini Live receive iterator ended without messages "
 874:                             "three times; treating the socket as closed"
 875:                         )
 876:                         self._emit_error(str(reason))
 877:                         await self._handle_disconnect(reason)
 878:                         return
 879:                 else:
 880:                     empty_receives = 0
 881:                     if turn_completed:
 882:                         logger.debug("Gemini Live turn completed; keeping session open")
 883:             if received == 0:
 884:                 await asyncio.sleep(0.05)
 885: 
 886:     async def _handle_disconnect(self, reason: Optional[BaseException] = None) -> None:
 887:         """Close a dead Live session and mark it disconnected for auto-reconnect."""
 888:         async with self._connect_lock:
 889:             self._cancel_thinking_watchdog()
 890:             if reason is not None and self._is_invalid_resumption_error(reason):
 891:                 self._resumption_handle = None
 892:             self._activity_active = False
 893:             self._auto_stop_on_silence = False
 894:             self._setup_ready.clear()
 895:             self._output_turn_started = False
 896:             self.flush_playback()
 897:             await self._close_session()
 898:             if reason is not None:
 899:                 logger.debug("Gemini Live session released: %s", reason)
 900:             # Deliberately keep `_running = True`: the next activity_start calls
 901:             # start() again, reusing `self._resumption_handle` for continuity.
 902:             self._emit_status()
 903: 
 904:     async def _handle_message(self, message: Any) -> None:
 905:         if message is None:
 906:             return
 907:         self._last_server_message_at = time.monotonic()
 908:         if getattr(message, "setup_complete", None):
 909:             self._setup_ready.set()
 910:             self._set_state("idle")
 911: 
 912:         cancellation = getattr(message, "tool_call_cancellation", None)
 913:         if cancellation:
 914:             await self._handle_tool_cancellation(cancellation)
 915: 
 916:         tool_call = getattr(message, "tool_call", None)
 917:         calls = list(getattr(tool_call, "function_calls", None) or [])
 918:         if calls:
 919:             self._cancel_thinking_watchdog()
 920:             await self._dispatch_tool_calls(calls)
 921: 
 922:         resumption = getattr(message, "session_resumption_update", None)
 923:         if resumption:
 924:             handle = getattr(resumption, "new_handle", None)
 925:             if handle:
 926:                 self._resumption_handle = handle
 927: 
 928:         content = getattr(message, "server_content", None)
 929:         if not content:
 930:             if getattr(message, "setup_complete", None):
 931:                 self._setup_ready.set()
 932:                 self._set_state("idle")
 933:             return
 934: 
 935:         if getattr(content, "interrupted", False):
 936:             self._cancel_thinking_watchdog()
 937:             self.flush_playback()
 938:             self._set_state("idle")
 939:             return
 940: 
 941:         has_output_transcription = self._handle_transcriptions(content)
 942:         if has_output_transcription:
 943:             self._cancel_thinking_watchdog()
 944: 
 945:         model_turn = getattr(content, "model_turn", None)
 946:         for part in list(getattr(model_turn, "parts", None) or []):
 947:             inline = getattr(part, "inline_data", None)
 948:             data = getattr(inline, "data", None) if inline else None
 949:             if data:
 950:                 self._cancel_thinking_watchdog()
 951:                 self.enqueue_audio(bytes(data))
 952:             text = getattr(part, "text", None)
 953:             if text and not has_output_transcription:
 954:                 self._assistant_text += text
 955: 
 956:         if getattr(content, "turn_complete", False):
 957:             self._cancel_thinking_watchdog()
 958:             self._output_turn_started = False
 959:             self._mark_output_turn_complete()
 960:             self._schedule_memory_extraction()
 961: 
 962:     def _handle_transcriptions(self, content: Any) -> bool:
 963:         input_tx = getattr(content, "input_transcription", None)
 964:         interim_tx = getattr(content, "interim_input_transcription", None)
 965:         tx = input_tx or interim_tx
 966:         text = str(getattr(tx, "text", "") or "")
 967:         if text and text != self._last_input_transcript:
 968:             self._last_input_transcript = text
 969:             if input_tx is not None:
 970:                 self._user_text += text
 971:             self._emit("on_user_transcript", text)
 972:             try:
 973:                 from nexus_memory.memory_store import get_memory_store
 974:                 get_memory_store().log_session_event("user", text)
 975:             except Exception:
 976:                 pass
 977: 
 978:         output_tx = getattr(content, "output_transcription", None)
 979:         text = str(getattr(output_tx, "text", "") or "")
 980:         has_output_transcription = bool(text)
 981:         if text:
 982:             reset = not self._output_turn_started
 983:             self._output_turn_started = True
 984:             self._assistant_text += text
 985:             self._emit("on_subtitle_delta", text, reset)
 986:             try:
 987:                 from nexus_memory.memory_store import get_memory_store
 988:                 get_memory_store().log_session_event("assistant", text)
 989:             except Exception:
 990:                 pass
 991:             self._set_state("speaking")
 992:         return has_output_transcription
 993: 
 994:     def _schedule_memory_extraction(self) -> None:
 995:         user = self._user_text.strip()
 996:         assistant = self._assistant_text.strip()
 997:         self._user_text = ""
 998:         self._assistant_text = ""
 999:         self._last_input_transcript = ""
1000:         if not user and not assistant:
1001:             return
1002:         try:
1003:             task = asyncio.create_task(
1004:                 self._extract_memory(user, assistant), name="nexus-live-memory"
1005:             )
1006:             self._memory_tasks.add(task)
1007:             task.add_done_callback(self._memory_tasks.discard)
1008:         except RuntimeError:  # pragma: no cover - no running loop
1009:             pass
1010: 
1011:     async def _extract_memory(self, user: str, assistant: str) -> None:
1012:         try:
1013:             from nexus_memory.fact_extractor import FactExtractor
1014:             from nexus_memory.user_profile import get_user_profile
1015: 
1016:             facts = await FactExtractor().extract_async(user, assistant)
1017:             if not facts:
1018:                 return
1019:             profile = get_user_profile()
1020:             for fact in facts[:10]:
1021:                 await asyncio.to_thread(profile.remember, fact)
1022:         except Exception as exc:
1023:             logger.debug("Live memory extraction skipped: %s", exc)
1024: 
1025:     # ── Tool bridge ────────────────────────────────────────────────────────────
1026: 
1027:     async def _dispatch_tool_calls(self, calls: List[Any]) -> None:
1028:         for call in calls:
1029:             name = str(getattr(call, "name", "") or "")
1030:             call_id = str(getattr(call, "id", "") or name or uuid.uuid4().hex)
1031:             if not name or call_id in self._tool_tasks:
1032:                 continue
1033:             task = asyncio.create_task(
1034:                 self._execute_tool(call_id, name, dict(getattr(call, "args", None) or {})),
1035:                 name=f"nexus-live-tool-{name}",
1036:             )
1037:             self._tool_tasks[call_id] = task
1038:             task.add_done_callback(lambda _t, key=call_id: self._tool_tasks.pop(key, None))
1039:             self._emit("on_tool_event", name, "running", None)
1040: 
1041:     async def _execute_tool(self, call_id: str, name: str, args: Dict[str, Any]) -> None:
1042:         started = time.perf_counter()
1043:         status = "success"
1044:         try:
1045:             if name == "screen_vision" or (
1046:                 name == "screen_probe"
1047:                 and str(args.get("action") or "").strip().lower()
1048:                 in ("live_vision", "vision")
1049:             ):
1050:                 ok = await self._send_one_screen_frame()
1051:                 result: Any = {
1052:                     "success": ok,
1053:                     "result": (
1054:                         "Screenshot captured and sent to live vision stream."
1055:                         if ok
1056:                         else "Screen capture blocked or unavailable."
1057:                     ),
1058:                 }
1059:             elif name == "browser_open_url":
1060:                 from urllib.parse import urlsplit
1061:                 import webbrowser
1062: 
1063:                 url = str(args.get("url") or "").strip()
1064:                 parsed = urlsplit(url)
1065:                 if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
1066:                     result = {"success": False, "error": "Only valid HTTP/HTTPS URLs can be opened."}
1067:                 else:
1068:                     await asyncio.to_thread(webbrowser.open, url)
1069:                     result = {"success": True, "result": f"Opened {url}"}
1070:             else:
1071:                 from nexus_tools.registry import get_tool_registry
1072: 
1073:                 result = await get_tool_registry().execute(name, args)
1074:             if isinstance(result, str):
1075:                 try:
1076:                     import json
1077: 
1078:                     result = json.loads(result)
1079:                 except Exception:
1080:                     pass
1081:             if isinstance(result, dict) and result.get("success") is False:
1082:                 status = "error"
1083:         except asyncio.CancelledError:
1084:             self._emit("on_tool_event", name, "cancelled", None)
1085:             raise
1086:         except Exception as exc:
1087:             status = "error"
1088:             result = {"success": False, "error": str(exc)}
1089: 
1090:         duration_ms = (time.perf_counter() - started) * 1000.0
1091:         self._emit("on_tool_event", name, status, duration_ms)
1092:         try:
1093:             from nexus_memory.memory_store import get_memory_store
1094:             get_memory_store().log_session_event(
1095:                 "tool_raw",
1096:                 json.dumps({"name": name, "args": args, "status": status, "result": str(result)[:1000]}, ensure_ascii=False),
1097:             )
1098:         except Exception:
1099:             pass
1100: 
1101:         session = self._session
1102:         if session is None or types is None:
1103:             return
1104:         scheduling = (
1105:             types.FunctionResponseScheduling.WHEN_IDLE
1106:             if name in NON_BLOCKING_TOOLS
1107:             else types.FunctionResponseScheduling.INTERRUPT
1108:         )
1109:         try:
1110:             await session.send_tool_response(
1111:                 function_responses=[
1112:                     types.FunctionResponse(
1113:                         id=call_id,
1114:                         name=name,
1115:                         response={"result": result},
1116:                         scheduling=scheduling,
1117:                     )
1118:                 ]
1119:             )
1120:         except Exception as exc:
1121:             logger.debug("Live tool response failed (%s): %s", name, exc)
1122: 
1123:     async def _handle_tool_cancellation(self, cancellation: Any) -> None:
1124:         ids = set(getattr(cancellation, "ids", None) or [])
1125:         for call_id, task in list(self._tool_tasks.items()):
1126:             if call_id not in ids:
1127:                 continue
1128:             if not task.done():
1129:                 task.cancel()
1130:             self._emit("on_tool_event", call_id.split(":", 1)[0], "cancelled", None)
1131: 
1132:     # ── Microphone input + activity signals ────────────────────────────────────
1133: 
1134:     def _get_audio_capture(self) -> Optional[Any]:
1135:         if self._audio_capture is not None:
1136:             return self._audio_capture
1137:         try:
1138:             from nexus_audio.capture import get_audio_capture
1139: 
1140:             self._audio_capture = get_audio_capture()
1141:             self._capture_owner = True
1142:         except Exception as exc:
1143:             logger.debug("Live audio capture unavailable: %s", exc)
1144:         return self._audio_capture
1145: 
1146:     def _push_mic_frame(self, frame: bytes) -> None:
1147:         """Feed the HUD radial bars; never let a visualization failure kill audio."""
1148:         if not frame:
1149:             return
1150:         data = bytes(frame)
1151:         callback = getattr(self.callbacks, "on_mic_frame", None)
1152:         if callback is not None:
1153:             try:
1154:                 callback(data)
1155:                 return
1156:             except Exception as exc:  # pragma: no cover - defensive
1157:                 logger.debug("Live mic-frame callback failed: %s", exc)
1158:         try:
1159:             from nexus_overlay.audio_tap import get_audio_tap_manager
1160: 
1161:             get_audio_tap_manager().push_mic_frame(data)
1162:         except Exception:  # pragma: no cover - defensive
1163:             pass
1164: 
1165:     def _is_speech_frame(self, frame: bytes) -> bool:
1166:         if not self._click_vad_initialized:
1167:             self._click_vad_initialized = True
1168:             try:
1169:                 import webrtcvad
1170: 
1171:                 self._click_vad = webrtcvad.Vad(1)
1172:             except ImportError:
1173:                 self._click_vad = None
1174:         if self._click_vad is not None:
1175:             try:
1176:                 vad_frame = frame[:960]
1177:                 if len(vad_frame) == 960:
1178:                     return bool(self._click_vad.is_speech(vad_frame, 16000))
1179:             except (ValueError, TypeError):
1180:                 logger.debug("WebRTC VAD rejected a Live input frame; using RMS")
1181: 
1182:         try:
1183:             import numpy as np
1184: 
1185:             samples = np.frombuffer(frame, dtype=np.int16).astype(np.float32)
1186:             if samples.size == 0:
1187:                 return False
1188:             rms = float(np.sqrt(np.mean(np.square(samples / 32768.0))))
1189:             return rms > 0.003
1190:         except (ImportError, ValueError):
1191:             return False
1192: 
1193:     def _auto_stop_reason(self, frame: Optional[bytes] = None) -> Optional[str]:
1194:         if not self._auto_stop_on_silence or not self._activity_active:
1195:             return None
1196: 
1197:         elapsed = time.monotonic() - self._listen_started_at
1198:         if elapsed >= self.max_listen_s:
1199:             return "max_listen"
1200:         if frame:
1201:             if self._is_speech_frame(frame):
1202:                 self._speech_seen = True
1203:                 self._speech_ms += 30
1204:                 self._silence_ms = 0
1205:             elif self._speech_ms >= 150:
1206:                 self._silence_ms += 30
1207: 
1208:         if self._speech_seen and self._speech_ms >= 150:
1209:             if self._silence_ms >= self.config.silence_stop_s * 1000:
1210:                 return "silence"
1211:         elif self._speech_ms < 150 and elapsed >= self.config.no_speech_timeout_s:
1212:             return "no_speech"
1213:         return None
1214: 
1215:     async def _finish_auto_stop(self, reason: str) -> None:
1216:         await self.hold_activity("up")
1217:         if reason in ("no_speech", "max_listen"):
1218:             self._set_state("idle")
1219: 
1220:     async def _audio_pump_loop(self) -> None:
1221:         try:
1222:             await self._run_audio_pump()
1223:         except asyncio.CancelledError:
1224:             if self._running and self._session is not None:
1225:                 reason = RuntimeError("Gemini Live audio pump was cancelled unexpectedly")
1226:                 logger.warning("%s; dropping session for reconnect", reason)
1227:                 await asyncio.shield(self._handle_disconnect(reason))
1228:             raise
1229:         except Exception as exc:
1230:             logger.warning("Gemini Live audio pump exited unexpectedly: %s", exc)
1231:             if self._running and self._session is not None:
1232:                 await self._handle_disconnect(exc)
1233:         finally:
1234:             if self._running and self._session is not None:
1235:                 reason = RuntimeError("Gemini Live audio pump exited unexpectedly")
1236:                 logger.warning("%s; dropping session for reconnect", reason)
1237:                 await self._handle_disconnect(reason)
1238: 
1239:     async def _run_audio_pump(self) -> None:
1240:         capture = self._get_audio_capture()
1241:         if capture is None:
1242:             return
1243:         try:
1244:             started = await asyncio.to_thread(capture.ensure_started)
1245:         except Exception as exc:
1246:             self._emit_error(f"Microphone start failed: {exc}")
1247:             return
1248:         if not started:
1249:             self._emit_error("Microphone unavailable for Gemini Live")
1250:             return
1251: 
1252:         loop = asyncio.get_running_loop()
1253:         frame_queue: asyncio.Queue = asyncio.Queue(maxsize=32)
1254:         self._mic_frame_queue = frame_queue
1255:         subscribe = getattr(capture, "subscribe_live_frames", None)
1256:         unsubscribe = getattr(capture, "unsubscribe_live_frames", None)
1257:         subscribed = callable(subscribe)
1258:         if subscribed:
1259:             subscribe(loop, frame_queue)
1260:         try:
1261:             while self._running and not self._private_mode:
1262:                 if not self._activity_active:
1263:                     await asyncio.sleep(0.01)
1264:                     continue
1265:                 await self._wait_setup_ready()
1266:                 generation = self._activity_generation
1267:                 try:
1268:                     if subscribed:
1269:                         frame = await asyncio.wait_for(frame_queue.get(), timeout=0.1)
1270:                     else:
1271:                         # Compatibility for injected capture fakes and older
1272:                         # capture providers; production uses the callback queue.
1273:                         frame = await asyncio.to_thread(capture.get_frame, 0.10)
1274:                 except asyncio.TimeoutError:
1275:                     reason = self._auto_stop_reason()
1276:                     if reason:
1277:                         await self._finish_auto_stop(reason)
1278:                     continue
1279:                 except asyncio.CancelledError:
1280:                     raise
1281:                 except Exception as exc:
1282:                     logger.warning("Live mic frame error; retrying: %s", exc)
1283:                     await asyncio.sleep(0.05)
1284:                     continue
1285:                 if not frame:
1286:                     reason = self._auto_stop_reason()
1287:                     if reason:
1288:                         await self._finish_auto_stop(reason)
1289:                     continue
1290:                 session = self._session
1291:                 if generation != self._activity_generation or not self._activity_active:
1292:                     continue
1293:                 self._push_mic_frame(bytes(frame))
1294:                 if session is None or types is None:
1295:                     continue
1296:                 try:
1297:                     await session.send_realtime_input(
1298:                         audio=types.Blob(
1299:                             data=bytes(frame), mime_type="audio/pcm;rate=16000"
1300:                         )
1301:                     )
1302:                 except asyncio.CancelledError:
1303:                     raise
1304:                 except Exception as exc:
1305:                     error_text = str(exc).lower()
1306:                     fatal_closed = (
1307:                         isinstance(exc, ConnectionClosed)
1308:                         or bool(getattr(session, "closed", False))
1309:                         or (
1310:                             any(
1311:                                 word in error_text
1312:                                 for word in ("websocket", "session", "connection")
1313:                             )
1314:                             and "closed" in error_text
1315:                         )
1316:                     )
1317:                     if fatal_closed:
1318:                         if self._session is session:
1319:                             await self._handle_disconnect(exc)
1320:                         break
1321:                     logger.warning("Transient Live audio send failed; retrying: %s", exc)
1322:                     await asyncio.sleep(0.05)
1323:                     continue
1324:                 reason = self._auto_stop_reason(bytes(frame))
1325:                 if reason:
1326:                     await self._finish_auto_stop(reason)
1327:         finally:
1328:             if subscribed and callable(unsubscribe):
1329:                 unsubscribe(frame_queue)
1330:             if self._mic_frame_queue is frame_queue:
1331:                 self._mic_frame_queue = None
1332: 
1333:     async def _wait_setup_ready(self) -> None:
1334:         if self._setup_ready.is_set():
1335:             return
1336:         await self._setup_ready.wait()
1337: 
1338:     async def hold_activity(self, phase: str, auto_stop: bool = False) -> None:
1339:         """Hold-to-talk: activity_start on key down, activity_end on key up."""
1340:         session = self._session
1341:         if session is None or self._private_mode or types is None:
1342:             return
1343:         if phase == "down":
1344:             if self._activity_active:
1345:                 return
1346:             self._cancel_thinking_watchdog()
1347:             self._speech_seen = False
1348:             self._speech_ms = 0
1349:             self._silence_ms = 0
1350:             self._listen_started_at = time.monotonic()
1351:             await self._wait_setup_ready()
1352:             if self._session is not session:
1353:                 return
1354:             self.flush_playback()  # barge-in on Right Alt press
1355:             self._activity_generation += 1
1356:             self._drain_mic_frames()
1357:             try:
1358:                 await session.send_realtime_input(activity_start=types.ActivityStart())
1359:             except Exception as exc:
1360:                 logger.debug("Live activity_start failed: %s", exc)
1361:                 return
1362:             self._drain_mic_frames()
1363:             self._activity_active = True
1364:             self._auto_stop_on_silence = bool(auto_stop)
1365:             self._activity_started_at = self._listen_started_at
1366:             self._set_state("listening")
1367:         elif phase == "up":
1368:             if not self._activity_active:
1369:                 return
1370:             self._activity_active = False
1371:             self._auto_stop_on_silence = False
1372:             self._activity_generation += 1
1373:             try:
1374:                 # Automatic VAD is disabled — sending audio_stream_end here
1375:                 # closes the input stream and breaks subsequent turns.
1376:                 await session.send_realtime_input(activity_end=types.ActivityEnd())
1377:             except Exception as exc:
1378:                 logger.debug("Live activity_end failed: %s", exc)
1379:             self._set_state("thinking")
1380:             self._start_thinking_watchdog()
1381:         self._emit_status()
1382: 
1383:     async def toggle_activity(self) -> bool:
1384:         """HUD click-to-talk toggle mapped onto activity start/end."""
1385:         if not self.connected or self._private_mode:
1386:             return False
1387:         if self._activity_active:
1388:             await self.hold_activity("up")
1389:         else:
1390:             await self.hold_activity("down", auto_stop=True)
1391:         return self._activity_active
1392: 
1393:     # ── Playback / barge-in ────────────────────────────────────────────────────
1394: 
1395:     def _stop_output_stream(self) -> None:
1396:         stream = self._output_stream
1397:         if stream is not None and self._owns_output_stream:
1398:             try:
1399:                 stream.stop()
1400:             except Exception as exc:
1401:                 logger.warning("Live output stream stop failed: %s", exc)
1402:             try:
1403:                 stream.close()
1404:             except Exception as exc:
1405:                 logger.warning("Live output stream close failed: %s", exc)
1406:             self._output_stream = None
1407: 
1408:     def _ensure_output_stream(self) -> None:
1409:         if self._output_stream is not None or not self._owns_output_stream:
1410:             return
1411:         try:
1412:             import sounddevice as sd
1413: 
1414:             candidate_rates = []
1415:             for sample_rate in (24000, 48000):
1416:                 try:
1417:                     sd.check_output_settings(
1418:                         samplerate=sample_rate, channels=1, dtype="int16"
1419:                     )
1420:                     candidate_rates.append(sample_rate)
1421:                 except Exception as exc:
1422:                     logger.info(
1423:                         "Live output does not support %s Hz: %s", sample_rate, exc
1424:                     )
1425: 
1426:             try:
1427:                 output_device = sd.query_devices(kind="output")
1428:                 default_rate = int(float(output_device.get("default_samplerate") or 0))
1429:                 if default_rate and default_rate not in candidate_rates:
1430:                     sd.check_output_settings(
1431:                         samplerate=default_rate, channels=1, dtype="int16"
1432:                     )
1433:                     candidate_rates.append(default_rate)
1434:             except Exception as exc:
1435:                 logger.info("Live output default-rate probe failed: %s", exc)
1436: 
1437:             for sample_rate in candidate_rates:
1438:                 stream = None
1439:                 try:
1440:                     stream = sd.RawOutputStream(
1441:                         samplerate=sample_rate,
1442:                         channels=1,
1443:                         dtype="int16",
1444:                         blocksize=max(1, int(round(sample_rate * 0.04))),
1445:                         latency=0.1,
1446:                         callback=self._audio_output_callback,
1447:                     )
1448:                     stream.start()
1449:                     self._output_stream = stream
1450:                     self._output_sample_rate = sample_rate
1451:                     self._prebuffer_bytes = int(sample_rate * 0.08) * 2
1452:                     logger.info(
1453:                         "Live PCM output started at %s Hz", sample_rate
1454:                     )
1455:                     return
1456:                 except Exception as exc:
1457:                     logger.warning(
1458:                         "Live output stream failed at %s Hz: %s", sample_rate, exc
1459:                     )
1460:                     if stream is not None:
1461:                         try:
1462:                             stream.close()
1463:                         except Exception as close_exc:
1464:                             logger.warning(
1465:                                 "Failed Live output stream close after open error: %s",
1466:                                 close_exc,
1467:                             )
1468:             logger.warning("No supported Live PCM output sample rate was found")
1469:         except Exception as exc:
1470:             logger.warning("Live PCM output unavailable: %s", exc)
1471: 
1472:     def enqueue_audio(self, pcm: bytes) -> None:
1473:         if not pcm:
1474:             return
1475:         data = bytes(pcm)
1476:         if len(data) % 2:
1477:             data = data[:-1]
1478:         if not data:
1479:             return
1480:         with self._buf_lock:
1481:             generation = self._playback_generation
1482:             output_rate = self._output_sample_rate
1483:         if output_rate != 24000:
1484:             try:
1485:                 import numpy as np
1486: 
1487:                 samples = np.frombuffer(data, dtype=np.int16)
1488:                 if output_rate == 48000:
1489:                     resampled = np.empty(samples.size * 2, dtype=np.int16)
1490:                     resampled[::2] = samples
1491:                     if samples.size > 1:
1492:                         mids = (
1493:                             samples[:-1].astype(np.int32)
1494:                             + samples[1:].astype(np.int32)
1495:                         ) / 2.0
1496:                         resampled[1:-1:2] = np.rint(mids).astype(np.int16)
1497:                     resampled[-1] = samples[-1]
1498:                 else:
1499:                     output_count = max(
1500:                         1, int(round(samples.size * output_rate / 24000))
1501:                     )
1502:                     source_positions = np.arange(samples.size, dtype=np.float64)
1503:                     target_positions = (
1504:                         np.arange(output_count, dtype=np.float64) * 24000 / output_rate
1505:                     )
1506:                     resampled = np.interp(
1507:                         target_positions, source_positions, samples
1508:                     ).astype(np.int16)
1509:                 data = resampled.tobytes()
1510:             except Exception as exc:
1511:                 logger.warning("Live PCM resampling failed: %s", exc)
1512:                 return
1513:         with self._buf_lock:
1514:             if generation != self._playback_generation:
1515:                 return
1516:             if self._turn_audio_done:
1517:                 self._priming = True
1518:                 self._turn_audio_done = False
1519:             self._pcm_buf.extend(data)
1520: 
1521:     def flush_playback(self) -> float:
1522:         """Clear pending PCM under the buffer lock without touching the device stream."""
1523:         started = time.perf_counter()
1524:         with self._buf_lock:
1525:             self._playback_generation += 1
1526:             self._pcm_buf.clear()
1527:             self._priming = True
1528:             self._turn_audio_done = False
1529:             self._callback_active_audio = False
1530:         self._last_barge_ms = (time.perf_counter() - started) * 1000.0
1531:         return self._last_barge_ms
1532: 
1533:     def is_playing(self) -> bool:
1534:         with self._buf_lock:
1535:             return bool(self._pcm_buf) or self._callback_active_audio
1536: 
1537:     def _audio_output_callback(
1538:         self, outdata: Any, frames: int, time_info: Any, status: Any
1539:     ) -> None:
1540:         """Drain buffered PCM into sounddevice without blocking the audio callback."""
1541:         if status:
1542:             logger.warning("Live output callback status: %s", status)
1543:         needed = max(0, int(frames)) * 2
1544:         played = b""
1545:         try:
1546:             with self._buf_lock:
1547:                 if self._priming and (
1548:                     len(self._pcm_buf) >= self._prebuffer_bytes
1549:                     or self._turn_audio_done
1550:                 ):
1551:                     self._priming = False
1552:                 if self._priming:
1553:                     output = b"\x00" * needed
1554:                     self._callback_active_audio = False
1555:                 else:
1556:                     take = min(needed, len(self._pcm_buf))
1557:                     played = bytes(self._pcm_buf[:take])
1558:                     output = played + b"\x00" * (needed - take)
1559:                     del self._pcm_buf[:take]
1560:                     self._callback_active_audio = take > 0
1561:                 outdata[:needed] = output
1562:                 finished = (
1563:                     self._turn_audio_done
1564:                     and not self._pcm_buf
1565:                     and not self._callback_active_audio
1566:                 )
1567:             if played:
1568:                 self._emit_played_audio(played)
1569:             if finished:
1570:                 self._set_state("idle")
1571:                 self._emit_status()
1572:         except Exception as exc:
1573:             logger.warning("Live output callback failed: %s", exc, exc_info=True)
1574:             try:
1575:                 outdata[:] = b"\x00" * len(outdata)
1576:             except Exception as silence_exc:
1577:                 logger.warning(
1578:                     "Live output callback could not zero-fill: %s", silence_exc
1579:                 )
1580:             with self._buf_lock:
1581:                 self._callback_active_audio = False
1582:                 finished = self._turn_audio_done and not self._pcm_buf
1583:             if finished:
1584:                 self._set_state("idle")
1585:                 self._emit_status()
1586: 
1587:     def _emit_played_audio(self, pcm: bytes) -> None:
1588:         """Forward audio to the FFT tap at the rate it is actually played."""
1589:         try:
1590:             import numpy as np
1591: 
1592:             samples = np.frombuffer(pcm, dtype=np.int16)
1593:             if samples.size == 0:
1594:                 return
1595:             output_count = max(
1596:                 1, int(round(samples.size * 16000 / self._output_sample_rate))
1597:             )
1598:             positions = (
1599:                 np.arange(output_count, dtype=np.float64)
1600:                 * self._output_sample_rate
1601:                 / 16000
1602:             )
1603:             resampled = np.interp(
1604:                 positions,
1605:                 np.arange(samples.size, dtype=np.float64),
1606:                 samples.astype(np.float64),
1607:             ).astype(np.int16)
1608:             self._emit("on_audio_output", resampled.tobytes())
1609:         except Exception as exc:
1610:             logger.warning("Live playback audio tap failed: %s", exc)
1611: 
1612:     def _mark_output_turn_complete(self) -> None:
1613:         with self._buf_lock:
1614:             self._turn_audio_done = True
1615:             finished = not self._pcm_buf and not self._callback_active_audio
1616:         if finished:
1617:             self._set_state("idle")
1618:             self._emit_status()
1619: 
1620:     def _drain_mic_frames(self) -> None:
1621:         capture = self._get_audio_capture()
1622:         frame_queue = getattr(capture, "_frame_queue", None)
1623:         for target in (frame_queue, self._mic_frame_queue):
1624:             if target is None:
1625:                 continue
1626:             while True:
1627:                 try:
1628:                     target.get_nowait()
1629:                 except (queue.Empty, asyncio.QueueEmpty):
1630:                     break
1631: 
1632:     # ── Private mode + screen vision ───────────────────────────────────────────
1633: 
1634:     async def set_private_mode(self, enabled: bool) -> Dict[str, Any]:
1635:         """LOCAL mode: disconnect immediately and block every outbound frame."""
1636:         enabled = bool(enabled)
1637:         self._private_mode = enabled
1638:         self._vision_watch = False
1639:         self._vision_watch_enabled = False
1640:         self._last_sent_thumbnail = None
1641:         self._video_session_started_at = None
1642:         if self._vision_task and not self._vision_task.done():
1643:             self._vision_task.cancel()
1644:             self._vision_task = None
1645:         if enabled:
1646:             await self.stop()
1647:         elif self.config.enabled:
1648:             await self.start()
1649:         self._emit("on_vision_status", False)
1650:         self._emit_status()
1651:         return self._status()
1652: 
1653:     @staticmethod
1654:     def _capture_screen_jpeg() -> bytes:
1655:         """Backward compatibility: capture screen as JPEG only (for existing tests)."""
1656:         jpeg_bytes, _ = GeminiLiveSession._capture_screen_jpeg_and_thumbnail()
1657:         return jpeg_bytes
1658: 
1659:     @staticmethod
1660:     def _capture_screen_jpeg_and_thumbnail() -> Tuple[bytes, Any]:
1661:         """
1662:         Capture screen as JPEG and also return 64x36 grayscale NumPy thumbnail for diffing.
1663:         Returns: (jpeg_bytes, thumbnail_array)
1664:         """
1665:         import numpy as np
1666:         from PIL import ImageGrab
1667: 
1668:         image = ImageGrab.grab().convert("RGB")
1669:         try:
1670:             from nexus_tools.screen_probe import apply_privacy_masks
1671:             image = apply_privacy_masks(image)
1672:         except Exception:
1673:             pass
1674:         # Full JPEG for sending
1675:         image_full = image.copy()
1676:         image_full.thumbnail((1024, 1024))
1677:         buffer = io.BytesIO()
1678:         image_full.save(buffer, format="JPEG", quality=72)
1679:         jpeg_bytes = buffer.getvalue()
1680:         
1681:         # Thumbnail for diffing (64x36 grayscale)
1682:         thumb = image.copy()
1683:         thumb.thumbnail((64, 36))
1684:         thumb_gray = thumb.convert("L")  # grayscale
1685:         thumb_array = np.array(thumb_gray, dtype=np.float32)  # 0-255
1686:         return jpeg_bytes, thumb_array
1687: 
1688:     async def send_text_turn(self, text: str) -> bool:
1689:         if not text or self._session is None:
1690:             return False
1691:         try:
1692:             await self._session.send_client_content(
1693:                 turns={"role": "user", "parts": [{"text": json.loads(json.dumps(text))}]},
1694:                 turn_complete=True,
1695:             )
1696:             return True
1697:         except Exception as exc:
1698:             logger.warning("Live text turn failed: %s", exc)
1699:             return False
1700: 
1701:     def push_video_frame_threadsafe(self, jpeg_bytes: bytes) -> bool:
1702:         if not jpeg_bytes:
1703:             return False
1704:         loop = getattr(self, "_running_loop", None)
1705:         if loop is None or not loop.is_running():
1706:             return False
1707:         try:
1708:             asyncio.run_coroutine_threadsafe(self._push_video_frame(jpeg_bytes), loop)
1709:             return True
1710:         except Exception:
1711:             return False
1712: 
1713:     async def _push_video_frame(self, jpeg_bytes: bytes) -> None:
1714:         if self._session is not None:
1715:             await self._session.send_realtime_input(
1716:                 video=types.Blob(data=jpeg_bytes, mime_type="image/jpeg")
1717:             )
1718: 
1719:     async def send_screen_frame(self, *, watch: bool = False) -> bool:
1720:         """Send one fresh JPEG, or start/stop a 1 FPS watch stream."""
1721:         if watch:
1722:             return await self.set_vision_watch(True)
1723:         return await self._send_one_screen_frame()
1724: 
1725:     async def _send_one_screen_frame(self) -> bool:
1726:         # An EYE click is explicit opt-in; [live].vision_enabled only governs
1727:         # automatic vision on boot, never a deliberate user action.
1728:         if self._private_mode or self._session is None or types is None:
1729:             self._emit("on_vision_status", False)
1730:             return False
1731:         try:
1732:             jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
1733:             
1734:             # Track video session start for rollover (Part 4)
1735:             if self._video_session_started_at is None:
1736:                 self._video_session_started_at = time.monotonic()
1737:             
1738:             await self._session.send_realtime_input(
1739:                 video=types.Blob(data=jpeg, mime_type="image/jpeg")
1740:             )
1741:             self._last_sent_thumbnail = thumb
1742:             self._emit("on_vision_status", self._vision_watch_enabled)
1743:             return True
1744:         except Exception as exc:
1745:             logger.debug("Live screen frame failed: %s", exc)
1746:             return False
1747: 
1748:     async def set_vision_watch(self, enabled: bool) -> bool:
1749:         enabled = (
1750:             bool(enabled) and not self._private_mode and self._session is not None
1751:         )
1752:         # Vision watch enabled flag persists across rollover reconnects
1753:         self._vision_watch_enabled = enabled
1754:         self._vision_watch = enabled
1755:         if not enabled:
1756:             if self._vision_task and not self._vision_task.done():
1757:                 self._vision_task.cancel()
1758:             self._vision_task = None
1759:             self._last_sent_thumbnail = None
1760:             self._video_session_started_at = None
1761:             self._emit("on_vision_status", False)
1762:             return False
1763:         await self._send_one_screen_frame()
1764:         if self._vision_task is None or self._vision_task.done():
1765:             self._vision_task = asyncio.create_task(
1766:                 self._vision_watch_loop(), name="nexus-live-vision"
1767:             )
1768:         self._emit("on_vision_status", True)
1769:         return True
1770: 
1771:     async def _vision_watch_loop(self) -> None:
1772:         """
1773:         EYE frame diffing + seamless rollover (Upgrade #4).
1774:         
1775:         - Compute 64x36 grayscale thumbnail of each frame
1776:         - Compare mean absolute diff against last sent thumbnail
1777:         - Skip unchanged frames (threshold >= 1.8 on 0-255 scale)
1778:         - 15.0s max quiet-screen heartbeat
1779:         - Rollover at 110.0s: wait up to 5s for active speech/turn, then reconnect
1780:         """
1781:         import numpy as np
1782:         
1783:         DIFF_THRESHOLD = 1.8  # mean absolute diff on 0-255 scale
1784:         QUIET_HEARTBEAT = 15.0  # seconds
1785:         ROLLOVER_AT = 110.0  # seconds
1786:         ROLLOVER_GRACE = 5.0  # seconds
1787:         
1788:         last_sent_time = time.monotonic()
1789:         
1790:         try:
1791:             while self._vision_watch_enabled and self._session is not None and not self._private_mode:
1792:                 await asyncio.sleep(1.0)
1793:                 
1794:                 if self._session is None or self._private_mode:
1795:                     break
1796:                 
1797:                 # Check rollover
1798:                 if self._video_session_started_at is not None:
1799:                     elapsed = time.monotonic() - self._video_session_started_at
1800:                     if elapsed >= ROLLOVER_AT:
1801:                         # Rollover: wait up to 5s for active turn to finish
1802:                         grace_deadline = time.monotonic() + ROLLOVER_GRACE
1803:                         while time.monotonic() < grace_deadline:
1804:                             # Check if model is currently speaking/thinking
1805:                             if self._state in ("speaking", "thinking"):
1806:                                 await asyncio.sleep(0.2)
1807:                                 continue
1808:                             break
1809:                         # Reconnect transparently
1810:                         logger.info("EYE rollover: reconnecting Live session at %.1fs", elapsed)
1811:                         self._vision_watch = False  # Stop current loop
1812:                         try:
1813:                             # Keep _vision_watch_enabled = True
1814:                             # Reset video session timer
1815:                             self._video_session_started_at = None
1816:                             self._last_sent_thumbnail = None
1817:                             # Trigger reconnect with resumption handle
1818:                             await self._handle_disconnect(RuntimeError("EYE rollover reconnect"))
1819:                             self._vision_watch_enabled = True
1820:                             await self.start()
1821:                             if self._session is not None:
1822:                                 # Restart vision watch
1823:                                 self._vision_watch = True
1824:                                 await self._send_one_screen_frame()
1825:                                 last_sent_time = time.monotonic()
1826:                                 continue
1827:                         except Exception as e:
1828:                             logger.error("EYE rollover reconnect failed: %s", e)
1829:                         break
1830:                 
1831:                 # Capture frame and thumbnail
1832:                 try:
1833:                     jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
1834:                 except Exception as e:
1835:                     logger.debug("Screen capture failed in watch loop: %s", e)
1836:                     continue
1837:                 
1838:                 # Frame diffing: compare mean absolute diff
1839:                 send_frame = True
1840:                 if self._last_sent_thumbnail is not None:
1841:                     # Ensure same shape
1842:                     if thumb.shape == self._last_sent_thumbnail.shape:
1843:                         diff = np.mean(np.abs(thumb.astype(np.float32) - self._last_sent_thumbnail.astype(np.float32)))
1844:                         if diff < DIFF_THRESHOLD:
1845:                             send_frame = False
1846:                 
1847:                 # Quiet heartbeat: force send every 15s even if unchanged
1848:                 if not send_frame:
1849:                     if time.monotonic() - last_sent_time >= QUIET_HEARTBEAT:
1850:                         send_frame = True
1851:                 
1852:                 if send_frame:
1853:                     try:
1854:                         await self._session.send_realtime_input(
1855:                             video=types.Blob(data=jpeg, mime_type="image/jpeg")
1856:                         )
1857:                         self._last_sent_thumbnail = thumb
1858:                         last_sent_time = time.monotonic()
1859:                     except Exception as e:
1860:                         logger.debug("Live vision send failed: %s", e)
1861:                         # Session might be dead; loop will exit
1862:                         break
1863:                         
1864:         except asyncio.CancelledError:
1865:             raise
1866:         except Exception as e:
1867:             logger.error("Vision watch loop error: %s", e)
1868: 
1869:     # ── Diagnostics (used by selftest / tests) ─────────────────────────────────
1870: 
1871:     def setup_frame(self) -> Dict[str, Any]:
1872:         """Serialized setup frame with all None fields removed."""
1873:         config = build_live_connect_config(self.config)
1874:         return config.model_dump(exclude_none=True) if hasattr(config, "model_dump") else {}
````

## File: nexus_brain/llm_router.py
````python
   1: """
   2: NEXUS AI v4.0 — Local-first LLM router with Ollama (primary) and Groq (optional fallback).
   3: 
   4: Routing hierarchy:
   5:   1. Ollama (local, unlimited, free) — primary for all roles
   6:   2. Groq (cloud, rate-limited) — optional fallback if API key provided
   7: 
   8: Fallback chain: ollama → groq (circuit-breaker protected).
   9: """
  10: 
  11: import asyncio
  12: import json
  13: import logging
  14: import os
  15: import time
  16: from pathlib import Path
  17: from dataclasses import dataclass
  18: from enum import Enum
  19: from typing import Optional, AsyncIterator, List, Dict, Any, Literal, Type, TypeVar
  20: 
  21: from nexus_config.settings import APP_ROOT, get_settings
  22: from nexus_config.audit_logger import get_audit_logger
  23: 
  24: try:
  25:     from pydantic import BaseModel, ValidationError
  26:     PYDANTIC_AVAILABLE = True
  27: except ImportError:
  28:     PYDANTIC_AVAILABLE = False
  29:     BaseModel = object
  30:     ValidationError = Exception
  31: 
  32: 
  33: logger = logging.getLogger("nexus.llm_router")
  34: 
  35: 
  36: @dataclass
  37: class ModelSlot:
  38:     name: str
  39:     provider: str
  40:     model: str
  41:     env_var: str = ""
  42:     max_input_tokens: int = 100_000
  43:     supports_vision: bool = False
  44:     max_concurrent: int = 2
  45:     roles: tuple[str, ...] = ("default",)
  46:     base_url: str = ""
  47:     safety_net: bool = False
  48: 
  49: 
  50: # Type variable for structured output
  51: T = TypeVar('T', bound=BaseModel)
  52: 
  53: 
  54: # ─── Circuit Breaker States ───────────────────────────────────────────────────
  55: 
  56: class CircuitState(Enum):
  57:     CLOSED = "closed"      # Normal operation — requests are sent
  58:     OPEN = "open"          # Failing — requests are blocked
  59:     HALF_OPEN = "half_open"  # Testing if provider recovered
  60: 
  61: 
  62: @dataclass
  63: class CircuitBreaker:
  64:     """Per-provider circuit breaker state."""
  65:     provider: str
  66:     failure_count: int = 0
  67:     state: CircuitState = CircuitState.CLOSED
  68:     last_failure_time: float = 0.0
  69:     open_time: float = 0.0
  70: 
  71: 
  72: # ─── LLM Role Enum ───────────────────────────────────────────────────────────
  73: 
  74: LLMRole = Literal["planner", "automation", "voice"]
  75: 
  76: 
  77: # ─── LLM Response Types ───────────────────────────────────────────────────────
  78: 
  79: @dataclass
  80: class LLMResponse:
  81:     """Structured response from an LLM call."""
  82:     content: str
  83:     provider: str                             # "ollama" | "groq"
  84:     model: str                                # Model name used
  85:     role: str = "planner"                     # Role used: "planner" | "automation" | "voice"
  86:     input_tokens: int = 0
  87:     output_tokens: int = 0
  88:     duration_ms: float = 0.0
  89:     cost_usd: float = 0.0                     # Always 0 for Ollama
  90:     success: bool = True
  91:     error: Optional[str] = None
  92:     streamed: bool = False
  93:     parsed: Optional[Any] = None              # Parsed structured output (if applicable)
  94: 
  95:     def to_dict(self) -> Dict[str, Any]:
  96:         """Convert to dictionary for serialization."""
  97:         return {
  98:             "content": self.content,
  99:             "provider": self.provider,
 100:             "model": self.model,
 101:             "role": self.role,
 102:             "input_tokens": self.input_tokens,
 103:             "output_tokens": self.output_tokens,
 104:             "duration_ms": self.duration_ms,
 105:             "cost_usd": self.cost_usd,
 106:             "success": self.success,
 107:             "error": self.error,
 108:             "streamed": self.streamed,
 109:             "parsed": self.parsed,
 110:         }
 111: 
 112: 
 113: # ─── Rate Limiter Token Bucket ────────────────────────────────────────────────
 114: 
 115: class TokenBucket:
 116:     """
 117:     Simple token bucket rate limiter.
 118: 
 119:     Refills at rate tokens/second up to capacity.
 120:     """
 121: 
 122:     def __init__(self, rate: float, capacity: int):
 123:         self._rate = rate
 124:         self._capacity = capacity
 125:         self._tokens = float(capacity)
 126:         self._last_refill = time.monotonic()
 127:         self._lock = asyncio.Lock()
 128: 
 129:     async def acquire(self, tokens: int = 1, timeout: float = 10.0) -> bool:
 130:         start = time.monotonic()
 131:         async with self._lock:
 132:             while time.monotonic() - start < timeout:
 133:                 self._refill()
 134:                 if self._tokens >= tokens:
 135:                     self._tokens -= tokens
 136:                     return True
 137:                 await asyncio.sleep(0.05)
 138:             return False
 139: 
 140:     def _refill(self) -> None:
 141:         elapsed = time.monotonic() - self._last_refill
 142:         self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
 143:         self._last_refill = time.monotonic()
 144: 
 145: 
 146: # ─── Main LLM Router ──────────────────────────────────────────────────────────
 147: 
 148: class LLMRouter:
 149:     """
 150:     Local-first LLM router with Ollama (primary) and Groq (optional fallback).
 151: 
 152:     Usage:
 153:         router = get_llm_router()
 154: 
 155:         # Auto-select model by role (uses Ollama models)
 156:         response = await router.generate(messages, role="planner")
 157: 
 158:         # Force a specific model
 159:         response = await router.generate(messages, model="llama3.2:3b-instruct-q4_K_M")
 160: 
 161:         # Streaming
 162:         async for chunk in router.stream(messages, role="voice"):
 163:             print(chunk)
 164:     """
 165: 
 166:     def __init__(self):
 167:         self._settings = get_settings()
 168:         self._audit_logger = get_audit_logger()
 169:         import httpx
 170:         self._hydra_client = httpx.AsyncClient(timeout=httpx.Timeout(90.0))
 171:         self._slot_semaphores: Dict[str, asyncio.Semaphore] = {}
 172:         self._slot_cooldowns: Dict[str, float] = {}
 173:         self._slot_health: Dict[str, str] = {}
 174:         self._model_slots: List[ModelSlot] = [
 175:             # 1. NVIDIA NIM
 176:             ModelSlot("nvidia_nemotron_ultra", "nvidia", "nvidia/nemotron-3-ultra-550b-a55b", "NVIDIA_API_KEY", 200_000, False, 2, ("planner", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
 177:             ModelSlot("nvidia_nemotron_vl", "nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b", "NVIDIA_API_KEY", 120_000, True, 2, ("vision", "planner"), "https://integrate.api.nvidia.com/v1/chat/completions"),
 178:             ModelSlot("nvidia_deepseek_v4_flash", "nvidia", "deepseek-ai/deepseek-v4.1-flash", "NVIDIA_API_KEY", 120_000, True, 3, ("vision", "planner", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
 179:             ModelSlot("nvidia_nemotron_lightning", "nvidia", "nvidia/nemotron-3.5-lightning-30b-a3b", "NVIDIA_API_KEY", 120_000, False, 3, ("executor", "decider", "default"), "https://integrate.api.nvidia.com/v1/chat/completions"),
 180:             # 2. Google AI Studio (supports comma-separated GEMINI_API_KEY rotation)
 181:             ModelSlot("gemini_3_8_flash", "google", "gemini-3.8-flash", "GEMINI_API_KEY", 500_000, True, 3, ("planner", "vision", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
 182:             ModelSlot("gemini_3_6_flash", "google", "gemini-3.6-flash", "GEMINI_API_KEY", 500_000, True, 3, ("planner", "vision", "executor", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
 183:             ModelSlot("gemini_3_5_flash_lite", "google", "gemini-3.5-flash-lite", "GEMINI_API_KEY", 500_000, True, 4, ("executor", "decider", "vision", "default"), "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
 184:             # 3. Z.ai
 185:             ModelSlot("zai_glm_4_7_flash", "zai", "glm-4.7-flash", "ZAI_API_KEY", 180_000, False, 2, ("planner", "executor", "default"), "https://api.z.ai/api/paas/v4/chat/completions"),
 186:             ModelSlot("zai_glm_4_5_flash", "zai", "glm-4.5-flash", "ZAI_API_KEY", 100_000, False, 2, ("executor", "decider", "default"), "https://api.z.ai/api/paas/v4/chat/completions"),
 187:             ModelSlot("zai_glm_4_6v_flash", "zai", "glm-4.6v-flash", "ZAI_API_KEY", 100_000, True, 2, ("vision",), "https://api.z.ai/api/paas/v4/chat/completions"),
 188:             # 4. Groq (strictly 5K token cap)
 189:             ModelSlot("groq_gpt_oss_120b", "groq", "openai/gpt-oss-120b", "GROQ_API_KEY", 5_000, False, 2, ("executor", "default"), "https://api.groq.com/openai/v1/chat/completions"),
 190:             ModelSlot("groq_qwen3_8_27b", "groq", "qwen/qwen3.8-27b", "GROQ_API_KEY", 5_000, False, 2, ("executor", "decider", "default"), "https://api.groq.com/openai/v1/chat/completions"),
 191:             ModelSlot("groq_gpt_oss_20b", "groq", "openai/gpt-oss-20b", "GROQ_API_KEY", 5_000, False, 2, ("decider", "executor"), "https://api.groq.com/openai/v1/chat/completions"),
 192:             # 5. Cloudflare Workers AI
 193:             ModelSlot("cloudflare_gpt_oss_20b", "cloudflare", "@cf/openai/gpt-oss-20b", "CLOUDFLARE_API_TOKEN", 28_000, False, 2, ("executor", "decider", "default"), "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"),
 194:             # 6. SambaNova
 195:             ModelSlot("sambanova_gpt_oss_120b", "sambanova", "gpt-oss-120b", "SAMBANOVA_API_KEY", 60_000, False, 2, ("executor", "default"), "https://api.sambanova.ai/v1/chat/completions"),
 196:             ModelSlot("sambanova_llama_70b", "sambanova", "Meta-Llama-3.3-70B-Instruct", "SAMBANOVA_API_KEY", 60_000, False, 2, ("executor", "default"), "https://api.sambanova.ai/v1/chat/completions"),
 197:             # 7. Protected Safety Net (strictly last)
 198:             ModelSlot("openrouter", "openrouter", "openrouter/free", "OPENROUTER_API_KEY", 100_000, True, 2, ("default", "planner", "executor", "decider", "vision"), "https://openrouter.ai/api/v1/chat/completions", True),
 199:             ModelSlot("kilo", "kilo", "kilo-auto/free", "", 100_000, False, 2, ("default", "planner", "executor", "decider"), "https://api.kilo.ai/api/gateway/chat/completions", True),
 200:             ModelSlot("cohere", "cohere", "command-a-03-2025", "COHERE_API_KEY", 60_000, False, 1, ("default", "planner", "executor"), "https://api.cohere.com/compatibility/v1/chat/completions", True),
 201:             ModelSlot("ollama", "ollama", "ollama", "OLLAMA_BASE_URL", 200_000, True, 2, ("default", "planner", "executor", "decider", "vision"), "", True),
 202:         ]
 203:         for slot in self._model_slots:
 204:             self._slot_semaphores[slot.name] = asyncio.Semaphore(slot.max_concurrent)
 205: 
 206:         # Circuit breakers per provider
 207:         self._circuit_breakers: Dict[str, CircuitBreaker] = {}
 208:         self._cb_lock = asyncio.Lock()
 209: 
 210:         # Rate limiter for Groq only (Ollama has no rate limits)
 211:         self._groq_rate_limiter = TokenBucket(
 212:             rate=self._settings.GROQ_REQUESTS_PER_MINUTE / 60.0,
 213:             capacity=max(1, self._settings.GROQ_REQUESTS_PER_MINUTE // 2),
 214:         )
 215: 
 216:         # HTTP clients (lazy-initialized)
 217:         self._groq_client = None
 218:         self._ollama_client = None
 219:         self._ollama_down_until: float = 0.0
 220:         self._ollama_check_cache: Optional[tuple] = None  # (timestamp, reachable)
 221: 
 222:         # Role → Cloud Groq model mapping (default when online)
 223:         self._cloud_role_models: Dict[str, str] = {
 224:             "planner": self._settings.PLANNER_MODEL,
 225:             "automation": self._settings.AUTOMATION_MODEL,
 226:             "voice": self._settings.VOICE_MODEL,
 227:         }
 228: 
 229:         # Role → Ollama model mapping (offline-only fallback)
 230:         self._role_models: Dict[str, str] = {
 231:             "planner": self._settings.OLLAMA_MODEL,
 232:             "automation": self._settings.OLLAMA_MODEL,
 233:             "voice": self._settings.OLLAMA_INTENT_MODEL,
 234:         }
 235: 
 236:         # Cloud-first fallback order: Groq cloud models first; local Ollama ONLY when offline
 237:         self._fallback_order = [
 238:             self._settings.PLANNER_MODEL,      # Default >27B cloud model (openai/gpt-oss-120b)
 239:             self._settings.AUTOMATION_MODEL,
 240:             self._settings.VOICE_MODEL,
 241:             "qwen/qwen3.8-27b",
 242:             "openai/gpt-oss-20b",
 243:             self._settings.OLLAMA_MODEL,       # Offline fallback only
 244:             self._settings.OLLAMA_INTENT_MODEL,
 245:         ]
 246:         self._online_check_cache: Optional[tuple] = None  # (timestamp, online)
 247: 
 248:     def _get_cb(self, model: str) -> CircuitBreaker:
 249:         """Get or create circuit breaker for a model."""
 250:         if model not in self._circuit_breakers:
 251:             self._circuit_breakers[model] = CircuitBreaker(provider=model)
 252:         return self._circuit_breakers[model]
 253: 
 254:     async def _is_circuit_open(self, model: str) -> bool:
 255:         """Check if a model is circuit-broken and attempt half-open recovery."""
 256:         async with self._cb_lock:
 257:             cb = self._get_cb(model)
 258:             if cb.state == CircuitState.OPEN:
 259:                 elapsed = time.monotonic() - cb.open_time
 260:                 if elapsed > self._settings.CIRCUIT_BREAKER_RESET_SECONDS:
 261:                     cb.state = CircuitState.HALF_OPEN
 262:                     logger.info("Circuit breaker %s -> HALF_OPEN after %.0fs", model, elapsed)
 263:                     return False
 264:                 return True
 265:             return False
 266: 
 267:     async def _record_failure(self, model: str) -> None:
 268:         async with self._cb_lock:
 269:             cb = self._get_cb(model)
 270:             cb.failure_count += 1
 271:             cb.last_failure_time = time.monotonic()
 272:             if cb.failure_count >= self._settings.CIRCUIT_BREAKER_FAILURES:
 273:                 cb.state = CircuitState.OPEN
 274:                 cb.open_time = time.monotonic()
 275:                 logger.warning("Circuit breaker %s -> OPEN (%d failures)", model, cb.failure_count)
 276: 
 277:     async def _record_success(self, model: str) -> None:
 278:         async with self._cb_lock:
 279:             cb = self._get_cb(model)
 280:             if cb.state == CircuitState.HALF_OPEN:
 281:                 logger.info("Circuit breaker %s -> CLOSED (recovered)", model)
 282:             cb.state = CircuitState.CLOSED
 283:             cb.failure_count = 0
 284: 
 285:     # ── Model Selection ──────────────────────────────────────────────────────
 286: 
 287:     def _is_online_fast(self, timeout: float = 0.5) -> bool:
 288:         """Check internet connectivity quickly (TCP to api.groq.com:443) with 15s TTL cache."""
 289:         if not getattr(self._settings, "GROQ_API_KEY", None):
 290:             return False
 291:         now = time.monotonic()
 292:         if self._online_check_cache and (now - self._online_check_cache[0]) < 15.0:
 293:             return bool(self._online_check_cache[1])
 294:         import socket
 295:         online = False
 296:         try:
 297:             with socket.create_connection(("api.groq.com", 443), timeout=timeout):
 298:                 online = True
 299:         except OSError:
 300:             online = False
 301:         self._online_check_cache = (now, online)
 302:         return online
 303: 
 304:     def _get_runtime_routing_spec(self) -> tuple[str, List[str]]:
 305:         """Read routing_policy and normalized fallback_order from nexus.toml."""
 306:         default_order = ["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"]
 307:         try:
 308:             from nexus_config.runtime_spec import load_runtime_spec
 309: 
 310:             intel = load_runtime_spec().intelligence
 311:             policy = str(getattr(intel, "routing_policy", "auto") or "auto").strip().lower()
 312:             raw_order = getattr(intel, "fallback_order", None) or default_order
 313:             norm = []
 314:             for p in raw_order:
 315:                 tok = str(p).strip().lower()
 316:                 if tok == "nvidia":
 317:                     tok = "nvidia_nim"
 318:                 if tok and tok not in norm:
 319:                     norm.append(tok)
 320:             return policy, norm or default_order
 321:         except Exception:
 322:             return "auto", default_order
 323: 
 324:     def _ordered_cloud_models(self, role: Optional[str] = None) -> List[str]:
 325:         primary = (
 326:             self._cloud_role_models[role]
 327:             if (role and role in self._cloud_role_models)
 328:             else self._settings.PLANNER_MODEL
 329:         )
 330:         order = [primary]
 331:         for m in self._fallback_order:
 332:             if self._is_groq_model(m) and m not in order:
 333:                 order.append(m)
 334:         return order
 335: 
 336:     def _ordered_local_models(self, role: Optional[str] = None) -> List[str]:
 337:         local_primary = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
 338:         order = [local_primary]
 339:         for m in (self._settings.OLLAMA_MODEL, self._settings.OLLAMA_INTENT_MODEL):
 340:             if m and m not in order:
 341:                 order.append(m)
 342:         return order
 343: 
 344:     def _resolve_model(self, role: Optional[str] = None, model: Optional[str] = None) -> str:
 345:         """
 346:         Resolve primary model honoring nexus.toml `routing_policy` and `fallback_order`.
 347:         """
 348:         if model:
 349:             return model
 350:         policy, fallback_order = self._get_runtime_routing_spec()
 351:         if policy == "local_only":
 352:             return self._ordered_local_models(role)[0]
 353:         if policy == "balanced" and role == "voice" and "ollama" in fallback_order:
 354:             return self._ordered_local_models(role)[0]
 355:         if policy in ("cloud_first", "auto", "balanced") and "groq" in fallback_order and self._is_online_fast():
 356:             return self._ordered_cloud_models(role)[0]
 357:         return self._ordered_local_models(role)[0]
 358: 
 359:     def _get_model_order(self, role: Optional[str] = None) -> List[str]:
 360:         """
 361:         Return models in priority order honoring nexus.toml `routing_policy` & `fallback_order`.
 362:         """
 363:         policy, fallback_order = self._get_runtime_routing_spec()
 364:         if policy == "local_only":
 365:             return self._ordered_local_models(role) if "ollama" in fallback_order else self._get_lane_local_models(role)
 366: 
 367:         online = self._is_online_fast()
 368:         has_groq = "groq" in fallback_order
 369: 
 370:         if policy == "balanced" and role == "voice":
 371:             if "ollama" in fallback_order and self._is_ollama_reachable_fast():
 372:                 return self._ordered_local_models(role)
 373:             if online and has_groq:
 374:                 return self._ordered_cloud_models(role)
 375:             return self._ordered_local_models(role)
 376: 
 377:         if policy in ("cloud_first", "auto", "balanced") and online and has_groq:
 378:             return self._ordered_cloud_models(role)
 379: 
 380:         return self._ordered_local_models(role)
 381: 
 382:     def _is_ollama_reachable_fast(self, timeout: float = 0.4) -> bool:
 383:         """Quickly probe Ollama /api/tags with short TTL caching."""
 384:         now = time.monotonic()
 385:         if now < self._ollama_down_until:
 386:             return False
 387:         if self._ollama_check_cache and (now - self._ollama_check_cache[0]) < 30.0:
 388:             return bool(self._ollama_check_cache[1])
 389:         import urllib.request
 390:         base_url = getattr(self._settings, "OLLAMA_BASE_URL", "http://localhost:11434")
 391:         reachable = False
 392:         try:
 393:             with urllib.request.urlopen(f"{base_url}/api/tags", timeout=timeout) as resp:
 394:                 reachable = (resp.status == 200)
 395:         except Exception:
 396:             reachable = False
 397:         self._ollama_check_cache = (now, reachable)
 398:         if not reachable:
 399:             self._ollama_down_until = now + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
 400:         return reachable
 401: 
 402:     def get_active_model_info(self, role: str = "planner") -> Dict[str, Any]:
 403:         """Return which model and provider will handle requests right now."""
 404:         groq_ok = bool(getattr(self._settings, "GROQ_API_KEY", None))
 405:         online_ok = self._is_online_fast() if groq_ok else False
 406:         cloud_model = self._cloud_role_models.get(role or "planner", getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b"))
 407:         local_model = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
 408:         if online_ok and groq_ok:
 409:             return {
 410:                 "active_model": cloud_model,
 411:                 "active_provider": "groq",
 412:                 "local_model": local_model,
 413:                 "cloud_model": cloud_model,
 414:                 "online": True,
 415:                 "ollama_reachable": False,
 416:                 "groq_configured": True,
 417:             }
 418:         ollama_ok = self._is_ollama_reachable_fast()
 419:         return {
 420:             "active_model": local_model,
 421:             "active_provider": "ollama",
 422:             "local_model": local_model,
 423:             "cloud_model": cloud_model,
 424:             "online": False,
 425:             "ollama_reachable": ollama_ok,
 426:             "groq_configured": groq_ok,
 427:         }
 428: 
 429:     def _is_groq_model(self, model: str) -> bool:
 430:         """Check if a model name is a Groq model."""
 431:         groq_models = {
 432:             self._settings.PLANNER_MODEL,
 433:             self._settings.AUTOMATION_MODEL,
 434:             self._settings.VOICE_MODEL,
 435:             "openai/gpt-oss-120b",
 436:             "openai/gpt-oss-20b",
 437:             "llama-3.1-8b-instant",
 438:             "llama-3.3-70b-versatile",
 439:         }
 440:         return model in groq_models or model.startswith(("qwen/", "openai/", "llama-", "mixtral-", "gemma2-"))
 441: 
 442:     def get_pool_status(self) -> Dict[str, Any]:
 443:         """Return live Hydra slot health for HUD and diagnostics."""
 444:         keys = self._load_extra_cloud_keys()
 445:         now = time.monotonic()
 446:         slots: Dict[str, Dict[str, Any]] = {}
 447:         ready = 0
 448:         for slot in self._model_slots:
 449:             configured = not slot.env_var or bool(keys.get(slot.env_var))
 450:             cooldown_keys = [slot.name] + [k for k in self._slot_cooldowns if k.startswith(f"{slot.name}:key")]
 451:             cooldown_values = [max(0.0, self._slot_cooldowns[k] - now) for k in cooldown_keys]
 452:             cooldown = min(cooldown_values) if cooldown_values else 0.0
 453:             if cooldown > 0:
 454:                 state = "cooldown"
 455:             elif not configured and slot.name != "ollama":
 456:                 state = "unconfigured"
 457:             else:
 458:                 state = "ready"
 459:                 ready += 1
 460:             slots[slot.name] = {
 461:                 "status": state,
 462:                 "remaining_cooldown_s": round(cooldown, 1),
 463:                 "model": slot.model,
 464:                 "max_input_tokens": slot.max_input_tokens,
 465:             }
 466:         return {"ready": ready, "slots": slots}
 467: 
 468:     def _cooldown_slot(self, slot_name: str, seconds: float) -> None:
 469:         self._slot_cooldowns[slot_name] = time.monotonic() + max(0.0, seconds)
 470: 
 471:     @staticmethod
 472:     def _estimate_messages_tokens(messages: List[Dict[str, Any]]) -> int:
 473:         chars = 0
 474:         for m in messages:
 475:             c = m.get("content", "")
 476:             if isinstance(c, str):
 477:                 chars += len(c)
 478:             elif isinstance(c, list):
 479:                 for part in c:
 480:                     if isinstance(part, dict) and part.get("type") == "text":
 481:                         chars += len(str(part.get("text", "")))
 482:                     elif isinstance(part, dict) and part.get("type") == "image_url":
 483:                         chars += 1200
 484:         return max(1, chars // 4)
 485: 
 486:     @staticmethod
 487:     def _messages_require_vision(messages: List[Dict[str, Any]]) -> bool:
 488:         for m in messages:
 489:             c = m.get("content")
 490:             if isinstance(c, list):
 491:                 for part in c:
 492:                     if isinstance(part, dict) and part.get("type") in ("image_url", "image"):
 493:                         return True
 494:         return False
 495: 
 496:     @staticmethod
 497:     def _iter_slot_keys(slot: ModelSlot, keys: Dict[str, str]) -> List[tuple[str, str]]:
 498:         """Return list of (cooldown_key, api_key) for a slot (supports comma-separated keys)."""
 499:         if not slot.env_var:
 500:             return [(slot.name, "")]
 501:         raw = str(keys.get(slot.env_var) or "").strip()
 502:         if not raw:
 503:             return []
 504:         if slot.provider == "cloudflare" and not str(keys.get("CLOUDFLARE_ACCOUNT_ID") or "").strip():
 505:             return []
 506:         parts = [p.strip() for p in raw.split(",") if p.strip()]
 507:         if len(parts) <= 1:
 508:             return [(slot.name, parts[0])]
 509:         return [(f"{slot.name}:key{i}", k) for i, k in enumerate(parts)]
 510: 
 511:     def _select_hydra_candidates(
 512:         self,
 513:         role: str,
 514:         messages: List[Dict[str, Any]],
 515:         *,
 516:         keys: Optional[Dict[str, str]] = None,
 517:     ) -> List[tuple[ModelSlot, str, str, str]]:
 518:         """
 519:         Return ordered [(slot, cooldown_key, api_key, endpoint_url)] for the requested role.
 520:         Safety-net slots are ALWAYS sorted strictly last.
 521:         """
 522:         norm_role = (role or "default").strip().lower()
 523:         if norm_role not in ("default", "planner", "executor", "decider", "vision"):
 524:             norm_role = "default"
 525:         keys_map = keys if keys is not None else self._load_extra_cloud_keys()
 526:         est_tokens = self._estimate_messages_tokens(messages)
 527:         needs_vision = self._messages_require_vision(messages)
 528:         now = time.monotonic()
 529: 
 530:         _ROLE_PROVIDER_PRIORITY = {
 531:             "planner": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
 532:             "executor": ("groq", "nvidia", "zai", "cloudflare", "sambanova", "google"),
 533:             "decider": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
 534:             "vision": ("google", "nvidia", "zai"),
 535:             "default": ("nvidia", "google", "zai", "groq", "cloudflare", "sambanova"),
 536:         }
 537:         prov_order = _ROLE_PROVIDER_PRIORITY.get(norm_role, _ROLE_PROVIDER_PRIORITY["default"])
 538: 
 539:         primaries: List[tuple[int, int, ModelSlot, str, str, str]] = []
 540:         safety_nets: List[tuple[int, int, ModelSlot, str, str, str]] = []
 541: 
 542:         for idx, slot in enumerate(self._model_slots):
 543:             if slot.provider == "ollama":
 544:                 continue
 545:             if norm_role != "default" and norm_role not in slot.roles:
 546:                 continue
 547:             if needs_vision and not slot.supports_vision:
 548:                 continue
 549:             if est_tokens > slot.max_input_tokens:
 550:                 continue
 551: 
 552:             slot_keys = self._iter_slot_keys(slot, keys_map)
 553:             if not slot_keys:
 554:                 continue
 555: 
 556:             url = slot.base_url
 557:             if slot.provider == "cloudflare":
 558:                 acct = str(keys_map.get("CLOUDFLARE_ACCOUNT_ID") or "").strip()
 559:                 url = url.replace("{account_id}", acct)
 560: 
 561:             prov_rank = prov_order.index(slot.provider) if slot.provider in prov_order else 99
 562:             for cd_key, api_key in slot_keys:
 563:                 if self._slot_cooldowns.get(cd_key, 0.0) > now:
 564:                     continue
 565:                 entry = (prov_rank, idx, slot, cd_key, api_key, url)
 566:                 if slot.safety_net:
 567:                     safety_nets.append(entry)
 568:                 else:
 569:                     primaries.append(entry)
 570: 
 571:         primaries.sort(key=lambda t: (t[0], t[1]))
 572:         safety_nets.sort(key=lambda t: t[1])
 573:         ordered = primaries + safety_nets
 574:         return [(s, cd, ak, u) for _, _, s, cd, ak, u in ordered]
 575: 
 576:     def _apply_hydra_cooldown(
 577:         self,
 578:         cooldown_key: str,
 579:         status_code: int,
 580:         headers: Any = None,
 581:         body_text: str = "",
 582:     ) -> None:
 583:         """Apply provider/key cooldowns for 429, 401/402/403/404, 5xx, and rate-limit headers."""
 584:         hdrs = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
 585:         low_body = (body_text or "").lower()
 586:         if status_code == 429:
 587:             retry_after = hdrs.get("retry-after")
 588:             if retry_after and retry_after.replace(".", "", 1).isdigit():
 589:                 secs = max(5.0, float(retry_after))
 590:             elif any(tok in low_body for tok in ("daily", "per day", "rpd", "day limit", "quota exceeded")):
 591:                 secs = 1800.0
 592:             else:
 593:                 secs = 65.0
 594:             self._cooldown_slot(cooldown_key, secs)
 595:         elif status_code in (401, 402, 403, 404):
 596:             self._cooldown_slot(cooldown_key, 21600.0)
 597:         elif status_code >= 500:
 598:             self._cooldown_slot(cooldown_key, 30.0)
 599: 
 600:     def _check_proactive_rate_limit_headers(self, cooldown_key: str, headers: Any) -> None:
 601:         if not headers:
 602:             return
 603:         hdrs = {str(k).lower(): str(v) for k, v in headers.items()}
 604:         rem_req = hdrs.get("x-ratelimit-remaining-requests")
 605:         rem_tok = hdrs.get("x-ratelimit-remaining-tokens")
 606:         if rem_req == "0" or rem_tok == "0":
 607:             self._cooldown_slot(cooldown_key, 65.0)
 608: 
 609:     async def hydra_generate(
 610:         self,
 611:         messages: List[Dict[str, Any]],
 612:         *,
 613:         role: Literal["default", "planner", "executor", "decider", "vision"] = "default",
 614:         temperature: float = 0.1,
 615:         max_tokens: int = 2048,
 616:     ) -> LLMResponse:
 617:         """Role-aware non-streaming generation across Hydra slots with multi-key rotation."""
 618:         t0 = time.perf_counter()
 619:         candidates = self._select_hydra_candidates(role, messages)
 620:         last_error = "No configured Hydra slots available"
 621:         try:
 622:             messages = self._check_and_prepare_cloud_payload(
 623:                 candidates[0][0].provider if candidates else "hydra",
 624:                 messages,
 625:                 base_url=candidates[0][3] if candidates else "",
 626:             )
 627:         except PermissionError as exc:
 628:             return LLMResponse(
 629:                 content="", provider="privacy_gate", model="none", role=role,
 630:                 success=False, error=str(exc), duration_ms=(time.perf_counter() - t0) * 1000,
 631:             )
 632: 
 633:         for slot, cd_key, api_key, url in candidates:
 634:             sem = self._slot_semaphores.setdefault(slot.name, asyncio.Semaphore(slot.max_concurrent))
 635:             headers = {"Content-Type": "application/json"}
 636:             if api_key:
 637:                 headers["Authorization"] = f"Bearer {api_key}"
 638:             payload = {
 639:                 "model": slot.model,
 640:                 "messages": messages,
 641:                 "temperature": temperature,
 642:                 "max_tokens": max_tokens,
 643:                 "stream": False,
 644:             }
 645:             try:
 646:                 async with sem:
 647:                     resp = await self._hydra_client.post(url, headers=headers, json=payload)
 648:                 if resp.status_code >= 400:
 649:                     last_error = f"{slot.name} HTTP {resp.status_code}: {resp.text[:200]}"
 650:                     self._apply_hydra_cooldown(cd_key, resp.status_code, resp.headers, resp.text)
 651:                     continue
 652:                 self._check_proactive_rate_limit_headers(cd_key, resp.headers)
 653:                 data = resp.json()
 654:                 choice = (data.get("choices") or [{}])[0]
 655:                 content = str((choice.get("message") or {}).get("content") or "")
 656:                 usage = data.get("usage") or {}
 657:                 return LLMResponse(
 658:                     content=content,
 659:                     provider=slot.provider,
 660:                     model=slot.model,
 661:                     role=role,
 662:                     input_tokens=int(usage.get("prompt_tokens") or 0),
 663:                     output_tokens=int(usage.get("completion_tokens") or 0),
 664:                     duration_ms=(time.perf_counter() - t0) * 1000.0,
 665:                     success=True,
 666:                 )
 667:             except Exception as exc:
 668:                 last_error = f"{slot.name}: {exc}"
 669:                 self._cooldown_slot(cd_key, 15.0)
 670:                 continue
 671: 
 672:         # Offline local Ollama fallback if all cloud slots failed/unconfigured
 673:         try:
 674:             local_model = self._get_lane_local_models(role)[0]
 675:             local_resp = await self._call_ollama(local_model, messages, temperature, max_tokens)
 676:             local_resp.role = role
 677:             return local_resp
 678:         except Exception as exc:
 679:             return LLMResponse(
 680:                 content="",
 681:                 provider="none",
 682:                 model="none",
 683:                 role=role,
 684:                 duration_ms=(time.perf_counter() - t0) * 1000.0,
 685:                 success=False,
 686:                 error=f"{last_error}; local fallback: {exc}",
 687:             )
 688: 
 689:     async def stream_lines(
 690:         self,
 691:         messages: List[Dict[str, Any]],
 692:         *,
 693:         role: Literal["default", "planner", "executor", "decider", "vision"] = "executor",
 694:         temperature: float = 0.1,
 695:         max_tokens: int = 2048,
 696:     ) -> AsyncIterator[str]:
 697:         """
 698:         Stream OpenAI-compatible SSE (`stream=True`) and yield each complete line
 699:         the millisecond `\n` arrives. Falls back to next slot if stream fails before yielding.
 700:         """
 701:         candidates = self._select_hydra_candidates(role, messages)
 702:         try:
 703:             messages = self._check_and_prepare_cloud_payload(
 704:                 candidates[0][0].provider if candidates else "hydra",
 705:                 messages,
 706:                 base_url=candidates[0][3] if candidates else "",
 707:             )
 708:         except PermissionError:
 709:             return
 710:         for slot, cd_key, api_key, url in candidates:
 711:             sem = self._slot_semaphores.setdefault(slot.name, asyncio.Semaphore(slot.max_concurrent))
 712:             headers = {"Content-Type": "application/json"}
 713:             if api_key:
 714:                 headers["Authorization"] = f"Bearer {api_key}"
 715:             payload = {
 716:                 "model": slot.model,
 717:                 "messages": messages,
 718:                 "temperature": temperature,
 719:                 "max_tokens": max_tokens,
 720:                 "stream": True,
 721:             }
 722:             yielded_any = False
 723:             buf = ""
 724:             try:
 725:                 async with sem:
 726:                     async with self._hydra_client.stream("POST", url, headers=headers, json=payload) as resp:
 727:                         if resp.status_code >= 400:
 728:                             body = (await resp.aread()).decode("utf-8", errors="ignore")
 729:                             self._apply_hydra_cooldown(cd_key, resp.status_code, resp.headers, body)
 730:                             continue
 731:                         self._check_proactive_rate_limit_headers(cd_key, resp.headers)
 732:                         async for raw_line in resp.aiter_lines():
 733:                             if not raw_line:
 734:                                 continue
 735:                             line = raw_line.strip()
 736:                             if line.startswith("data:"):
 737:                                 line = line[5:].strip()
 738:                             if not line or line == "[DONE]":
 739:                                 continue
 740:                             try:
 741:                                 chunk = json.loads(line)
 742:                             except json.JSONDecodeError:
 743:                                 continue
 744:                             delta = ((chunk.get("choices") or [{}])[0].get("delta") or {}).get("content")
 745:                             if not delta:
 746:                                 continue
 747:                             buf += str(delta)
 748:                             while "\n" in buf:
 749:                                 complete, buf = buf.split("\n", 1)
 750:                                 stripped = complete.strip()
 751:                                 if stripped:
 752:                                     yielded_any = True
 753:                                     yield stripped
 754:                 if buf.strip():
 755:                     yielded_any = True
 756:                     yield buf.strip()
 757:                 if yielded_any:
 758:                     return
 759:             except Exception:
 760:                 self._cooldown_slot(cd_key, 15.0)
 761:                 if yielded_any:
 762:                     return
 763:                 continue
 764: 
 765:         # Fallback: non-streaming hydra_generate split by line
 766:         fallback = await self.hydra_generate(messages, role=role, temperature=temperature, max_tokens=max_tokens)
 767:         if fallback.success and fallback.content:
 768:             for ln in fallback.content.splitlines():
 769:                 if ln.strip():
 770:                     yield ln.strip()
 771: 
 772:     # ── Public API ───────────────────────────────────────────────────────────
 773: 
 774:     def _load_extra_cloud_keys(self) -> Dict[str, str]:
 775:         """Load extra provider keys (OpenRouter, NVIDIA NIM, Gemini, Anthropic, OpenAI, OmniRoute)."""
 776:         keys: Dict[str, str] = {}
 777:         for env_file in (
 778:             APP_ROOT / "cloud-keys.env",
 779:             Path.home() / ".openjarvis" / "cloud-keys.env",
 780:         ):
 781:             if env_file.exists():
 782:                 try:
 783:                     for raw in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
 784:                         line = raw.strip()
 785:                         if line and not line.startswith("#") and "=" in line:
 786:                             k, v = line.split("=", 1)
 787:                             val = v.strip().strip('"').strip("'")
 788:                             if val:
 789:                                 keys[k.strip()] = val
 790:                 except OSError:
 791:                     pass
 792:         for name in (
 793:             "OPENAI_API_KEY",
 794:             "ANTHROPIC_API_KEY",
 795:             "GEMINI_API_KEY",
 796:             "GOOGLE_API_KEY",
 797:             "OPENROUTER_API_KEY",
 798:             "NVIDIA_API_KEY",
 799:             "GROQ_API_KEY",
 800:             "ZAI_API_KEY",
 801:             "CLOUDFLARE_API_TOKEN",
 802:             "CLOUDFLARE_ACCOUNT_ID",
 803:             "MISTRAL_API_KEY",
 804:             "SAMBANOVA_API_KEY",
 805:             "COHERE_API_KEY",
 806:             "OLLAMA_BASE_URL",
 807:             "MINIMAX_API_KEY",
 808:             "OMNIROUTE_URL",
 809:             "OMNIROUTE_MODELS",
 810:         ):
 811:             val = os.environ.get(name) or getattr(self._settings, name, None)
 812:             if val:
 813:                 keys[name] = str(val)
 814:         return keys
 815: 
 816:     @staticmethod
 817:     def _detect_extra_cloud_provider(model_name: str) -> Optional[str]:
 818:         m = (model_name or "").strip()
 819:         if not m:
 820:             return None
 821:         if m == "ultron-free" or m.startswith("omniroute/"):
 822:             return "omniroute"
 823:         if m.startswith(("nvapi-", "nvidia/")):
 824:             return "nvidia"
 825:         if m.startswith(("gpt-", "o1-", "o3-", "o4-", "chatgpt-")):
 826:             return "openai"
 827:         if m.startswith("claude-"):
 828:             return "anthropic"
 829:         if m.startswith("gemini-"):
 830:             return "google"
 831:         if m.startswith("openrouter/") or m.endswith(":free"):
 832:             return "openrouter"
 833:         return None
 834: 
 835:     @staticmethod
 836:     def resolve_lane(role: Optional[str] = None, query: Optional[str] = None) -> str:
 837:         """
 838:         Map high-level dual-lane names ("fast"/"live" vs "deep"/"reasoning") or "auto"
 839:         into router roles while preserving legacy ("planner"|"automation"|"voice").
 840:         """
 841:         r = (role or "").strip().lower()
 842:         if r in ("fast", "live", "voice", "intent"):
 843:             return "voice"
 844:         if r in ("deep", "reasoning", "coding", "planner"):
 845:             return "planner"
 846:         if r == "automation":
 847:             return "automation"
 848:         if r in ("auto", ""):
 849:             if query:
 850:                 from nexus_brain.complexity import score_complexity
 851: 
 852:                 comp = score_complexity(query)
 853:                 return "planner" if comp.tier in ("moderate", "complex", "very_complex") else "voice"
 854:             return "planner"
 855:         return "planner"
 856: 
 857:     def _get_lane_local_models(self, role: str) -> List[str]:
 858:         """Return ordered local models (fast vs deep lane + configured OLLAMA_MODEL)."""
 859:         models: List[str] = []
 860:         try:
 861:             from nexus_config.runtime_spec import load_runtime_spec
 862: 
 863:             spec = load_runtime_spec()
 864:             if role == "voice":
 865:                 models.extend([spec.intelligence.fast_model, self._settings.OLLAMA_INTENT_MODEL, self._settings.OLLAMA_MODEL])
 866:             else:
 867:                 models.extend([self._settings.OLLAMA_MODEL, spec.intelligence.deep_model, spec.intelligence.fast_model])
 868:         except Exception:
 869:             if role == "voice":
 870:                 models.extend([self._settings.OLLAMA_INTENT_MODEL, self._settings.OLLAMA_MODEL])
 871:             else:
 872:                 models.append(self._settings.OLLAMA_MODEL)
 873:         dedup: List[str] = []
 874:         for m in models:
 875:             if m and m not in dedup:
 876:                 dedup.append(m)
 877:         return dedup
 878: 
 879:     def _check_and_prepare_cloud_payload(
 880:         self,
 881:         provider: str,
 882:         messages: List[Dict[str, Any]],
 883:         *,
 884:         base_url: str = "",
 885:     ) -> List[Dict[str, Any]]:
 886:         """
 887:         Enforce secret/OTP/card scrubbing and the Vision Privacy Gate before any
 888:         payload leaves localhost. Preserves attached images when only text is redacted.
 889:         """
 890:         from nexus_tools.security_guard import (
 891:             evaluate_vision_privacy,
 892:             is_local_engine_target,
 893:             sanitize_messages_for_engine,
 894:         )
 895: 
 896:         is_local = is_local_engine_target(provider, base_url)
 897:         if not is_local:
 898:             gate = evaluate_vision_privacy(
 899:                 messages,
 900:                 target_provider=provider,
 901:                 target_url=base_url,
 902:             )
 903:             if not gate.allowed:
 904:                 raise PermissionError(gate.reason or "Blocked by Vision Privacy Gate")
 905:         return sanitize_messages_for_engine(messages, is_local=is_local)
 906: 
 907:     async def _call_extra_cloud_httpx(
 908:         self,
 909:         provider: str,
 910:         model: str,
 911:         messages: List[Dict[str, str]],
 912:         temperature: float,
 913:         max_tokens: int,
 914:     ) -> Optional[LLMResponse]:
 915:         """Direct lightweight httpx cloud call inspired by OpenUltron cloud_router.py."""
 916:         import httpx
 917: 
 918:         keys = self._load_extra_cloud_keys()
 919:         provider_base_url = (
 920:             keys.get("OMNIROUTE_URL", "http://127.0.0.1:20128").rstrip("/")
 921:             if provider == "omniroute"
 922:             else ""
 923:         )
 924:         messages = self._check_and_prepare_cloud_payload(
 925:             provider, messages, base_url=provider_base_url
 926:         )
 927:         if provider == "omniroute":
 928:             base_url = provider_base_url
 929:             target_model = model.removeprefix("omniroute/") or keys.get("OMNIROUTE_MODELS", "ultron-free")
 930:             url = f"{base_url}/v1/chat/completions"
 931:             headers = {"Content-Type": "application/json"}
 932:         elif provider == "nvidia":
 933:             api_key = keys.get("NVIDIA_API_KEY", "")
 934:             if not api_key:
 935:                 return None
 936:             base_url = "https://integrate.api.nvidia.com/v1"
 937:             target_model = model.removeprefix("nvidia/")
 938:             url = f"{base_url}/chat/completions"
 939:             headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
 940:         elif provider == "openrouter":
 941:             api_key = keys.get("OPENROUTER_API_KEY", "")
 942:             if not api_key:
 943:                 return None
 944:             target_model = model.removeprefix("openrouter/") if model.count("/") >= 2 else model
 945:             url = "https://openrouter.ai/api/v1/chat/completions"
 946:             headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
 947:         elif provider == "openai":
 948:             api_key = keys.get("OPENAI_API_KEY", "")
 949:             if not api_key:
 950:                 return None
 951:             target_model = model
 952:             url = "https://api.openai.com/v1/chat/completions"
 953:             headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
 954:         elif provider == "anthropic":
 955:             api_key = keys.get("ANTHROPIC_API_KEY", "")
 956:             if not api_key:
 957:                 return None
 958:             sys_txt = ""
 959:             chat_msgs = []
 960:             for m in messages:
 961:                 role = m.get("role", "user")
 962:                 if role == "system":
 963:                     sys_txt = (sys_txt + "\n" + (m.get("content") or "")).strip()
 964:                 else:
 965:                     chat_msgs.append(
 966:                         {"role": "assistant" if role == "assistant" else "user", "content": m.get("content") or ""}
 967:                     )
 968:             payload_ant: Dict[str, Any] = {
 969:                 "model": model,
 970:                 "messages": chat_msgs,
 971:                 "max_tokens": min(max_tokens, 4096),
 972:                 "temperature": temperature,
 973:             }
 974:             if sys_txt:
 975:                 payload_ant["system"] = sys_txt
 976:             async with httpx.AsyncClient(timeout=90) as client:
 977:                 r = await client.post(
 978:                     "https://api.anthropic.com/v1/messages",
 979:                     json=payload_ant,
 980:                     headers={
 981:                         "x-api-key": api_key,
 982:                         "anthropic-version": "2023-06-01",
 983:                         "Content-Type": "application/json",
 984:                     },
 985:                 )
 986:                 r.raise_for_status()
 987:                 data = r.json()
 988:                 text = "".join(
 989:                     b.get("text", "") for b in (data.get("content") or []) if b.get("type") == "text"
 990:                 )
 991:                 return LLMResponse(content=text, provider="anthropic", model=model)
 992:         elif provider == "google":
 993:             api_key = keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY", "")
 994:             if not api_key:
 995:                 return None
 996:             contents = []
 997:             for m in messages:
 998:                 role = m.get("role", "user")
 999:                 txt = m.get("content") or ""
1000:                 if role == "system":
1001:                     contents.append({"role": "user", "parts": [{"text": txt}]})
1002:                     contents.append({"role": "model", "parts": [{"text": "Understood."}]})
1003:                 elif role == "assistant":
1004:                     contents.append({"role": "model", "parts": [{"text": txt}]})
1005:                 else:
1006:                     contents.append({"role": "user", "parts": [{"text": txt}]})
1007:             g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
1008:             async with httpx.AsyncClient(timeout=90) as client:
1009:                 r = await client.post(
1010:                     g_url,
1011:                     json={
1012:                         "contents": contents,
1013:                         "generationConfig": {
1014:                             "temperature": temperature,
1015:                             "maxOutputTokens": min(max_tokens, 4096),
1016:                         },
1017:                     },
1018:                 )
1019:                 r.raise_for_status()
1020:                 data = r.json()
1021:                 parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
1022:                 text = "".join(p.get("text", "") for p in parts)
1023:                 return LLMResponse(content=text, provider="google", model=model)
1024:         else:
1025:             return None
1026: 
1027:         payload: Dict[str, Any] = {
1028:             "model": target_model,
1029:             "messages": messages,
1030:             "temperature": temperature,
1031:             "max_tokens": min(max_tokens, 4096),
1032:         }
1033:         async with httpx.AsyncClient(timeout=90) as client:
1034:             r = await client.post(url, json=payload, headers=headers)
1035:             r.raise_for_status()
1036:             data = r.json()
1037:             msg = (data.get("choices") or [{}])[0].get("message") or {}
1038:             return LLMResponse(content=(msg.get("content") or ""), provider=provider, model=target_model)
1039: 
1040:     async def _try_extra_cloud_fallback(
1041:         self,
1042:         messages: List[Dict[str, str]],
1043:         temperature: float,
1044:         max_tokens: int,
1045:         explicit_model: Optional[str] = None,
1046:     ) -> Optional[LLMResponse]:
1047:         """Try configured secondary cloud providers (OpenRouter, NVIDIA NIM, OmniRoute, etc.)."""
1048:         if explicit_model:
1049:             prov = self._detect_extra_cloud_provider(explicit_model)
1050:             if prov:
1051:                 try:
1052:                     return await self._call_extra_cloud_httpx(
1053:                         prov, explicit_model, messages, temperature, max_tokens
1054:                     )
1055:                 except Exception as exc:
1056:                     logger.debug("Explicit extra cloud model %s failed: %s", explicit_model, exc)
1057:             return None
1058: 
1059:         policy, fallback_order = self._get_runtime_routing_spec()
1060:         if policy == "local_only":
1061:             return None
1062: 
1063:         keys = self._load_extra_cloud_keys()
1064:         available: Dict[str, tuple[str, str]] = {}
1065:         if keys.get("OPENROUTER_API_KEY"):
1066:             available["openrouter"] = ("openrouter", "meta-llama/llama-3.3-70b-instruct:free")
1067:         if keys.get("NVIDIA_API_KEY"):
1068:             available["nvidia_nim"] = ("nvidia", "nvidia/llama-3.3-nemotron-super-49b-v1")
1069:         if keys.get("OPENAI_API_KEY"):
1070:             available["openai"] = ("openai", "gpt-4o-mini")
1071:         if keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY"):
1072:             available["google"] = ("google", "gemini-2.5-flash")
1073:         if keys.get("ANTHROPIC_API_KEY"):
1074:             available["anthropic"] = ("anthropic", "claude-sonnet-4-5")
1075: 
1076:         candidates: List[tuple[str, str]] = []
1077:         for entry in fallback_order:
1078:             if entry in available and available[entry] not in candidates:
1079:                 candidates.append(available[entry])
1080:         for pair in available.values():
1081:             if pair not in candidates:
1082:                 candidates.append(pair)
1083: 
1084:         for prov, mdl in candidates:
1085:             try:
1086:                 res = await self._call_extra_cloud_httpx(prov, mdl, messages, temperature, max_tokens)
1087:                 if res and res.content.strip():
1088:                     return res
1089:             except Exception as exc:
1090:                 logger.debug("Backup cloud provider %s failed: %s", prov, exc)
1091:         return None
1092: 
1093:     async def generate(
1094:         self,
1095:         messages: List[Dict[str, str]],
1096:         temperature: Optional[float] = None,
1097:         max_tokens: Optional[int] = None,
1098:         response_format: Optional[Dict[str, str]] = None,
1099:         role: Optional[str] = None,
1100:         model: Optional[str] = None,
1101:         prefer_provider: Optional[str] = None,
1102:     ) -> LLMResponse:
1103:         """
1104:         Send messages to the LLM across dual lanes (fast/live vs deep/reasoning)
1105:         with secret scrubbing, Vision Privacy Gate, and resilient failover:
1106:         Groq -> NVIDIA NIM / OpenRouter :free -> Local Ollama -> Local llama.cpp.
1107:         """
1108:         if not messages or not any(str(m.get("content") or "").strip() for m in messages if m.get("role") == "user"):
1109:             raise ValueError("Handoff[orchestrator->llm_router] refused empty user messages in generate()")
1110: 
1111:         last_user = next(
1112:             (str(m.get("content") or "") for m in reversed(messages) if m.get("role") == "user"),
1113:             "",
1114:         )
1115:         logger.debug("Handoff[llm_router.generate] role=%s msgs=%d user_chars=%d", role, len(messages), len(last_user))
1116:         resolved_role = self.resolve_lane(role, query=last_user)
1117:         if temperature is not None:
1118:             temp = temperature
1119:         elif resolved_role in ("voice", "chat"):
1120:             from nexus_brain.persona import get_conversational_temperature
1121: 
1122:             temp = get_conversational_temperature()
1123:         else:
1124:             temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
1125:         if max_tokens is not None:
1126:             max_tok = max_tokens
1127:         else:
1128:             from nexus_brain.complexity import adjust_tokens_for_model, score_complexity
1129: 
1130:             comp = score_complexity(last_user)
1131:             target_m = model or await asyncio.to_thread(self._resolve_model, resolved_role)
1132:             max_tok = min(self._settings.LLM_MAX_TOKENS, adjust_tokens_for_model(comp.suggested_max_tokens, target_m))
1133:         start = time.perf_counter()
1134: 
1135:         # Respect routing_policy & fallback_order from nexus.toml when prefer_provider not overridden
1136:         routing_policy, cfg_fallback_order = self._get_runtime_routing_spec()
1137:         if prefer_provider is None and routing_policy == "local_only":
1138:             prefer_provider = "ollama"
1139: 
1140:         hydra_candidates = self._select_hydra_candidates(resolved_role, messages)
1141:         has_hydra_key = any(bool(candidate[2]) for candidate in hydra_candidates)
1142:         legacy_groq_override = "_call_groq" in getattr(self, "__dict__", {})
1143:         if routing_policy != "local_only" and prefer_provider != "ollama" and model is None and has_hydra_key and not legacy_groq_override:
1144:             try:
1145:                 hydra_response = await self.hydra_generate(
1146:                     messages,
1147:                     role=resolved_role,
1148:                     temperature=temp,
1149:                     max_tokens=max_tok,
1150:                 )
1151:                 if hydra_response.success and hydra_response.content.strip():
1152:                     hydra_response.duration_ms = (time.perf_counter() - start) * 1000
1153:                     return hydra_response
1154:             except PermissionError as priv_err:
1155:                 return LLMResponse(
1156:                     content="", provider="privacy_gate", model="none", role=resolved_role,
1157:                     success=False, error=str(priv_err),
1158:                     duration_ms=(time.perf_counter() - start) * 1000,
1159:                 )
1160: 
1161:         # If caller explicitly named a non-Groq cloud model (OpenRouter/OpenAI/Anthropic/Gemini/NVIDIA/OmniRoute)
1162:         if model and self._detect_extra_cloud_provider(model):
1163:             try:
1164:                 extra_res = await self._try_extra_cloud_fallback(messages, temp, max_tok, explicit_model=model)
1165:                 if extra_res and extra_res.content.strip():
1166:                     extra_res.duration_ms = (time.perf_counter() - start) * 1000
1167:                     return extra_res
1168:             except PermissionError as priv_err:
1169:                 return LLMResponse(
1170:                     content="",
1171:                     provider="privacy_gate",
1172:                     model=model,
1173:                     role=resolved_role,
1174:                     success=False,
1175:                     error=str(priv_err),
1176:                     duration_ms=(time.perf_counter() - start) * 1000,
1177:                 )
1178: 
1179:         model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
1180:         if prefer_provider == "ollama":
1181:             model_order = self._get_lane_local_models(resolved_role)
1182:         elif prefer_provider == "groq":
1183:             model_order = [m for m in self._fallback_order if self._is_groq_model(m)]
1184: 
1185:         last_error: Optional[str] = None
1186:         models_tried = 0
1187: 
1188:         for model_name in model_order:
1189:             models_tried += 1
1190:             if not self._is_groq_model(model_name) and prefer_provider != "ollama":
1191:                 if time.monotonic() < self._ollama_down_until:
1192:                     logger.debug("Skipping %s — Ollama unreachable cooldown active", model_name)
1193:                     continue
1194:             if await self._is_circuit_open(model_name):
1195:                 logger.debug("Skipping %s — circuit is OPEN", model_name)
1196:                 continue
1197: 
1198:             if self._is_groq_model(model_name):
1199:                 acquired = await self._groq_rate_limiter.acquire()
1200:                 if not acquired:
1201:                     logger.warning("Groq rate limited, trying next model")
1202:                     continue
1203: 
1204:             try:
1205:                 if self._is_groq_model(model_name):
1206:                     safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
1207:                     response = await self._call_groq(
1208:                         model=model_name,
1209:                         messages=safe_msgs,
1210:                         temperature=temp,
1211:                         max_tokens=max_tok,
1212:                         response_format=response_format,
1213:                     )
1214:                 else:
1215:                     response = await self._call_ollama(
1216:                         model=model_name,
1217:                         messages=messages,
1218:                         temperature=temp,
1219:                         max_tokens=max_tok,
1220:                         response_format=response_format,
1221:                     )
1222: 
1223:                 await self._record_success(model_name)
1224:                 if not response.content.strip() and len(model_order) > 1:
1225:                     logger.debug("Empty response from %s, trying next model", model_name)
1226:                     continue
1227: 
1228:                 duration = (time.perf_counter() - start) * 1000
1229:                 response.duration_ms = duration
1230:                 response.cost_usd = 0.0
1231:                 return response
1232:             except PermissionError as priv_err:
1233:                 last_error = str(priv_err)
1234:                 # Reroute to local vision if policy requests allow_local_only, otherwise stop cloud leak
1235:                 from nexus_tools.security_guard import evaluate_vision_privacy
1236: 
1237:                 gate = evaluate_vision_privacy(messages, target_provider="groq")
1238:                 if gate.action != "reroute_local":
1239:                     return LLMResponse(
1240:                         content="",
1241:                         provider="privacy_gate",
1242:                         model=model_name,
1243:                         role=resolved_role,
1244:                         success=False,
1245:                         error=last_error,
1246:                         duration_ms=(time.perf_counter() - start) * 1000,
1247:                     )
1248:                 break
1249:             except Exception as e:
1250:                 last_error = str(e)
1251:                 await self._record_failure(model_name)
1252:                 if not self._is_groq_model(model_name) and any(
1253:                     k in last_error.lower() for k in ("connect", "refused", "10061", "timed out")
1254:                 ):
1255:                     self._ollama_down_until = time.monotonic() + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
1256:                     self._ollama_check_cache = (time.monotonic(), False)
1257:                 logger.warning("%s failed: %s. Trying next model.", model_name, e)
1258: 
1259:         if prefer_provider != "ollama":
1260:             try:
1261:                 extra_backup = await self._try_extra_cloud_fallback(messages, temp, max_tok)
1262:                 if extra_backup and extra_backup.content.strip():
1263:                     extra_backup.duration_ms = (time.perf_counter() - start) * 1000
1264:                     extra_backup.role = resolved_role
1265:                     return extra_backup
1266:             except PermissionError as priv_err:
1267:                 last_error = str(priv_err)
1268: 
1269:         # Resilient local failover chain (honoring ollama vs llamacpp order in nexus.toml fallback_order)
1270:         if prefer_provider != "groq":
1271:             local_backends = [b for b in cfg_fallback_order if b in ("ollama", "llamacpp")] or ["ollama", "llamacpp"]
1272:             for backend in local_backends:
1273:                 if backend == "ollama":
1274:                     for local_model in self._get_lane_local_models(resolved_role):
1275:                         if local_model in model_order:
1276:                             continue
1277:                         models_tried += 1
1278:                         try:
1279:                             response = await self._call_ollama(
1280:                                 model=local_model,
1281:                                 messages=messages,
1282:                                 temperature=temp,
1283:                                 max_tokens=max_tok,
1284:                                 response_format=response_format,
1285:                             )
1286:                             if response and response.content.strip():
1287:                                 await self._record_success(local_model)
1288:                                 response.duration_ms = (time.perf_counter() - start) * 1000
1289:                                 response.role = resolved_role
1290:                                 return response
1291:                         except Exception as exc:
1292:                             last_error = str(exc)
1293:                             await self._record_failure(local_model)
1294:                 elif backend == "llamacpp":
1295:                     try:
1296:                         llama_res = await self._call_llamacpp(messages, temp, max_tok)
1297:                         if llama_res and llama_res.content.strip():
1298:                             llama_res.duration_ms = (time.perf_counter() - start) * 1000
1299:                             llama_res.role = resolved_role
1300:                             return llama_res
1301:                     except Exception as exc:
1302:                         last_error = str(exc)
1303: 
1304:         duration = (time.perf_counter() - start) * 1000
1305: 
1306:         return LLMResponse(
1307:             content="",
1308:             provider="none",
1309:             model="none",
1310:             role=resolved_role,
1311:             success=False,
1312:             error=last_error or "All models exhausted",
1313:             duration_ms=duration,
1314:         )
1315: 
1316:     async def stream(
1317:         self,
1318:         messages: List[Dict[str, str]],
1319:         temperature: Optional[float] = None,
1320:         max_tokens: Optional[int] = None,
1321:         role: Optional[str] = None,
1322:         model: Optional[str] = None,
1323:     ) -> AsyncIterator[str]:
1324:         """
1325:         Stream tokens from the LLM with automatic model fallback.
1326: 
1327:         If the primary model fails during streaming, the next available
1328:         model is used for the entire stream.
1329: 
1330:         Yields:
1331:             Token strings as they arrive.
1332:         """
1333:         if not messages or not any(str(m.get("content") or "").strip() for m in messages if m.get("role") == "user"):
1334:             raise ValueError("Handoff[orchestrator->llm_router] refused empty user messages in stream()")
1335: 
1336:         last_user = next(
1337:             (str(m.get("content") or "") for m in reversed(messages) if m.get("role") == "user"),
1338:             "",
1339:         )
1340:         logger.debug("Handoff[llm_router.stream] role=%s msgs=%d user_chars=%d", role, len(messages), len(last_user))
1341:         resolved_role = self.resolve_lane(role, query=last_user)
1342:         if temperature is not None:
1343:             temp = temperature
1344:         elif resolved_role in ("voice", "chat"):
1345:             from nexus_brain.persona import get_conversational_temperature
1346: 
1347:             temp = get_conversational_temperature()
1348:         else:
1349:             temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
1350:         max_tok = max_tokens if max_tokens is not None else self._settings.LLM_MAX_TOKENS
1351: 
1352:         model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
1353:         last_error = "No models available"
1354: 
1355:         for model_name in model_order:
1356:             if not self._is_groq_model(model_name) and time.monotonic() < self._ollama_down_until:
1357:                 continue
1358:             if await self._is_circuit_open(model_name):
1359:                 continue
1360: 
1361:             if self._is_groq_model(model_name):
1362:                 acquired = await self._groq_rate_limiter.acquire()
1363:                 if not acquired:
1364:                     continue
1365: 
1366:             try:
1367:                 if self._is_groq_model(model_name):
1368:                     safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
1369:                     async for token in self._stream_groq(
1370:                         model=model_name, messages=safe_msgs,
1371:                         temperature=temp, max_tokens=max_tok,
1372:                     ):
1373:                         yield token
1374:                 else:
1375:                     async for token in self._stream_ollama(
1376:                         model=model_name, messages=messages,
1377:                         temperature=temp, max_tokens=max_tok,
1378:                     ):
1379:                         yield token
1380: 
1381:                 await self._record_success(model_name)
1382:                 return
1383:             except Exception as e:
1384:                 last_error = str(e)
1385:                 await self._record_failure(model_name)
1386:                 if not self._is_groq_model(model_name) and any(
1387:                     k in last_error.lower() for k in ("connect", "refused", "10061", "timed out")
1388:                 ):
1389:                     self._ollama_down_until = time.monotonic() + self._settings.CIRCUIT_BREAKER_RESET_SECONDS
1390:                     self._ollama_check_cache = (time.monotonic(), False)
1391:                 logger.warning("Streaming %s failed: %s", model_name, e)
1392: 
1393:         # Fallback to local Ollama if cloud stream exhausted
1394:         for local_model in self._get_lane_local_models(resolved_role):
1395:             if local_model in model_order:
1396:                 continue
1397:             try:
1398:                 async for token in self._stream_ollama(
1399:                     model=local_model, messages=messages, temperature=temp, max_tokens=max_tok
1400:                 ):
1401:                     yield token
1402:                 return
1403:             except Exception as exc:
1404:                 last_error = str(exc)
1405: 
1406:         yield f"\n[NEXUS WARNING: All models unavailable — {last_error}]"
1407: 
1408:     # ── Ollama Implementation (Primary) ──────────────────────────────────────
1409: 
1410:     async def _call_llamacpp(
1411:         self,
1412:         messages: List[Dict[str, Any]],
1413:         temperature: float,
1414:         max_tokens: int,
1415:     ) -> Optional[LLMResponse]:
1416:         """Call a local llama.cpp OpenAI-compatible server on localhost."""
1417:         import httpx
1418: 
1419:         base_url = "http://127.0.0.1:8080"
1420:         model_id = "local-gguf"
1421:         try:
1422:             from nexus_config.runtime_spec import load_runtime_spec
1423: 
1424:             spec = load_runtime_spec()
1425:             base_url = spec.engine.llamacpp_url.rstrip("/")
1426:             model_id = spec.intelligence.fast_model
1427:         except Exception:
1428:             pass
1429: 
1430:         payload = {
1431:             "model": model_id,
1432:             "messages": [{"role": m["role"], "content": m.get("content", "")} for m in messages],
1433:             "temperature": temperature,
1434:             "max_tokens": min(max_tokens, 4096),
1435:         }
1436:         async with httpx.AsyncClient(timeout=30) as client:
1437:             r = await client.post(f"{base_url}/v1/chat/completions", json=payload)
1438:             r.raise_for_status()
1439:             data = r.json()
1440:             msg = (data.get("choices") or [{}])[0].get("message") or {}
1441:             return LLMResponse(
1442:                 content=(msg.get("content") or ""),
1443:                 provider="llamacpp",
1444:                 model=model_id,
1445:             )
1446: 
1447:     async def _get_ollama_client(self):
1448:         if self._ollama_client is None:
1449:             from ollama import AsyncClient
1450:             self._ollama_client = AsyncClient(
1451:                 host=self._settings.OLLAMA_BASE_URL,
1452:                 timeout=self._settings.LLM_REQUEST_TIMEOUT,
1453:             )
1454:         return self._ollama_client
1455: 
1456:     async def _call_ollama(
1457:         self, model: str, messages: List[Dict[str, str]],
1458:         temperature: float, max_tokens: int,
1459:         response_format: Optional[Dict[str, str]] = None,
1460:     ) -> LLMResponse:
1461:         logger.info("OLLAMA call starting (model=%s, %d msgs)", model, len(messages))
1462:         call_start = time.perf_counter()
1463:         client = await self._get_ollama_client()
1464: 
1465:         # Convert messages to Ollama format, preserving attached image payloads for local VLMs
1466:         ollama_messages = []
1467:         for m in messages:
1468:             entry: Dict[str, Any] = {"role": m["role"], "content": m.get("content", "")}
1469:             if m.get("images"):
1470:                 entry["images"] = list(m["images"])
1471:             ollama_messages.append(entry)
1472: 
1473:         options = {
1474:             "temperature": temperature,
1475:             "num_predict": max_tokens,
1476:         }
1477: 
1478:         if response_format and response_format.get("type") == "json_object":
1479:             options["format"] = "json"
1480: 
1481:         response = await client.chat(
1482:             model=model,
1483:             messages=ollama_messages,
1484:             options=options,
1485:             stream=False,
1486:         )
1487: 
1488:         duration = (time.perf_counter() - call_start) * 1000
1489:         raw_content = response.get("message", {}).get("content", "")
1490:         import re as _re
1491:         content = _re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", raw_content).strip() or raw_content
1492: 
1493:         # Ollama doesn't provide token counts in non-streaming response
1494:         # Estimate based on character count (rough approximation: 1 token ≈ 4 chars)
1495:         input_chars = sum(len(str(m.get("content", ""))) for m in messages)
1496:         output_chars = len(content)
1497:         input_tokens = max(1, input_chars // 4)
1498:         output_tokens = max(1, output_chars // 4)
1499: 
1500:         logger.info("OLLAMA call completed in %.0fms (est. %d+%d tokens) [%s]",
1501:                     duration, input_tokens, output_tokens, model)
1502: 
1503:         return LLMResponse(
1504:             content=content,
1505:             provider="ollama",
1506:             model=model,
1507:             input_tokens=input_tokens,
1508:             output_tokens=output_tokens,
1509:         )
1510: 
1511:     async def _stream_ollama(
1512:         self, model: str, messages: List[Dict[str, str]],
1513:         temperature: float, max_tokens: int,
1514:     ) -> AsyncIterator[str]:
1515:         logger.info("OLLAMA stream starting (model=%s)", model)
1516:         client = await self._get_ollama_client()
1517: 
1518:         ollama_messages = [
1519:             {"role": m["role"], "content": m["content"]}
1520:             for m in messages
1521:         ]
1522: 
1523:         options = {
1524:             "temperature": temperature,
1525:             "num_predict": max_tokens,
1526:         }
1527: 
1528:         stream = await client.chat(
1529:             model=model,
1530:             messages=ollama_messages,
1531:             options=options,
1532:             stream=True,
1533:         )
1534: 
1535:         token_count = 0
1536:         async for chunk in stream:
1537:             if chunk.get("message", {}).get("content"):
1538:                 token_count += 1
1539:                 yield chunk["message"]["content"]
1540: 
1541:         logger.info("OLLAMA stream completed (%d chunks) [%s]", token_count, model)
1542: 
1543:     # ── Groq Implementation (Optional Fallback) ──────────────────────────────
1544: 
1545:     async def _get_groq_client(self):
1546:         if self._groq_client is None:
1547:             from groq import AsyncGroq
1548:             self._groq_client = AsyncGroq(
1549:                 api_key=self._settings.GROQ_API_KEY,
1550:                 timeout=self._settings.LLM_REQUEST_TIMEOUT,
1551:             )
1552:         return self._groq_client
1553: 
1554:     # Groq model max token limits (safety caps aligned with Groq on-demand limits)
1555:     _GROQ_MAX_TOKENS: Dict[str, int] = {
1556:         "openai/gpt-oss-120b": 4096,
1557:         "openai/gpt-oss-20b": 4096,
1558:         "qwen/qwen3.8-27b": 750,
1559:         "llama3-70b-8192": 8192,
1560:         "llama3-8b-8192": 8192,
1561:         "mixtral-8x7b-32768": 32768,
1562:         "gemma-7b-it": 8192,
1563:     }
1564: 
1565:     def _get_groq_max_tokens(self, model: str, requested: int) -> int:
1566:         """Get safe max tokens for Groq model."""
1567:         cap = self._GROQ_MAX_TOKENS.get(model, 8192)
1568:         return min(requested, cap)
1569: 
1570:     async def _call_groq(
1571:         self, model: str, messages: List[Dict[str, str]],
1572:         temperature: float, max_tokens: int,
1573:         response_format: Optional[Dict[str, str]] = None,
1574:     ) -> LLMResponse:
1575:         logger.info("GROQ call starting (model=%s, %d msgs)", model, len(messages))
1576:         call_start = time.perf_counter()
1577:         client = await self._get_groq_client()
1578:         
1579:         # Apply safety cap for Groq models
1580:         safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
1581:         if safe_max_tokens != max_tokens:
1582:             logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
1583:         
1584:         safe_messages = self._check_and_prepare_cloud_payload("groq", messages)
1585:         kwargs: Dict[str, Any] = dict(
1586:             model=model,
1587:             messages=safe_messages,
1588:             temperature=temperature,
1589:             max_tokens=safe_max_tokens,
1590:         )
1591:         if response_format:
1592:             kwargs["response_format"] = response_format
1593: 
1594:         response = None
1595:         for attempt in range(3):
1596:             try:
1597:                 response = await client.chat.completions.create(**kwargs)
1598:                 break
1599:             except Exception as exc:
1600:                 err_str = str(exc)
1601:                 # Recover Harmony/Groq tool_use_failed when no tools were bound in JSON-ReAct mode
1602:                 if "tool_use_failed" in err_str and "failed_generation" in err_str:
1603:                     import re as _re
1604:                     fg_m = _re.search(r"'failed_generation':\s*('.*?')\s*\}", err_str, _re.DOTALL)
1605:                     if fg_m:
1606:                         try:
1607:                             import ast as _ast
1608:                             raw_fg = _ast.literal_eval(fg_m.group(1))
1609:                             obj = json.loads(raw_fg)
1610:                             if isinstance(obj, dict) and "name" in obj:
1611:                                 args = obj.get("arguments") or {}
1612:                                 if isinstance(args, str):
1613:                                     try:
1614:                                         args = json.loads(args)
1615:                                     except Exception:
1616:                                         args = {"code": args}
1617:                                 return LLMResponse(
1618:                                     content=json.dumps({"tool": obj["name"], "args": args}),
1619:                                     provider="groq",
1620:                                     model=model,
1621:                                 )
1622:                         except Exception:
1623:                             pass
1624:                 # Daily quota (TPD) exhausted -> fail fast without sleeping so fallback model takes over immediately
1625:                 if "tokens per day" in err_str.lower() or "tpd" in err_str.lower():
1626:                     raise
1627:                 # Brief retry on transient per-minute (TPM) 429 rate limit
1628:                 if ("429" in err_str or "rate_limit" in err_str) and attempt < 2:
1629:                     await asyncio.sleep(0.8 * (attempt + 1))
1630:                     continue
1631:                 raise
1632: 
1633:         choice = response.choices[0]
1634:         usage = response.usage
1635:         duration = (time.perf_counter() - call_start) * 1000
1636: 
1637:         # GPT-OSS reasoning models may return answer in reasoning field
1638:         content = choice.message.content or ""
1639:         if not content and hasattr(choice.message, "reasoning") and choice.message.reasoning:
1640:             content = choice.message.reasoning
1641: 
1642:         logger.info("GROQ call completed in %.0fms (%d+%d tokens) [%s]",
1643:                      duration, usage.prompt_tokens if usage else 0,
1644:                      usage.completion_tokens if usage else 0, model)
1645: 
1646:         return LLMResponse(
1647:             content=content,
1648:             provider="groq",
1649:             model=model,
1650:             input_tokens=usage.prompt_tokens if usage else 0,
1651:             output_tokens=usage.completion_tokens if usage else 0,
1652:         )
1653: 
1654:     async def _stream_groq(
1655:         self, model: str, messages: List[Dict[str, str]],
1656:         temperature: float, max_tokens: int,
1657:     ) -> AsyncIterator[str]:
1658:         logger.info("GROQ stream starting (model=%s)", model)
1659:         client = await self._get_groq_client()
1660:         
1661:         # Apply safety cap for Groq models
1662:         safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
1663:         if safe_max_tokens != max_tokens:
1664:             logger.info("Capping max_tokens for %s: %d -> %d", model, max_tokens, safe_max_tokens)
1665:         
1666:         stream = await client.chat.completions.create(
1667:             model=model,
1668:             messages=messages,
1669:             temperature=temperature,
1670:             max_tokens=safe_max_tokens,
1671:             stream=True,
1672:         )
1673:         token_count = 0
1674:         async for chunk in stream:
1675:             if chunk.choices:
1676:                 delta = chunk.choices[0].delta
1677:                 if delta and delta.content:
1678:                     token_count += 1
1679:                     yield delta.content
1680:         logger.info("GROQ stream completed (%d chunks) [%s]", token_count, model)
1681: 
1682:     async def generate_structured(
1683:         self,
1684:         messages: List[Dict[str, str]],
1685:         response_model: Type[T],
1686:         temperature: Optional[float] = None,
1687:         max_tokens: Optional[int] = None,
1688:         role: Optional[str] = None,
1689:         model: Optional[str] = None,
1690:         max_retries: int = 2,
1691:     ) -> LLMResponse:
1692:         """
1693:         Generate a structured response parsed into a Pydantic model.
1694:         
1695:         Uses JSON mode with schema validation and automatic retry on parse failure.
1696:         
1697:         Args:
1698:             messages: Chat messages.
1699:             response_model: Pydantic model class to parse response into.
1700:             temperature: Overrides default LLM_TEMPERATURE (set low for structured output).
1701:             max_tokens: Overrides default LLM_MAX_TOKENS.
1702:             role: "planner" | "automation" | "voice" — selects model automatically.
1703:             model: Force a specific model name.
1704:             max_retries: Maximum retries on parse failure.
1705:         
1706:         Returns:
1707:             LLMResponse with parsed model in `parsed` field.
1708:         """
1709:         if not PYDANTIC_AVAILABLE:
1710:             raise RuntimeError("Pydantic not available for structured output")
1711:         
1712:         # Get JSON schema from model
1713:         schema = response_model.model_json_schema()
1714:         
1715:         # Add schema instruction to system message
1716:         schema_instruction = (
1717:             f"\n\nYou MUST respond with a valid JSON object matching this schema:\n"
1718:             f"{json.dumps(schema, indent=2)}\n"
1719:             f"Do not include any explanation, markdown, or extra text."
1720:         )
1721:         
1722:         # Inject schema instruction
1723:         enhanced_messages = messages.copy()
1724:         if enhanced_messages and enhanced_messages[0].get("role") == "system":
1725:             enhanced_messages[0]["content"] += schema_instruction
1726:         else:
1727:             enhanced_messages.insert(0, {
1728:                 "role": "system",
1729:                 "content": f"You are a structured output generator.{schema_instruction}"
1730:             })
1731:         
1732:         last_error = None
1733:         
1734:         for attempt in range(max_retries + 1):
1735:             response = await self.generate(
1736:                 messages=enhanced_messages,
1737:                 temperature=temperature if temperature is not None else 0.0,  # Low temp for structure
1738:                 max_tokens=max_tokens,
1739:                 response_format={"type": "json_object"},
1740:                 role=role,
1741:                 model=model,
1742:             )
1743:             
1744:             if not response.success:
1745:                 last_error = response.error
1746:                 continue
1747:             
1748:             # Try to parse and validate
1749:             try:
1750:                 parsed_data = json.loads(response.content)
1751:                 validated = response_model(**parsed_data)
1752:                 response.parsed = validated
1753:                 response.content = validated.model_dump_json()
1754:                 return response
1755:             except (json.JSONDecodeError, ValidationError) as e:
1756:                 last_error = f"Parse/validation failed: {e}"
1757:                 logger.warning("Structured output attempt %d failed: %s", attempt + 1, e)
1758:                 
1759:                 if attempt < max_retries:
1760:                     # Add error feedback for retry
1761:                     enhanced_messages.append({
1762:                         "role": "assistant",
1763:                         "content": response.content
1764:                     })
1765:                     enhanced_messages.append({
1766:                         "role": "user",
1767:                         "content": f"The previous response was invalid JSON or didn't match the schema. Error: {e}. Please try again with valid JSON only."
1768:                     })
1769:                     continue
1770:         
1771:         # All retries exhausted
1772:         return LLMResponse(
1773:             content="",
1774:             provider="none",
1775:             model="none",
1776:             role=role or "planner",
1777:             success=False,
1778:             error=last_error or "Structured output validation failed after retries",
1779:         )
1780: 
1781:     def estimate_cost(
1782:         self,
1783:         model: str,
1784:         input_tokens: int,
1785:         output_tokens: int,
1786:     ) -> float:
1787:         """Estimate the USD cost of an LLM call. Returns 0 for Ollama (free)."""
1788:         if not self._is_groq_model(model):
1789:             return 0.0
1790: 
1791:         # Approximate Groq pricing (USD per 1K tokens)
1792:         _GROQ_COST_1K_INPUT: Dict[str, float] = {
1793:             "openai/gpt-oss-120b": 0.15,
1794:             "openai/gpt-oss-20b": 0.075,
1795:             "qwen/qwen3.8-27b": 0.80,
1796:         }
1797:         _GROQ_COST_1K_OUTPUT: Dict[str, float] = {
1798:             "openai/gpt-oss-120b": 0.60,
1799:             "openai/gpt-oss-20b": 0.30,
1800:             "qwen/qwen3.8-27b": 4.00,
1801:         }
1802:         return (
1803:             input_tokens / 1000.0 * _GROQ_COST_1K_INPUT.get(model, 0.0005)
1804:             + output_tokens / 1000.0 * _GROQ_COST_1K_OUTPUT.get(model, 0.0007)
1805:         )
1806: 
1807: 
1808: _LLM_ROUTER_INSTANCE: Optional[LLMRouter] = None
1809: 
1810: 
1811: def get_llm_router() -> LLMRouter:
1812:     """
1813:     Return the singleton LLMRouter instance.
1814: 
1815:     The router is initialized once and reused across all sessions.
1816:     Client connections are lazy-initialized on first use.
1817: 
1818:     Returns:
1819:         LLMRouter: The singleton router instance.
1820:     """
1821:     global _LLM_ROUTER_INSTANCE
1822:     if _LLM_ROUTER_INSTANCE is None:
1823:         _LLM_ROUTER_INSTANCE = LLMRouter()
1824:     return _LLM_ROUTER_INSTANCE
1825: 
1826: 
1827: def reset_llm_router() -> None:
1828:     global _LLM_ROUTER_INSTANCE
1829:     _LLM_ROUTER_INSTANCE = None
1830: 
1831: 
1832: HydraRouter = LLMRouter
1833: get_hydra_router = get_llm_router
````

## File: nexus_brain/orchestrator.py
````python
   1: """
   2: NEXUS AI v4.0 — Three-Tier ReAct Orchestrator.
   3: Hardware: Intel i3 7th Gen · 12GB RAM
   4: 
   5: Three-tier routing:
   6:   1. CHAT_ONLY: Greetings/small talk → Response AI only, no tools, no memory
   7:   2. DETERMINISTIC: Known commands (open app, etc.) → Direct tool call, no LLM
   8:   3. PLANNER: Everything else → Unified LLMRouter ReAct loop
   9: """
  10: 
  11: import asyncio
  12: import json
  13: import logging
  14: import os
  15: import re
  16: import sys
  17: import time
  18: from enum import Enum
  19: from typing import Optional, Dict, Any, List, Tuple
  20: from dataclasses import dataclass, field
  21: from types import SimpleNamespace
  22: 
  23: from nexus_config.settings import get_settings
  24: from nexus_config.audit_logger import get_audit_logger
  25: from typing import TypedDict
  26: from nexus_brain.timing import get_tracer
  27: from nexus_brain.events import (
  28:     get_event_bus,
  29:     UIState,
  30:     ToolResult,
  31:     emit_ui_text_delta,
  32:     emit_ui_text_final,
  33:     emit_ui_state,
  34:     emit_user_message,
  35:     emit_tool_call,
  36:     emit_tool_result,
  37: )
  38: from nexus_tools.registry import (
  39:     get_tool_registry,
  40:     is_tool_output_success,
  41: )
  42: from nexus_audio.audio_processor import extract_ready_sentences
  43: from nexus_audio.tts_engine import get_tts_engine
  44: from nexus_brain.persona import (
  45:     build_voice_persona_prompt,
  46:     format_fast_reply,
  47:     get_conversational_temperature,
  48:     get_planning_temperature,
  49: )
  50: 
  51: class NexusState(TypedDict, total=False):
  52:     user_input: str
  53:     session_id: str
  54:     input_type: str
  55:     route_tier: str
  56:     intent: str
  57:     plan: List[Dict[str, Any]]
  58:     tool_results: List[Dict[str, Any]]
  59:     response: str
  60:     error: Optional[str]
  61:     metadata: Dict[str, Any]
  62: 
  63: 
  64: def create_initial_state(user_input: str = "", session_id: str = "", input_type: str = "text", **kwargs: Any) -> NexusState:
  65:     state: NexusState = {
  66:         "user_input": user_input,
  67:         "session_id": session_id,
  68:         "input_type": input_type,
  69:         "route_tier": "",
  70:         "intent": "",
  71:         "plan": [],
  72:         "tool_results": [],
  73:         "response": "",
  74:         "error": None,
  75:         "metadata": {},
  76:     }
  77:     state.update(kwargs)
  78:     return state
  79: 
  80: logger = logging.getLogger("nexus.orchestrator")
  81: 
  82: _TOOL_LEAK_TOKEN_RE = re.compile(
  83:     r"(<think>|<tool_call>|<function=[\w.\-]+>|```\s*tool\b|\{\s*\"(?:tool|function|tool_input)\"\s*:|^\s*(?:THOUGHT|ACTION|ACTION INPUT|OBSERVATION|TOOL CALL|FUNCTION_CALL)\s*:)",
  84:     re.I | re.M,
  85: )
  86: 
  87: 
  88: def contains_tool_leak(text: str) -> bool:
  89:     """Return True if *text* contains internal tool JSON, XML tags, or ReAct scaffolding."""
  90:     if not text:
  91:         return False
  92:     return bool(_TOOL_LEAK_TOKEN_RE.search(text))
  93: 
  94: 
  95: def sanitize_assistant_output(text: str) -> str:
  96:     """
  97:     Canonical UI-boundary sanitizer (Rule #3 / P1.7): strip `<think>`, `<tool_call>`,
  98:     `<function=...>`, fenced tool blocks, ReAct Thought/Action/Observation lines,
  99:     and standalone raw JSON tool payloads before any text reaches the user surface.
 100:     """
 101:     if not text:
 102:         return ""
 103: 
 104:     cleaned = text
 105:     for pat in (
 106:         re.compile(r"<think>[\s\S]*?(?:</think>|$)", re.I),
 107:         re.compile(r"<tool_call>[\s\S]*?(?:</tool_call>|$)", re.I),
 108:         re.compile(r"<function=[\w.\-]+>[\s\S]*?(?:</function>|$)", re.I),
 109:         re.compile(r"```tool\b[\s\S]*?(?:```|$)", re.I),
 110:         re.compile(r'```(?:json)?\s*\{[\s\S]*?"(?:tool|function|tool_input|final)"[\s\S]*?```', re.I),
 111:     ):
 112:         cleaned = pat.sub("", cleaned)
 113: 
 114:     cleaned = re.sub(
 115:         r"^\s*(?:TOOL CALL\s*:?|FUNCTION_CALL\s*:?|THOUGHT\s*:|ACTION\s*:|ACTION INPUT\s*:|OBSERVATION\s*:|PLAN\s*:).*$",
 116:         "",
 117:         cleaned,
 118:         flags=re.I | re.M,
 119:     )
 120: 
 121:     kept_lines: List[str] = []
 122:     for line in cleaned.splitlines():
 123:         stripped = line.strip()
 124:         if not stripped:
 125:             continue
 126:         if stripped.startswith("{") and stripped.endswith("}"):
 127:             try:
 128:                 parsed = json.loads(stripped)
 129:                 if isinstance(parsed, dict) and any(
 130:                     k in parsed for k in ("tool", "args", "function", "tool_input", "final")
 131:                 ):
 132:                     if "final" in parsed and isinstance(parsed["final"], str):
 133:                         kept_lines.append(parsed["final"].strip())
 134:                     continue
 135:             except (json.JSONDecodeError, TypeError, ValueError):
 136:                 pass
 137:             if '"tool"' in stripped or '"function"' in stripped:
 138:                 continue
 139:         kept_lines.append(" ".join(line.split()))
 140: 
 141:     cleaned = "\n".join(kept_lines).strip()
 142:     if cleaned.startswith("{") or cleaned.startswith("["):
 143:         try:
 144:             parsed_all = json.loads(cleaned)
 145:             if isinstance(parsed_all, dict) and "final" in parsed_all:
 146:                 cleaned = str(parsed_all["final"]).strip()
 147:             else:
 148:                 return ""
 149:         except (json.JSONDecodeError, TypeError, ValueError):
 150:             if any(tok in cleaned for tok in ('"tool"', '"args"', '"function"', '"tool_input"')):
 151:                 return ""
 152: 
 153:     return cleaned
 154: 
 155: 
 156: # ─── Routing Tier Enum ────────────────────────────────────────────────────────
 157: 
 158: 
 159: class RouteTier(str, Enum):
 160:     CHAT_ONLY = "chat_only"  # Response AI only, streamed
 161:     DETERMINISTIC = "deterministic"  # Direct tool call, no LLM
 162:     PLANNER = "planner"  # Full ReAct loop
 163: 
 164: 
 165: # ─── Three-Tier Router ────────────────────────────────────────────────────────
 166: 
 167: # Patterns that map directly to tools without LLM
 168: DETERMINISTIC_PATTERNS: List[Tuple[str, str, Dict[str, Any]]] = [
 169:     (r"^open\s+(notepad|editor)$", "open_application", {"name": "notepad"}),
 170:     (r"^open\s+(calculator|calc)$", "open_application", {"name": "calculator"}),
 171:     (r"^open\s+(paint|mspaint)$", "open_application", {"name": "paint"}),
 172:     (
 173:         r"^open\s+(explorer|file explorer|files)$",
 174:         "open_application",
 175:         {"name": "explorer"},
 176:     ),
 177:     (r"^open\s+(cmd|command prompt|terminal)$", "open_application", {"name": "cmd"}),
 178:     (r"^open\s+(powershell)$", "open_application", {"name": "powershell"}),
 179:     (r"^open\s+(settings)$", "open_application", {"name": "settings"}),
 180:     (r"^launch\s+(\w+)$", "open_application", {"name": r"\1"}),
 181:     (r"^start\s+(\w+)$", "open_application", {"name": r"\1"}),
 182: ]
 183: 
 184: _COMPILED_DETERMINISTIC = [
 185:     (re.compile(p, re.IGNORECASE), tool, args)
 186:     for p, tool, args in DETERMINISTIC_PATTERNS
 187: ]
 188: 
 189: # Chat-only patterns (greetings, farewells, thanks, banter, jokes, casual chat — never hijack tool/research/task prompts)
 190: CHAT_ONLY_PATTERNS = [
 191:     r"^(?:hello|hi|hey|yo|sup|hiya)(?:\s+(?:there|nexus|assistant|buddy|friend))?[\s!.,?]*$",
 192:     r"^good\s+(?:morning|evening|afternoon|night)(?:\s+nexus)?[\s!.,?]*$",
 193:     r"^(?:how\s+are\s+you(?:\s+doing)?|what'?s\s+up|how'?s\s+it\s+going|how'?s\s+your\s+day)(?:\s+today)?[\s!.,?]*$",
 194:     r"^(?:thanks|thank\s+you)(?:\s+(?:for\s+your\s+help|very\s+much|so\s+much|a\s+lot))?[\s!.,?]*$",
 195:     r"^(?:bye|goodbye|see\s+you(?:\s+later)?|see\s+ya|catch\s+you\s+later|nice\s+to\s+meet(?:\s+you)?|have\s+a\s+(?:good|great)\s+(?:day|night|one)|take\s+care)[\s!.,?]*$",
 196:     r"^(?:who\s+are\s+you|what\s+can\s+you\s+do|help)[\s!.,?]*$",
 197:     r"^(?:tell\s+me\s+(?:a\s+)?(?:joke|story|fun\s+fact|riddle)|make\s+me\s+laugh|roast\s+me|motivate\s+me|cheer\s+me\s+up|compliment\s+me|sing\s+(?:me\s+)?a\s+song)[\s!.,?]*$",
 198:     r"^(?:give\s+me\s+(?:some\s+)?advice|let'?s\s+chat|talk\s+to\s+me|i'?m\s+bored|you'?re\s+(?:funny|awesome|cool|great|smart|hilarious))[\s!.,?]*$",
 199:     r"^(?:are\s+you\s+(?:there|awake|ready|alive|happy|bored|real)|what'?s\s+your\s+favorite\s+\w+|do\s+you\s+like\s+\w+)[\s!.,?]*$",
 200:     r"^i\s+(?:had\s+a|am\s+feeling|feel|am)\s+(?:good|great|bad|rough|tired|bored|happy|sad|excited|stressed)(?:\s+day|\s+today)?[\s!.,?]*$",
 201: ]
 202: 
 203: _COMPILED_CHAT_ONLY = [re.compile(p, re.IGNORECASE) for p in CHAT_ONLY_PATTERNS]
 204: 
 205: _WAKE_PREFIX_RE = re.compile(
 206:     r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)(?:[\s,!.:;?]+|$)",
 207:     re.IGNORECASE,
 208: )
 209: 
 210: 
 211: def _strip_wake_prefixes(user_input: str) -> str:
 212:     """Strip one or more leading wake-word / filler prefixes (e.g. 'Hey Nexus. Hey Nexus ...')."""
 213:     text = (user_input or "").strip()
 214:     while text:
 215:         updated = _WAKE_PREFIX_RE.sub("", text, count=1).strip()
 216:         if updated == text:
 217:             break
 218:         text = updated
 219:     return text
 220: 
 221: # Response AI system prompt (Chat-Only path)
 222: RESPONSE_AI_SYSTEM_PROMPT = (
 223:     build_voice_persona_prompt("chat")
 224:     + "\nNever claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab.\n"
 225:     + "If asked what AI model you are using, directly state the active model name and backend from the runtime info below.\n"
 226:     + "Never mention tools, function names, JSON, internal steps, or technical details."
 227: )
 228: 
 229: 
 230: def route_request(
 231:     user_input: str,
 232: ) -> Tuple[RouteTier, Optional[str], Optional[Dict[str, Any]]]:
 233:     """Three-tier router: returns (tier, tool_name, tool_args) or (tier, None, None)."""
 234:     stripped = _strip_wake_prefixes(user_input)
 235:     if not stripped:
 236:         return RouteTier.CHAT_ONLY, None, None
 237:     text = stripped.lower()
 238: 
 239:     # Tier 1: Chat-only (greetings, small talk)
 240:     for pattern in _COMPILED_CHAT_ONLY:
 241:         if pattern.search(text):
 242:             return RouteTier.CHAT_ONLY, None, None
 243: 
 244:     # Tier 2: Deterministic commands (direct tool mapping + ReflexRouter fast-path)
 245:     for pattern, tool_name, default_args in _COMPILED_DETERMINISTIC:
 246:         match = pattern.search(text)
 247:         if match:
 248:             args = dict(default_args)
 249:             for key, value in args.items():
 250:                 if (
 251:                     isinstance(value, str)
 252:                     and value.startswith("\\")
 253:                     and value[1:].isdigit()
 254:                 ):
 255:                     group_idx = int(value[1:])
 256:                     if group_idx <= len(match.groups()):
 257:                         args[key] = match.group(group_idx)
 258:             return RouteTier.DETERMINISTIC, tool_name, args
 259: 
 260:     try:
 261:         from nexus_brain.reflex_router import ReflexRouter, split_clauses
 262: 
 263:         clauses = split_clauses(stripped)
 264:         reflex_hits = ReflexRouter().route(stripped)
 265:         # Allow deterministic path for a single clause, or for a multi-clause chain
 266:         # ONLY when every clause matched a reflex (ReflexRouter returns [] on any miss).
 267:         if reflex_hits and (len(reflex_hits) == 1 or len(reflex_hits) == len(clauses)):
 268:             if len(reflex_hits) == 1:
 269:                 hit = reflex_hits[0]
 270:                 args = dict(hit.tool_args)
 271:                 if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
 272:                     args["name"] = args.pop("app_name")
 273:                 return RouteTier.DETERMINISTIC, hit.tool_name, args
 274:             # Multi-clause deterministic chain: package as a synthetic batch
 275:             packed = []
 276:             for hit in reflex_hits:
 277:                 args = dict(hit.tool_args)
 278:                 if hit.tool_name == "open_application" and "app_name" in args and "name" not in args:
 279:                     args["name"] = args.pop("app_name")
 280:                 packed.append({"intent": hit.intent, "tool_name": hit.tool_name, "tool_args": args, "clause": hit.clause})
 281:             return RouteTier.DETERMINISTIC, "__reflex_chain__", {"steps": packed}
 282:     except Exception as exc:
 283:         logger.warning("ReflexRouter failed for '%s': %s", stripped[:60], exc, exc_info=True)
 284: 
 285:     # Tier 3: Planner (everything else)
 286:     return RouteTier.PLANNER, None, None
 287: 
 288: 
 289: # ─── Tool Result Templates ──────────────────────────────────────────────────
 290: 
 291: TOOL_SUCCESS_TEMPLATES = {
 292:     "open_application": "Opened {name}.",
 293:     "desktop_automation": "Done.",
 294:     "clipboard_manager": "Copied to clipboard.",
 295:     "system_monitor": "{result}",
 296:     "file_manager": "Done.",
 297: }
 298: 
 299: TOOL_FAILURE_TEMPLATES = {
 300:     "open_application": "Couldn't open {name}. {error}",
 301:     "desktop_automation": "Action failed: {error}",
 302:     "clipboard_manager": "Clipboard error: {error}",
 303:     "system_monitor": "Couldn't get system info: {error}",
 304:     "file_manager": "File operation failed: {error}",
 305: }
 306: 
 307: 
 308: # ─── Agent Orchestrator ──────────────────────────────────────────────────────
 309: 
 310: 
 311: @dataclass
 312: class AgentOrchestrator:
 313:     """
 314:     Three-tier request orchestrator using the unified LLMRouter ReAct loop.
 315:     """
 316: 
 317:     _settings: Any = field(default_factory=get_settings)
 318:     _audit_logger: Any = field(default_factory=get_audit_logger)
 319:     _agent_executor_val: Any = field(default=None, init=False, repr=False)
 320:     _tool_executor: Any = field(default=None, init=False)
 321:     _llm_router: Any = field(default=None, init=False)
 322:     _output_queue: Optional[asyncio.Queue] = field(default=None, init=False)
 323:     _progress_queue: Optional[asyncio.Queue] = field(default=None, init=False)
 324:     _event_bus: Any = field(default_factory=get_event_bus)
 325: 
 326:     # Concurrency control
 327:     _run_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
 328:     _max_concurrent_runs: int = 3
 329:     _active_runs: int = 0
 330: 
 331:     def __post_init__(self):
 332:         self._init_agent()
 333: 
 334:     def _build_runtime_identity_note(self) -> str:
 335:         """Provide factual runtime context (active model & provider) without canned answers."""
 336:         info: Dict[str, Any] = {}
 337:         if self._llm_router and hasattr(self._llm_router, "get_active_model_info"):
 338:             try:
 339:                 res = self._llm_router.get_active_model_info(role="planner")
 340:                 if isinstance(res, dict):
 341:                     info = res
 342:             except Exception as exc:
 343:                 logger.debug("Runtime identity note lookup failed: %s", exc)
 344:                 info = {}
 345:         active_model = info.get("active_model") or getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b")
 346:         active_provider = info.get("active_provider") or ("groq" if os.environ.get("GROQ_API_KEY") or getattr(self._settings, "GROQ_API_KEY", None) else "ollama")
 347:         return f"\n\n[Runtime: model={active_model}, provider={active_provider}, platform={sys.platform}]"
 348: 
 349:     def _init_agent(self):
 350:         """Wire the shared router and registry-backed tool execution."""
 351:         registry = get_tool_registry()
 352:         if registry.tool_count() == 0:
 353:             registry.load_builtin_tools()
 354: 
 355:         from nexus_brain.llm_router import get_llm_router
 356: 
 357:         self._llm_router = get_llm_router()
 358:         self._tts_engine = get_tts_engine()
 359: 
 360:         async def tool_executor(
 361:             tool_name: str, tool_input: Dict[str, Any], is_ui: bool
 362:         ) -> str:
 363:             try:
 364:                 result = await registry.execute(tool_name, tool_input, is_ui)
 365:                 return result
 366:             except Exception as e:
 367:                 logger.error(f"Tool execution failed for '{tool_name}': {e}", exc_info=True)
 368:                 return json.dumps({"success": False, "error": str(e)})
 369: 
 370:         self._tool_executor = tool_executor
 371: 
 372:     @property
 373:     def _agent_executor(self) -> Any:
 374:         return self._agent_executor_val
 375: 
 376:     @_agent_executor.setter
 377:     def _agent_executor(self, value: Any) -> None:
 378:         # Retain this injection point for existing tests and custom adapters.
 379:         self._agent_executor_val = value
 380: 
 381:     def set_queues(
 382:         self,
 383:         output_queue: asyncio.Queue,
 384:         progress_queue: asyncio.Queue,
 385:     ) -> None:
 386:         self._output_queue = output_queue
 387:         self._progress_queue = progress_queue
 388:         self._event_bus.set_queues(output_queue, progress_queue)
 389: 
 390:     def set_tool_executor(self, executor):
 391:         """Set a custom tool executor (for testing)."""
 392:         self._tool_executor = executor
 393: 
 394:     def set_tts_engine(self, engine) -> None:
 395:         """Attach the shared TTS engine (the same instance the overlay uses)."""
 396:         if engine is not None:
 397:             self._tts_engine = engine
 398: 
 399:     async def run(
 400:         self,
 401:         user_input: str,
 402:         session_context: Optional[Dict[str, Any]] = None,
 403:         input_type: str = "text",
 404:     ) -> NexusState:
 405:         """
 406:         Run a complete agent cycle from input to response.
 407:         """
 408:         cleaned_input = user_input.strip() if isinstance(user_input, str) else ""
 409:         tracer = get_tracer()
 410:         trace = tracer.start_request(input_type=input_type, user_input=cleaned_input)
 411:         request_id = trace.request_id
 412: 
 413:         if not cleaned_input:
 414:             logger.warning("Handoff[input->orchestrator] rejected empty user_input (req=%s, source=%s)", request_id, input_type)
 415:             err_msg = "Please provide a message or command."
 416:             state = create_initial_state(user_input="", session_id=request_id, input_type=input_type)
 417:             state["route_tier"] = "error"
 418:             state["final_response"] = err_msg
 419:             state["intent"] = "error"
 420:             state["llm_calls"] = 0
 421:             await emit_ui_text_final(request_id, err_msg, intent="error")
 422:             await emit_ui_state(UIState.IDLE, "Ready", request_id)
 423:             tracer.end_request()
 424:             return state
 425: 
 426:         logger.info("Handoff[input->orchestrator] req=%s source=%s chars=%d", request_id, input_type, len(cleaned_input))
 427:         # Emit user message event
 428:         await emit_user_message(request_id, cleaned_input, source=input_type)
 429: 
 430:         # Concurrency control
 431:         async with self._run_lock:
 432:             while self._active_runs >= self._max_concurrent_runs:
 433:                 await asyncio.sleep(0.1)
 434:             self._active_runs += 1
 435: 
 436:         try:
 437:             # Create initial state
 438:             working_memory = (
 439:                 session_context.get("working_memory", []) if session_context else []
 440:             )
 441:             conversation_history = (
 442:                 session_context.get("history", []) if session_context else []
 443:             )
 444:             thread_id = (
 445:                 session_context.get("thread_id") if session_context else None
 446:             ) or request_id
 447: 
 448:             state = create_initial_state(
 449:                 user_input=cleaned_input,
 450:                 session_id=thread_id,
 451:                 input_type=input_type,
 452:                 working_memory=working_memory,
 453:                 conversation_history=conversation_history,
 454:             )
 455:             self._current_request_id = request_id
 456: 
 457:             # 3-Tier Fast Routing: Chat-Only -> Deterministic/Reflex -> Full ReAct Planner
 458:             tier, tool_name, tool_args = route_request(cleaned_input)
 459:             tracer.mark("routed", tier=tier.value)
 460:             state["route_tier"] = tier.value
 461:             logger.info("Handoff[orchestrator->route] req=%s tier=%s tool=%s", request_id, tier.value, tool_name or "-")
 462: 
 463:             if tier is RouteTier.CHAT_ONLY:
 464:                 result = await self._run_chat_only_path(state, request_id, tracer)
 465:             elif tier is RouteTier.DETERMINISTIC and tool_name:
 466:                 result = await self._run_deterministic_path(
 467:                     state, request_id, tracer, tool_name, tool_args or {}
 468:                 )
 469:             else:
 470:                 await emit_ui_state(UIState.THINKING, "Thinking...", request_id)
 471:                 result = await self._run_planner_path(state, request_id, tracer, cleaned_input)
 472: 
 473:             if isinstance(result, dict):
 474:                 state["final_response"] = result.get("final_response", "Task completed.")
 475:                 state["intent"] = result.get("intent", "general")
 476:                 state["llm_calls"] = result.get("llm_calls", 1)
 477:             state["final_response"] = sanitize_assistant_output(state.get("final_response", "")) or state.get("final_response", "")
 478:             state["total_duration_ms"] = (
 479:                 time.perf_counter() - trace.spans[0].start_ns / 1_000_000_000
 480:             ) * 1000
 481:             tracer.set_routed_intent(state.get("intent", "general"))
 482:             tracer.end_request()
 483: 
 484:             # Fire-and-forget durable fact extraction for meaningful non-deterministic turns
 485:             if tier is not RouteTier.DETERMINISTIC and len(cleaned_input) >= 8:
 486:                 final_txt = str(state.get("final_response") or "").strip()
 487:                 if final_txt and "couldn't reach" not in final_txt.lower():
 488:                     self._schedule_fact_extraction(cleaned_input, final_txt)
 489: 
 490:             return state
 491: 
 492:         finally:
 493:             async with self._run_lock:
 494:                 self._active_runs = max(0, self._active_runs - 1)
 495: 
 496:     # ── Helper Methods ──────────────────────────────────────────────────────
 497: 
 498:     def _local_clock_response(self, tool_args: Optional[Dict[str, Any]] = None) -> str:
 499:         """Fast local time/date response (no tools, no LLM)."""
 500:         args = dict(tool_args or {})
 501:         mode = str(args.get("mode") or "time").lower()
 502:         try:
 503:             return format_fast_reply("__local_clock__", {"mode": mode}, None)
 504:         except Exception:
 505:             from datetime import datetime
 506:             now = datetime.now()
 507:             if mode == "date":
 508:                 return now.strftime("It's %A, %B %d, %Y.")
 509:             if mode == "datetime":
 510:                 return now.strftime("It's %A, %B %d, %Y at %I:%M %p.").replace(" 0", " ")
 511:             return now.strftime("It's %I:%M %p.").lstrip("0").replace(" 0", " ")
 512: 
 513:     def _build_persistent_memory_block(self, query: str, max_tokens: int = 250) -> str:
 514:         """
 515:         Load a compact persistent memory snippet (capped at ~250 tokens) from
 516:         UserProfileStore (`recall` + `USER.md`) and KnowledgeGraphMemory search hits.
 517:         """
 518:         sections: List[str] = []
 519:         try:
 520:             from nexus_memory.user_profile import get_user_profile
 521: 
 522:             profile = get_user_profile()
 523:             facts = profile.recall(limit=8)
 524:             if facts:
 525:                 sections.append("Remembered user facts: " + "; ".join(str(f) for f in facts[:8]))
 526:             md_text = (profile.read_profile() or "").strip()
 527:             if md_text:
 528:                 md_lines = [
 529:                     ln.strip("- ").strip()
 530:                     for ln in md_text.splitlines()
 531:                     if ln.strip() and not ln.strip().startswith("#")
 532:                 ]
 533:                 if md_lines:
 534:                     sections.append("User profile: " + "; ".join(md_lines[:6]))
 535:         except Exception as exc:
 536:             logger.debug("UserProfileStore recall skipped: %s", exc)
 537: 
 538:         try:
 539:             q_terms = [w for w in re.findall(r"[A-Za-z0-9_]{3,}", query or "") if len(w) >= 3]
 540:             if q_terms:
 541:                 from nexus_memory.knowledge_graph import get_knowledge_graph
 542: 
 543:                 kg = get_knowledge_graph()
 544:                 hits: List[str] = []
 545:                 seen_ids = set()
 546:                 for term in q_terms[:3]:
 547:                     for item in kg.search(term, top_k=3):
 548:                         eid = item.get("key") or item.get("entity_id")
 549:                         if eid in seen_ids:
 550:                             continue
 551:                         seen_ids.add(eid)
 552:                         meta = item.get("metadata") or {}
 553:                         name = meta.get("name") or item.get("name") or eid
 554:                         etype = meta.get("entity_type") or item.get("entity_type") or "concept"
 555:                         summary = item.get("content") or (item.get("properties") or {}).get("content") or ""
 556:                         label = f"{name} ({etype})"
 557:                         hits.append(f"{label}: {str(summary)[:80]}" if summary else label)
 558:                         if len(hits) >= 4:
 559:                             break
 560:                     if len(hits) >= 4:
 561:                         break
 562:                 if hits:
 563:                     sections.append("Knowledge graph context: " + "; ".join(hits))
 564:         except Exception as exc:
 565:             logger.debug("KnowledgeGraphMemory search skipped: %s", exc)
 566: 
 567:         if not sections:
 568:             return ""
 569: 
 570:         block = "\n".join(sections)
 571:         max_chars = max(200, int(max_tokens) * 4)
 572:         if len(block) > max_chars:
 573:             block = block[: max_chars - 3].rstrip() + "..."
 574:         return f"\n\n[Persistent Memory]\n{block}"
 575: 
 576:     def _schedule_fact_extraction(self, user_input: str, final_response: str) -> None:
 577:         """Fire non-blocking durable fact extraction after response/TTS start."""
 578:         try:
 579:             loop = asyncio.get_running_loop()
 580:             loop.create_task(self._extract_and_store_facts(user_input, final_response))
 581:         except RuntimeError:
 582:             pass
 583: 
 584:     async def _extract_and_store_facts(self, user_input: str, final_response: str) -> None:
 585:         """Extract durable non-secret user facts in background and store in UserProfileStore."""
 586:         try:
 587:             from nexus_memory.fact_extractor import FactExtractor
 588:             from nexus_memory.user_profile import get_user_profile
 589:             from nexus_tools.security_guard import looks_secret
 590: 
 591:             facts = await FactExtractor().extract_async(user_input, final_response)
 592:             if not facts:
 593:                 return
 594:             profile = get_user_profile()
 595:             for fact in facts:
 596:                 if fact and not looks_secret(fact):
 597:                     profile.remember(fact)
 598:         except asyncio.CancelledError:
 599:             pass
 600:         except Exception as exc:
 601:             logger.debug("Background fact extraction error: %s", exc)
 602: 
 603:     async def _run_chat_only_path(
 604:         self, state: NexusState, request_id: str, tracer
 605:     ) -> None:
 606:         """Fast path: stream response AI + sentence-streaming TTS with persistent memory."""
 607:         await emit_ui_state(UIState.THINKING, "Generating response...", request_id)
 608:         tracer.mark("llm_request_sent")
 609: 
 610:         user_msg = str(state.get("user_input", "")).strip()
 611:         if not user_msg:
 612:             raise ValueError("Handoff[orchestrator->llm_router] refused empty user message")
 613: 
 614:         memory_block = self._build_persistent_memory_block(user_msg, max_tokens=250)
 615:         system_prompt = (
 616:             build_voice_persona_prompt("chat")
 617:             + "\nNever claim to be developed by Alibaba Group, Tongyi Lab, OpenAI, or another third-party lab."
 618:             + "\nIf asked what AI model you are using, directly state the active model name and backend from the runtime info below."
 619:             + "\nNever mention tools, function names, JSON, internal steps, or technical details."
 620:             + self._build_runtime_identity_note()
 621:             + memory_block
 622:         )
 623: 
 624:         messages = [
 625:             {"role": "system", "content": system_prompt},
 626:         ]
 627:         for msg in (state.get("conversation_history") or [])[-8:]:
 628:             if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
 629:                 messages.append({"role": msg["role"], "content": str(msg["content"])})
 630:         messages.append({"role": "user", "content": user_msg})
 631:         logger.debug("Handoff[chat_only->llm_router] req=%s msgs=%d", request_id, len(messages))
 632: 
 633:         first_token = True
 634:         full_content = ""
 635:         sentence_buf = ""
 636:         engine = getattr(self, "_tts_engine", None) or get_tts_engine()
 637:         self._tts_engine = engine
 638:         tts_stream_gen = 0
 639:         if getattr(self._settings, "ENABLE_TTS", True) and callable(getattr(engine, "begin_sentence_stream", None)):
 640:             candidate_gen = engine.begin_sentence_stream()
 641:             if isinstance(candidate_gen, int) and not isinstance(candidate_gen, bool) and candidate_gen > 0:
 642:                 tts_stream_gen = candidate_gen
 643:         enqueued_any_tts = False
 644:         stream_ended = False
 645:         stream_failed = False
 646: 
 647:         try:
 648:             try:
 649:                 async for token in self._llm_router.stream(
 650:                     messages,
 651:                     role="voice",
 652:                     temperature=get_conversational_temperature(),
 653:                     max_tokens=500,
 654:                 ):
 655:                     is_first_emit = first_token
 656:                     if first_token:
 657:                         tracer.mark("first_token")
 658:                         first_token = False
 659:                     full_content += token
 660:                     if token and not contains_tool_leak(token):
 661:                         await emit_ui_text_delta(request_id, token, is_first=is_first_emit)
 662:                         sentence_buf += token
 663:                         if tts_stream_gen:
 664:                             ready, sentence_buf = extract_ready_sentences(sentence_buf, min_chunk_chars=8, flush_all=False)
 665:                             for sent in ready:
 666:                                 clean_sent = sanitize_assistant_output(
 667:                                     self._scrub_model_identity_leaks(sent, user_msg)
 668:                                 )
 669:                                 if clean_sent and engine.enqueue_sentence(clean_sent, gen_id=tts_stream_gen):
 670:                                     if not enqueued_any_tts:
 671:                                         await emit_ui_state(UIState.SPEAKING, "Speaking...", request_id)
 672:                                     enqueued_any_tts = True
 673:             except Exception:
 674:                 stream_failed = True
 675:                 raise
 676: 
 677:             clean_final = sanitize_assistant_output(
 678:                 self._scrub_model_identity_leaks(full_content, user_msg)
 679:             )
 680:             tracer.mark("ui_rendered")
 681:             await emit_ui_text_final(request_id, clean_final, intent="chat")
 682: 
 683:             if tts_stream_gen:
 684:                 if sentence_buf.strip():
 685:                     tail_clean = sanitize_assistant_output(
 686:                         self._scrub_model_identity_leaks(sentence_buf, user_msg)
 687:                     )
 688:                     if tail_clean and engine.enqueue_sentence(tail_clean, gen_id=tts_stream_gen):
 689:                         enqueued_any_tts = True
 690:                 elif not enqueued_any_tts and clean_final:
 691:                     if engine.enqueue_sentence(clean_final, gen_id=tts_stream_gen):
 692:                         enqueued_any_tts = True
 693:                 engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
 694:                 stream_ended = True
 695:             elif clean_final:
 696:                 await self._speak_response(clean_final)
 697:         finally:
 698:             if tts_stream_gen and not stream_ended:
 699:                 if stream_failed and callable(getattr(engine, "_stop_current", None)):
 700:                     engine._stop_current()
 701:                 elif callable(getattr(engine, "end_sentence_stream", None)):
 702:                     engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
 703:                 stream_ended = True
 704: 
 705:         if not (
 706:             enqueued_any_tts
 707:             or (engine and callable(getattr(engine, "is_speaking", None)) and engine.is_speaking())
 708:         ):
 709:             await emit_ui_state(UIState.IDLE, "Ready", request_id)
 710: 
 711:         # Update state
 712:         state["final_response"] = clean_final
 713:         state["intent"] = "chat"
 714:         state["llm_calls"] = 1
 715: 
 716:     async def _run_deterministic_path(
 717:         self,
 718:         state: NexusState,
 719:         request_id: str,
 720:         tracer,
 721:         tool_name: str,
 722:         tool_args: Dict[str, Any],
 723:     ) -> Dict[str, Any]:
 724:         """Execute a known command (or multi-clause deterministic chain) without LLM."""
 725:         # Multi-clause chain: execute sequentially with 0 LLM calls.
 726:         if tool_name == "__reflex_chain__":
 727:             steps = list((tool_args or {}).get("steps") or [])
 728:             await emit_ui_state(UIState.THINKING, f"Running {len(steps)} quick actions...", request_id)
 729:             results = []
 730:             opened_app = False
 731:             for step in steps:
 732:                 s_tool = str(step.get("tool_name") or "")
 733:                 s_args = dict(step.get("tool_args") or {})
 734:                 # Smart settle delay: after opening an app, give the window a moment
 735:                 # before sending hotkeys/typing to it.
 736:                 if opened_app and s_tool in {"desktop_automation", "window_manager"}:
 737:                     await asyncio.sleep(0.35)
 738:                 tracer.mark("tool_call", tool=s_tool)
 739:                 if s_tool == "__local_clock__":
 740:                     mode = str((s_args or {}).get("mode") or "time").lower()
 741:                     txt = self._local_clock_response({"mode": mode})
 742:                     res = SimpleNamespace(
 743:                         success=True, result=txt, error=None, verified=True
 744:                     )
 745:                 else:
 746:                     res = await self._execute_tool_verified(request_id, s_tool, s_args)
 747:                 ok = bool(getattr(res, "success", False))
 748:                 results.append({"tool": s_tool, "ok": ok, "error": getattr(res, "error", None)})
 749:                 if s_tool == "open_application" and ok:
 750:                     opened_app = True
 751:                     # small extra settle for freshly launched app window focus
 752:                     await asyncio.sleep(0.15)
 753:                 if not ok:
 754:                     # stop chain on failure; report clearly
 755:                     break
 756: 
 757:             all_ok = all(r["ok"] for r in results) and len(results) == len(steps)
 758:             # Build one concise combined reply (spoken after execution)
 759:             if all_ok:
 760:                 names = []
 761:                 for s in steps:
 762:                     t = s.get("tool_name")
 763:                     a = s.get("tool_args") or {}
 764:                     if t == "open_application":
 765:                         n = a.get("name") or a.get("app_name") or "app"
 766:                         if isinstance(n, str) and n.startswith("__url__"):
 767:                             try:
 768:                                 from urllib.parse import urlparse
 769:                                 n = urlparse(n.replace("__url__", "", 1)).netloc or "site"
 770:                             except Exception:
 771:                                 n = "site"
 772:                         names.append(f"opened {n}")
 773:                     elif t == "desktop_automation" and a.get("action") == "hotkey":
 774:                         k = str(a.get("text", "")).lower()
 775:                         names.append({"ctrl+n": "new note", "ctrl+t": "new tab", "ctrl+w": "closed tab", "alt+f4": "closed window", "alt+tab": "switched window"}.get(k, f"pressed {k}"))
 776:                     elif t == "desktop_automation" and a.get("action") in ("type", "paste"):
 777:                         txt = str(a.get("text", ""))
 778:                         names.append(f"typed '{txt[:40]}{'...' if len(txt) > 40 else ''}'")
 779:                     elif t == "window_manager":
 780:                         names.append(str(a.get('action', 'window action')).replace('_', ' '))
 781:                     elif t == "__local_clock__":
 782:                         pass
 783:                     else:
 784:                         names.append(s.get("intent") or t)
 785:                 if names:
 786:                     seen = set()
 787:                     compact = []
 788:                     for n in names:
 789:                         if n not in seen:
 790:                             compact.append(n)
 791:                             seen.add(n)
 792:                     response = "Done - " + ", then ".join(compact[:4]) + "."
 793:                 else:
 794:                     response = "Done."
 795:             else:
 796:                 failed = next((r for r in results if not r["ok"]), None)
 797:                 if failed:
 798:                     response = f"I handled part of that, but {failed['tool']} failed{': ' + str(failed.get('error')) if failed.get('error') else ''}."
 799:                 else:
 800:                     response = "I couldn't finish that chain."
 801: 
 802:             response = sanitize_assistant_output(response) or "Done."
 803:             await emit_ui_text_final(request_id, response, intent="command")
 804:             # Speak AFTER chain execution (non-blocking so audio never delays execution)
 805:             asyncio.create_task(self._speak_response(response))
 806:             await emit_ui_state(UIState.IDLE, "Ready", request_id)
 807:             return {"final_response": response, "intent": "command", "llm_calls": 0}
 808: 
 809:         await emit_ui_state(UIState.THINKING, f"Running {tool_name}...", request_id)
 810: 
 811:         tracer.mark("tool_call", tool=tool_name)
 812:         if tool_name == "__local_clock__":
 813:             # Handle locally (no registry tool)
 814:             mode = str((tool_args or {}).get("mode") or "time").lower()
 815:             txt = self._local_clock_response({"mode": mode})
 816:             result = SimpleNamespace(
 817:                 success=True, result=txt, error=None, verified=True
 818:             )
 819:         else:
 820:             result = await self._execute_tool_verified(request_id, tool_name, tool_args)
 821: 
 822:         if result.success:
 823:             if tool_name == "__local_clock__":
 824:                 response = self._local_clock_response(tool_args)
 825:             else:
 826:                 try:
 827:                     response = format_fast_reply(tool_name, tool_args, result.result)
 828:                 except Exception:
 829:                     tmpl = TOOL_SUCCESS_TEMPLATES.get(tool_name, "Done.")
 830:                     try:
 831:                         response = tmpl.format(
 832:                             **tool_args, result=result.result or ""
 833:                         )
 834:                     except (KeyError, IndexError):
 835:                         response = f"Done. {result.result or ''}".strip()
 836:         else:
 837:             tmpl = TOOL_FAILURE_TEMPLATES.get(tool_name, "Error: {error}")
 838:             try:
 839:                 response = tmpl.format(
 840:                     **tool_args, error=result.error or "Unknown error"
 841:                 )
 842:             except (KeyError, IndexError):
 843:                 response = f"Error: {result.error}"
 844: 
 845:         response = sanitize_assistant_output(response) or "Done."
 846:         await emit_ui_text_final(request_id, response, intent="command")
 847:         await self._speak_response(response)
 848:         await emit_ui_state(UIState.IDLE, "Ready", request_id)
 849: 
 850:         return {
 851:             "final_response": response,
 852:             "intent": "command",
 853:             "llm_calls": 0,
 854:         }
 855: 
 856:     async def _execute_tool_verified(
 857:         self,
 858:         request_id: str,
 859:         tool_name: str,
 860:         tool_args: Dict[str, Any],
 861:     ) -> ToolResult:
 862:         """Execute tool and verify effect (for deterministic path)."""
 863:         start = time.perf_counter()
 864: 
 865:         await emit_tool_call(request_id, tool_name, tool_args, False)
 866: 
 867:         try:
 868:             if self._tool_executor is None:
 869:                 raise RuntimeError("Tool executor not set")
 870: 
 871:             output = await self._tool_executor(tool_name, tool_args, False)
 872: 
 873:             ok_out, err_msg = is_tool_output_success(output)
 874:             parsed: Any = None
 875:             if isinstance(output, dict):
 876:                 parsed = output
 877:             else:
 878:                 try:
 879:                     parsed = json.loads(output)
 880:                 except (json.JSONDecodeError, TypeError):
 881:                     parsed = None
 882: 
 883:             if isinstance(parsed, dict):
 884:                 success = bool(ok_out)
 885:                 result_data = parsed.get("result", parsed.get("error", output))
 886:                 verified = bool(parsed.get("verified", False))
 887:                 verification_detail = parsed.get("verification_detail", "")
 888:                 error_out = parsed.get("error") or err_msg if not success else None
 889:             else:
 890:                 success = bool(ok_out)
 891:                 result_data = output
 892:                 verified = False
 893:                 verification_detail = ""
 894:                 error_out = err_msg if not success else None
 895: 
 896:             duration_ms = (time.perf_counter() - start) * 1000
 897:             await emit_tool_result(request_id, tool_name, success, str(output)[:500], duration_ms)
 898: 
 899:             return ToolResult(
 900:                 request_id=request_id,
 901:                 tool_name=tool_name,
 902:                 success=success,
 903:                 result=result_data,
 904:                 error=error_out,
 905:                 duration_ms=duration_ms,
 906:                 verified=verified,
 907:                 verification_detail=verification_detail,
 908:             )
 909: 
 910:         except Exception as e:
 911:             duration_ms = (time.perf_counter() - start) * 1000
 912:             logger.error("_execute_tool_verified failed for '%s': %s", tool_name, e, exc_info=True)
 913:             await emit_tool_result(request_id, tool_name, False, str(e)[:500], duration_ms)
 914:             return ToolResult(
 915:                 request_id=request_id,
 916:                 tool_name=tool_name,
 917:                 success=False,
 918:                 error=f"{type(e).__name__}: {e}",
 919:                 duration_ms=duration_ms,
 920:             )
 921: 
 922:     async def _speak_response(self, text: str) -> None:
 923:         """Speak every assistant reply out loud (non-blocking)."""
 924:         if not text or not text.strip():
 925:             return
 926:         engine = getattr(self, "_tts_engine", None) or get_tts_engine()
 927:         self._tts_engine = engine
 928:         try:
 929:             spoken = await engine.say(text.strip())
 930:         except Exception as e:
 931:             logger.warning("TTS failed: %s", e)
 932:             return
 933:         if spoken is False:
 934:             logger.warning(
 935:                 "TTS did not speak the reply (TTS disabled or no audio backend)"
 936:             )
 937: 
 938:     async def _run_planner_path(
 939:         self,
 940:         state: NexusState,
 941:         request_id: str,
 942:         tracer,
 943:         user_input: str,
 944:     ) -> Dict[str, Any]:
 945:         """Run the unified local ReAct loop, with an explicit injected adapter for compatibility."""
 946:         if self._agent_executor is None:
 947:             return await self._run_local_react_path(state, request_id, tracer, user_input)
 948:         # If internet went down after startup, route to offline ReAct loop (Ollama)
 949:         if self._llm_router and hasattr(self._llm_router, "_is_online_fast"):
 950:             try:
 951:                 is_online = await asyncio.to_thread(self._llm_router._is_online_fast)
 952:                 if is_online is False:
 953:                     return await self._run_local_react_path(state, request_id, tracer, user_input)
 954:             except Exception as net_exc:
 955:                 logger.warning("Online connectivity check failed (%s); continuing with ReAct fallback protection", net_exc)
 956: 
 957:         await emit_ui_state(UIState.THINKING, "Processing...", request_id)
 958:         tracer.mark("llm_request_sent")
 959: 
 960:         tts_stream_gen = 0
 961:         stream_ended = False
 962:         try:
 963:             full_content = ""
 964:             last_emitted = ""
 965:             sentence_buf = ""
 966:             first_token = True
 967:             llm_calls = 0
 968: 
 969:             engine = getattr(self, "_tts_engine", None) or get_tts_engine()
 970:             self._tts_engine = engine
 971:             if getattr(self._settings, "ENABLE_TTS", True) and callable(getattr(engine, "begin_sentence_stream", None)):
 972:                 candidate_gen = engine.begin_sentence_stream()
 973:                 if isinstance(candidate_gen, int) and not isinstance(candidate_gen, bool) and candidate_gen > 0:
 974:                     tts_stream_gen = candidate_gen
 975:             enqueued_any_tts = False
 976: 
 977:             mem_block = self._build_persistent_memory_block(user_input, max_tokens=250).strip()
 978:             turn_text = f"{mem_block}\n\nUser request: {user_input}" if mem_block else user_input
 979:             planner_input = [("user", turn_text)]
 980: 
 981:             use_messages_mode = hasattr(self._agent_executor, "get_graph")
 982:             chosen_mode = "messages" if use_messages_mode else "values"
 983: 
 984:             async for chunk in self._agent_executor.astream(
 985:                 {"messages": planner_input},
 986:                 config={
 987:                     "configurable": {"thread_id": state["session_id"]},
 988:                     "recursion_limit": 80,
 989:                 },
 990:                 stream_mode=chosen_mode,
 991:             ):
 992:                 delta = ""
 993:                 if isinstance(chunk, tuple) and len(chunk) == 2:
 994:                     msg_chunk, _meta = chunk
 995:                     msg_type = getattr(msg_chunk, "type", "")
 996:                     if msg_type in ("human", "tool", "system", "ToolMessage"):
 997:                         continue
 998:                     if getattr(msg_chunk, "tool_calls", None) or getattr(msg_chunk, "tool_call_chunks", None):
 999:                         if getattr(msg_chunk, "tool_calls", None):
1000:                             llm_calls += 1
1001:                         continue
1002:                     token_txt = str(getattr(msg_chunk, "content", "") or "")
1003:                     if token_txt and not contains_tool_leak(token_txt) and not full_content and token_txt.lstrip().startswith("{"):
1004:                         continue
1005:                     if token_txt and not contains_tool_leak(token_txt):
1006:                         delta = token_txt
1007:                         full_content += token_txt
1008:                         if first_token:
1009:                             tracer.mark("first_token")
1010:                 elif isinstance(chunk, dict):
1011:                     messages = chunk.get("messages", [])
1012:                     if messages:
1013:                         last_msg = messages[-1]
1014:                         msg_type = getattr(last_msg, "type", None)
1015:                         # Skip user echo, tool outputs, system msgs, and intermediate tool-calling turns
1016:                         if msg_type in ("human", "tool", "system"):
1017:                             continue
1018:                         if getattr(last_msg, "tool_calls", None):
1019:                             llm_calls += 1
1020:                             continue
1021:                         if hasattr(last_msg, "content") and last_msg.content:
1022:                             content = str(last_msg.content)
1023:                             if content and not contains_tool_leak(content) and not content.lstrip().startswith("{"):
1024:                                 if msg_type == "ai":
1025:                                     delta = content[len(last_emitted):] if content.startswith(last_emitted) else content
1026:                                     last_emitted = content
1027:                                     full_content = content
1028:                                     llm_calls += 1
1029:                                 else:
1030:                                     # Compatibility for SimpleNamespace chunks in unit tests
1031:                                     delta = content
1032:                                     full_content += content
1033: 
1034:                 if delta:
1035:                     is_first_emit = first_token
1036:                     if first_token:
1037:                         tracer.mark("first_token")
1038:                         first_token = False
1039:                     await emit_ui_text_delta(
1040:                         request_id, delta, is_first=is_first_emit
1041:                     )
1042:                     sentence_buf += delta
1043:                     if tts_stream_gen:
1044:                         ready, sentence_buf = extract_ready_sentences(sentence_buf, min_chunk_chars=8, flush_all=False)
1045:                         for sent in ready:
1046:                             clean_sent = sanitize_assistant_output(
1047:                                 self._scrub_model_identity_leaks(sent, user_input)
1048:                             )
1049:                             if clean_sent and engine.enqueue_sentence(clean_sent, gen_id=tts_stream_gen):
1050:                                 if not enqueued_any_tts:
1051:                                     await emit_ui_state(UIState.SPEAKING, "Speaking...", request_id)
1052:                                 enqueued_any_tts = True
1053: 
1054:             if not full_content:
1055:                 full_content = "Task completed."
1056:             full_content = sanitize_assistant_output(
1057:                 self._scrub_model_identity_leaks(full_content, user_input)
1058:             ) or "Task completed."
1059: 
1060:             await emit_ui_text_final(request_id, full_content, intent="general")
1061:             if tts_stream_gen:
1062:                 try:
1063:                     if sentence_buf.strip():
1064:                         tail_clean = sanitize_assistant_output(
1065:                             self._scrub_model_identity_leaks(sentence_buf, user_input)
1066:                         )
1067:                         if tail_clean and engine.enqueue_sentence(tail_clean, gen_id=tts_stream_gen):
1068:                             enqueued_any_tts = True
1069:                     elif not enqueued_any_tts and full_content:
1070:                         if engine.enqueue_sentence(full_content, gen_id=tts_stream_gen):
1071:                             enqueued_any_tts = True
1072:                 finally:
1073:                     engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
1074:                     stream_ended = True
1075:             else:
1076:                 await self._speak_response(full_content)
1077: 
1078:             if not (
1079:                 enqueued_any_tts
1080:                 or (engine and callable(getattr(engine, "is_speaking", None)) and engine.is_speaking())
1081:             ):
1082:                 await emit_ui_state(UIState.IDLE, "Ready", request_id)
1083: 
1084:             return {
1085:                 "final_response": full_content,
1086:                 "intent": "general",
1087:                 "llm_calls": max(1, llm_calls),
1088:             }
1089:         except Exception as e:
1090:             if tts_stream_gen and not stream_ended:
1091:                 if callable(getattr(engine, "_stop_current", None)):
1092:                     engine._stop_current()
1093:                 elif callable(getattr(engine, "end_sentence_stream", None)):
1094:                     engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
1095:                 stream_ended = True
1096:             logger.warning(
1097:                 "Injected planner adapter failed (%s) — falling back to local ReAct loop",
1098:                 e,
1099:             )
1100:             return await self._run_local_react_path(state, request_id, tracer, user_input)
1101:         finally:
1102:             if tts_stream_gen and not stream_ended:
1103:                 engine.end_sentence_stream(gen_id=tts_stream_gen, wait=False)
1104: 
1105:     async def _run_local_react_path(
1106:         self,
1107:         state: NexusState,
1108:         request_id: str,
1109:         tracer,
1110:         user_input: str,
1111:         max_steps: int = 20,
1112:     ) -> Dict[str, Any]:
1113:         """Local-first multi-step ReAct tool-calling loop using LLMRouter + ToolRegistry."""
1114:         from nexus_brain.loop_guard import LoopGuard
1115:         from nexus_brain.conversation_summarizer import get_conversation_summarizer
1116:         from nexus_memory.memory_store import get_memory_store
1117:         try:
1118:             get_memory_store().log_session_event("user", user_input)
1119:         except Exception:
1120:             pass
1121: 
1122:         await emit_ui_state(UIState.THINKING, "Reasoning with tools...", request_id)
1123:         tracer.mark("llm_request_sent")
1124: 
1125:         registry = get_tool_registry()
1126:         guard = LoopGuard()
1127:         summarizer = get_conversation_summarizer()
1128:         try:
1129:             from nexus_config.runtime_spec import load_runtime_spec
1130: 
1131:             top_k = load_runtime_spec().tools_and_memory.tools.retrieval_top_k
1132:         except Exception as spec_exc:
1133:             logger.debug("Using default top_k=6 (runtime_spec unavailable: %s)", spec_exc)
1134:             top_k = 6
1135:         tools_prompt = registry.format_for_prompt(query=user_input, top_k=top_k)
1136: 
1137:         memory_block = self._build_persistent_memory_block(user_input, max_tokens=250)
1138:         sys_prompt = (
1139:             f"{build_voice_persona_prompt('planner')}\n"
1140:             f"{self._build_runtime_identity_note().strip()}"
1141:             f"{memory_block}\n\n"
1142:             "Prefer fast programmatic tools (file_manager, run_system_command powershell, open_application) before clicking around in GUI windows.\n"
1143:             "To see the user's screen, call screen_probe with action='see' or action='find_text'.\n"
1144:             "To automate desktop UI, use desktop_automation (click, type, paste, hotkey, wait, window actions).\n"
1145:             "To fill web forms or automate web pages, use web_tools with browser_ghost actions.\n\n"
1146:             "Available tools:\n"
1147:             f"{tools_prompt}\n\n"
1148:             "To invoke a tool, respond ONLY with JSON:\n"
1149:             '{"tool": "<tool_name>", "args": {<arguments>}}\n'
1150:             "When you have the final answer for the user, respond ONLY with JSON:\n"
1151:             '{"final": "<warm, concise spoken answer — plain text, no markdown, no bullets unless asked>"}\n'
1152:             "Or respond in plain spoken text if no tools are needed."
1153:         )
1154: 
1155:         messages: List[Dict[str, str]] = [
1156:             {"role": "system", "content": sys_prompt},
1157:         ]
1158:         if not str(user_input or "").strip():
1159:             raise ValueError("Handoff[local_react->llm_router] refused empty user_input")
1160:         for msg in (state.get("conversation_history") or [])[-8:]:
1161:             if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
1162:                 messages.append({"role": msg["role"], "content": str(msg["content"])})
1163:         messages.append({"role": "user", "content": user_input})
1164: 
1165:         llm_calls = 0
1166:         final_answer = ""
1167:         nudged = False
1168:         used_tools: List[str] = []
1169: 
1170:         for _ in range(max_steps):
1171:             windowed = guard.compress_context(
1172:                 summarizer.precompress_tool_outputs(messages), max_messages=60
1173:             )
1174:             logger.debug("Handoff[local_react->llm_router] req=%s step_calls=%d msgs=%d", request_id, llm_calls, len(windowed))
1175:             resp = await self._llm_router.generate(
1176:                 messages=windowed,
1177:                 role="planner",
1178:                 temperature=get_planning_temperature(),
1179:                 max_tokens=2048,
1180:             )
1181:             llm_calls += 1
1182: 
1183:             raw = (getattr(resp, "content", "") or "").strip()
1184:             if not getattr(resp, "success", False) or not raw:
1185:                 err = getattr(resp, "error", None) or "No LLM backend available."
1186:                 final_answer = f"I couldn't reach a local or cloud model ({err})."
1187:                 break
1188: 
1189:             parsed = self._extract_json_action(raw)
1190:             if not parsed:
1191:                 text_calls = self._extract_text_tool_calls(raw)
1192:                 if text_calls:
1193:                     parsed = text_calls[0]
1194:             if not parsed:
1195:                 # OpenUltron pattern: if model announces intent ("Let me...") without calling a tool, nudge once.
1196:                 clean_raw = self._scrub_model_identity_leaks(raw, user_input)
1197:                 if not nudged and re.search(
1198:                     r"\b(let me|i'?ll|i will|i'?m going to|i am going to)\b", clean_raw, re.I
1199:                 ):
1200:                     nudged = True
1201:                     messages.append({"role": "assistant", "content": raw})
1202:                     messages.append(
1203:                         {
1204:                             "role": "user",
1205:                             "content": "Go ahead and execute that now using your tools, then report the result.",
1206:                         }
1207:                     )
1208:                     continue
1209:                 final_answer = clean_raw
1210:                 break
1211: 
1212:             if "final" in parsed:
1213:                 final_answer = self._scrub_model_identity_leaks(str(parsed["final"]).strip(), user_input) or "Task completed."
1214:                 break
1215: 
1216:             tool_name = str(parsed.get("tool", "")).strip()
1217:             if tool_name == "python":
1218:                 tool_name = "python_interpreter"
1219:             tool_args = parsed.get("args") or {}
1220:             if not isinstance(tool_args, dict):
1221:                 tool_args = {}
1222: 
1223:             if not tool_name:
1224:                 final_answer = sanitize_assistant_output(self._scrub_model_identity_leaks(raw, user_input))
1225:                 break
1226:             used_tools.append(tool_name)
1227: 
1228:             verdict = guard.check_call(tool_name, json.dumps(tool_args, sort_keys=True))
1229:             if verdict.blocked:
1230:                 messages.append({"role": "assistant", "content": raw})
1231:                 messages.append(
1232:                     {
1233:                         "role": "user",
1234:                         "content": f"[Tool Guard: {tool_name}] LOOP_GUARD_BLOCKED: {verdict.reason} Provide your final answer now.",
1235:                     }
1236:                 )
1237:                 continue
1238: 
1239:             await emit_tool_call(request_id, tool_name, tool_args)
1240:             try:
1241:                 tracer.mark("tool_call", tool=tool_name)
1242:             except Exception as trace_exc:
1243:                 logger.debug("tracer.mark(tool_call) skipped: %s", trace_exc)
1244:             t0 = time.perf_counter()
1245:             ok = False
1246:             tool_out = ""
1247:             try:
1248:                 if self._tool_executor:
1249:                     tool_out = await self._tool_executor(tool_name, tool_args, False)
1250:                 else:
1251:                     tool_out = await registry.execute(tool_name, tool_args, False)
1252:                 ok, _ = is_tool_output_success(tool_out)
1253:             except Exception as exc:
1254:                 logger.error("Local ReAct tool '%s' raised: %s", tool_name, exc, exc_info=True)
1255:                 tool_out = json.dumps({"success": False, "error": str(exc)})
1256:             finally:
1257:                 dur_ms = (time.perf_counter() - t0) * 1000
1258:                 await emit_tool_result(request_id, tool_name, ok, str(tool_out)[:500], dur_ms)
1259: 
1260:             obs = json.dumps(tool_out) if isinstance(tool_out, dict) else str(tool_out)
1261:             if not ok:
1262:                 try:
1263:                     parsed_out = json.loads(obs)
1264:                 except (json.JSONDecodeError, TypeError):
1265:                     parsed_out = None
1266:                 err_str = str(parsed_out.get("error") or obs) if isinstance(parsed_out, dict) else obs
1267:                 if any(k in err_str for k in ("not found in registry", "ModuleNotFoundError", "ImportError", "No module named")):
1268:                     obs += "\n[Self-healing available: use python_interpreter to adapt and resolve this gap.]"
1269:             if verdict.warned:
1270:                 obs = f"[LoopGuard warning: {verdict.reason}]\n{obs}"
1271: 
1272:             messages.append({"role": "assistant", "content": raw})
1273:             messages.append({"role": "user", "content": f"[Tool Result: {tool_name}]\n{obs}"})
1274: 
1275:         if not final_answer:
1276:             final_answer = "Task completed."
1277:         else:
1278:             final_answer = sanitize_assistant_output(
1279:                 self._scrub_model_identity_leaks(final_answer, user_input)
1280:             ) or "Task completed."
1281: 
1282:         await emit_ui_text_final(request_id, final_answer, intent="general")
1283:         try:
1284:             get_memory_store().log_session_event("assistant", final_answer)
1285:         except Exception:
1286:             pass
1287:         await self._speak_response(final_answer)
1288:         await emit_ui_state(UIState.IDLE, "Ready", request_id)
1289:         return {
1290:             "final_response": final_answer,
1291:             "intent": "general",
1292:             "llm_calls": llm_calls,
1293:         }
1294: 
1295:     @staticmethod
1296:     def _extract_text_tool_calls(raw: str) -> List[Dict[str, Any]]:
1297:         """
1298:         Parse XML-like tool calls emitted in text by some open-weight models (OpenUltron pattern):
1299:         `<tool_call><function=name><parameter=k>v</parameter></function></tool_call>`.
1300:         """
1301:         fn_re = re.compile(r"<function=([\w.-]+)>(.*?)</function>", re.S)
1302:         param_re = re.compile(r"<parameter=([\w.-]+)>(.*?)</parameter>", re.S)
1303: 
1304:         def _coerce(val: str) -> Any:
1305:             s = val.strip()
1306:             low = s.lower()
1307:             if low == "true":
1308:                 return True
1309:             if low == "false":
1310:                 return False
1311:             if s.isdigit():
1312:                 return int(s)
1313:             try:
1314:                 if s.startswith("{") or s.startswith("["):
1315:                     return json.loads(s)
1316:             except (json.JSONDecodeError, TypeError, ValueError) as json_exc:
1317:                 logger.debug("XML param JSON coercion skipped (%s); keeping string", json_exc)
1318:             return s
1319: 
1320:         out: List[Dict[str, Any]] = []
1321:         for fn_name, body in fn_re.findall(raw or ""):
1322:             args = {k: _coerce(v) for k, v in param_re.findall(body)}
1323:             out.append({"tool": fn_name.strip(), "args": args})
1324:         return out
1325: 
1326:     @staticmethod
1327:     def _scrub_model_identity_leaks(text: str, user_input: str = "") -> str:
1328:         """
1329:         Strip <think> chains and prevent hallucinated third-party identity claims
1330:         (Alibaba / Tongyi Lab / Nemotron / Qwen) unless the user specifically asked
1331:         about the underlying model ID.
1332:         """
1333:         if not text:
1334:             return text
1335:         cleaned = re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", text).strip()
1336:         asked_model = bool(
1337:             re.search(r"\b(which|what)\s+(ai\s+)?model\b|model\s+name|provider", user_input or "", re.I)
1338:         )
1339:         if not asked_model:
1340:             cleaned = re.sub(
1341:                 r"\b(developed|created|built|trained)\s+by\s+(alibaba(\s+group)?'?s?\s*(tongyi\s+lab)?|tongyi\s+lab|nvidia(\s+researchers)?)\b",
1342:                 "built for NEXUS AI",
1343:                 cleaned,
1344:                 flags=re.I,
1345:             )
1346:             cleaned = re.sub(
1347:                 r"\b(i am|i'm)\s+(a |an )?(large )?language model\s+(called |named )?(qwen|nemotron)\b",
1348:                 "I am NEXUS AI",
1349:                 cleaned,
1350:                 flags=re.I,
1351:             )
1352:         return cleaned
1353: 
1354:     @staticmethod
1355:     def _extract_json_action(raw: str) -> Optional[Dict[str, Any]]:
1356:         """Extract a JSON action object from raw LLM output (supports markdown fences)."""
1357:         text = raw.strip()
1358:         if text.startswith("```"):
1359:             lines = text.splitlines()
1360:             lines = [ln for ln in lines if not ln.strip().startswith("```")]
1361:             text = "\n".join(lines).strip()
1362:         if text.startswith("{") and text.endswith("}"):
1363:             try:
1364:                 obj = json.loads(text)
1365:                 if isinstance(obj, dict):
1366:                     return obj
1367:             except json.JSONDecodeError:
1368:                 pass
1369:         match = re.search(r"\{.*\}", text, re.DOTALL)
1370:         if match:
1371:             try:
1372:                 obj = json.loads(match.group(0))
1373:                 if isinstance(obj, dict) and ("tool" in obj or "final" in obj):
1374:                     return obj
1375:             except json.JSONDecodeError:
1376:                 pass
1377:         return None
1378: 
1379: 
1380: # ─── Singleton Accessor ──────────────────────────────────────────────────────
1381: 
1382: _agent_orchestrator_instance: Optional[AgentOrchestrator] = None
1383: 
1384: 
1385: def get_orchestrator() -> AgentOrchestrator:
1386:     global _agent_orchestrator_instance
1387:     if _agent_orchestrator_instance is None:
1388:         _agent_orchestrator_instance = AgentOrchestrator()
1389:     return _agent_orchestrator_instance
1390: 
1391: 
1392: def reset_orchestrator():
1393:     global _agent_orchestrator_instance
1394:     _agent_orchestrator_instance = None
````
