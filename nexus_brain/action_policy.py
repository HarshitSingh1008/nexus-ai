"""
NEXUS AI v4.0 — Action Risk Classifier & Undo Journal
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
1. ActionRiskClassifier: Categorizes tool actions as READ_ONLY, REVERSIBLE_WRITE, or DESTRUCTIVE_OR_EXTERNAL
2. UndoJournal: SQLite WAL + snapshot blobs for reversible operations (file ops, clipboard)
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
import uuid
import ctypes
import ctypes.wintypes
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from nexus_config.settings import APP_ROOT

logger = logging.getLogger("nexus.action_policy")

# ─── Risk Classification ──────────────────────────────────────────────────────

class RiskLevel:
    READ_ONLY = "READ_ONLY"
    REVERSIBLE_WRITE = "REVERSIBLE_WRITE"
    DESTRUCTIVE_OR_EXTERNAL = "DESTRUCTIVE_OR_EXTERNAL"


class ActionRiskClassifier:
    """
    Classifies tool actions by risk level for approval gating.
    
    Classification rules:
    - READ_ONLY: No state mutation (read, list, search, get, inspect, position, etc.)
    - REVERSIBLE_WRITE: Local state changes that can be undone (file write/move/delete, clipboard write, window ops)
    - DESTRUCTIVE_OR_EXTERNAL: External side effects or hard-to-reverse (send email, browser navigation, 
      system commands, approvals, permanent deletions, network requests)
    """
    
    # Tool -> {action -> risk_level}
    _RULES: Dict[str, Dict[str, str]] = {
        "file_manager": {
            "read": RiskLevel.READ_ONLY,
            "list": RiskLevel.READ_ONLY,
            "search": RiskLevel.READ_ONLY,
            "exists": RiskLevel.READ_ONLY,
            "info": RiskLevel.READ_ONLY,
            "write": RiskLevel.REVERSIBLE_WRITE,
            "copy": RiskLevel.REVERSIBLE_WRITE,
            "move": RiskLevel.REVERSIBLE_WRITE,
            "delete": RiskLevel.REVERSIBLE_WRITE,  # Can undo via journal (recreate)
            "mkdir": RiskLevel.REVERSIBLE_WRITE,
            "apply_patch": RiskLevel.REVERSIBLE_WRITE,
            "undo": RiskLevel.READ_ONLY,
            "undo_history": RiskLevel.READ_ONLY,
        },
        "web_tools": {
            "search": RiskLevel.READ_ONLY,
            "fetch": RiskLevel.READ_ONLY,
            "http_request": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Network side effects
            "weather": RiskLevel.READ_ONLY,
            "browser_ghost": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Browser automation = external
            "cdp_status": RiskLevel.READ_ONLY,
            "launch_debug_browser": RiskLevel.REVERSIBLE_WRITE,
            "watch_video": RiskLevel.READ_ONLY,
        },
        "personal_ops": {
            "reminder": RiskLevel.REVERSIBLE_WRITE,
            "remind": RiskLevel.REVERSIBLE_WRITE,
            "schedule": RiskLevel.REVERSIBLE_WRITE,
            "minutes": RiskLevel.READ_ONLY,
            "chief_of_staff": RiskLevel.READ_ONLY,
            "focus_guard": RiskLevel.REVERSIBLE_WRITE,
            "email": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Sending email = external
            "calendar": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,  # Calendar writes = external
            "approval": RiskLevel.READ_ONLY,
            "undo": RiskLevel.READ_ONLY,
            "undo_history": RiskLevel.READ_ONLY,
        },
        "device_control": {
            "media": RiskLevel.REVERSIBLE_WRITE,
            "brightness": RiskLevel.REVERSIBLE_WRITE,
            "lock_pc": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
            "app_usage": RiskLevel.READ_ONLY,
            "startup_apps": RiskLevel.READ_ONLY,
            "set_startup_app": RiskLevel.REVERSIBLE_WRITE,
            "clean_temp_files": RiskLevel.REVERSIBLE_WRITE,
            "find_user_files": RiskLevel.READ_ONLY,
            "system_monitor": RiskLevel.READ_ONLY,
        },
        "knowledge_memory": {
            "add_entity": RiskLevel.REVERSIBLE_WRITE,
            "add_relation": RiskLevel.REVERSIBLE_WRITE,
            "neighbors": RiskLevel.READ_ONLY,
            "query": RiskLevel.READ_ONLY,
            "search": RiskLevel.READ_ONLY,
            "delete": RiskLevel.REVERSIBLE_WRITE,
            "remember": RiskLevel.REVERSIBLE_WRITE,
            "recall": RiskLevel.READ_ONLY,
            "forget": RiskLevel.REVERSIBLE_WRITE,
            "profile_read": RiskLevel.READ_ONLY,
            "profile_write": RiskLevel.REVERSIBLE_WRITE,
            "profile_add": RiskLevel.REVERSIBLE_WRITE,
            "profile_remove": RiskLevel.REVERSIBLE_WRITE,
            "profile_update": RiskLevel.REVERSIBLE_WRITE,
            "clipboard_read": RiskLevel.READ_ONLY,
            "clipboard_write": RiskLevel.REVERSIBLE_WRITE,
            "session_recall": RiskLevel.READ_ONLY,
            "permanent_recall": RiskLevel.READ_ONLY,
            "task_recall": RiskLevel.READ_ONLY,
            "vector_recall": RiskLevel.READ_ONLY,
        },
        "screen_probe": {
            "see": RiskLevel.READ_ONLY,
            "snapshot": RiskLevel.READ_ONLY,
            "foreground": RiskLevel.READ_ONLY,
            "controls": RiskLevel.READ_ONLY,
            "ocr": RiskLevel.READ_ONLY,
            "read_text": RiskLevel.READ_ONLY,
            "find_text": RiskLevel.READ_ONLY,
            "query": RiskLevel.READ_ONLY,
            "search": RiskLevel.READ_ONLY,
            "find": RiskLevel.READ_ONLY,
            "privacy_check": RiskLevel.READ_ONLY,
            "set_of_mark": RiskLevel.READ_ONLY,
            "zoom_ground": RiskLevel.READ_ONLY,
            "live_vision": RiskLevel.READ_ONLY,
        },
        "desktop_automation": {
            "elements": RiskLevel.READ_ONLY,
            "click_element": RiskLevel.REVERSIBLE_WRITE,
            "type_element": RiskLevel.REVERSIBLE_WRITE,
            "click": RiskLevel.REVERSIBLE_WRITE,
            "click_at": RiskLevel.REVERSIBLE_WRITE,
            "left_click": RiskLevel.REVERSIBLE_WRITE,
            "tap": RiskLevel.REVERSIBLE_WRITE,
            "double_click": RiskLevel.REVERSIBLE_WRITE,
            "double_click_at": RiskLevel.REVERSIBLE_WRITE,
            "right_click": RiskLevel.REVERSIBLE_WRITE,
            "right_click_at": RiskLevel.REVERSIBLE_WRITE,
            "type": RiskLevel.REVERSIBLE_WRITE,
            "type_text": RiskLevel.REVERSIBLE_WRITE,
            "write": RiskLevel.REVERSIBLE_WRITE,
            "paste": RiskLevel.REVERSIBLE_WRITE,
            "wait": RiskLevel.READ_ONLY,
            "batch": RiskLevel.REVERSIBLE_WRITE,
            "annotate": RiskLevel.READ_ONLY,
            "set_overlay_style": RiskLevel.READ_ONLY,
            "draw_path": RiskLevel.REVERSIBLE_WRITE,
            "key_hold": RiskLevel.REVERSIBLE_WRITE,
            "hotkey": RiskLevel.REVERSIBLE_WRITE,
            "send_keys": RiskLevel.REVERSIBLE_WRITE,
            "press_key": RiskLevel.REVERSIBLE_WRITE,
            "move": RiskLevel.REVERSIBLE_WRITE,
            "mouse_move": RiskLevel.REVERSIBLE_WRITE,
            "drag": RiskLevel.REVERSIBLE_WRITE,
            "mouse_drag": RiskLevel.REVERSIBLE_WRITE,
            "drag_drop": RiskLevel.REVERSIBLE_WRITE,
            "scroll": RiskLevel.REVERSIBLE_WRITE,
            "scroll_down": RiskLevel.REVERSIBLE_WRITE,
            "scroll_up": RiskLevel.REVERSIBLE_WRITE,
            "press": RiskLevel.REVERSIBLE_WRITE,
            "screenshot": RiskLevel.READ_ONLY,
            "locate": RiskLevel.READ_ONLY,
            "position": RiskLevel.READ_ONLY,
            "copy": RiskLevel.REVERSIBLE_WRITE,
            "clipboard_read": RiskLevel.READ_ONLY,
            "clipboard_write": RiskLevel.REVERSIBLE_WRITE,
            "keypress": RiskLevel.REVERSIBLE_WRITE,
            "key_press": RiskLevel.REVERSIBLE_WRITE,
            "hold": RiskLevel.REVERSIBLE_WRITE,
            "release": RiskLevel.REVERSIBLE_WRITE,
            "click_mark": RiskLevel.REVERSIBLE_WRITE,
            "click_control": RiskLevel.REVERSIBLE_WRITE,
            "type_into_element": RiskLevel.REVERSIBLE_WRITE,
            "list": RiskLevel.READ_ONLY,
            "list_windows": RiskLevel.READ_ONLY,
            "exists": RiskLevel.READ_ONLY,
            "window_exists": RiskLevel.READ_ONLY,
            "focus": RiskLevel.REVERSIBLE_WRITE,
            "focus_window": RiskLevel.REVERSIBLE_WRITE,
            "snap_left": RiskLevel.REVERSIBLE_WRITE,
            "snap_right": RiskLevel.REVERSIBLE_WRITE,
            "minimize": RiskLevel.REVERSIBLE_WRITE,
            "minimize_window": RiskLevel.REVERSIBLE_WRITE,
            "maximize": RiskLevel.REVERSIBLE_WRITE,
            "maximize_window": RiskLevel.REVERSIBLE_WRITE,
            "restore": RiskLevel.REVERSIBLE_WRITE,
            "restore_window": RiskLevel.REVERSIBLE_WRITE,
            "move_window": RiskLevel.REVERSIBLE_WRITE,
            "resize": RiskLevel.REVERSIBLE_WRITE,
            "resize_window": RiskLevel.REVERSIBLE_WRITE,
            "close": RiskLevel.REVERSIBLE_WRITE,
            "close_window": RiskLevel.REVERSIBLE_WRITE,
            "canvas_annotate": RiskLevel.REVERSIBLE_WRITE,
            "canvas_mode": RiskLevel.REVERSIBLE_WRITE,
            "canvas_clear": RiskLevel.REVERSIBLE_WRITE,
        },
        "window_manager": {
            "list": RiskLevel.READ_ONLY,
            "focus": RiskLevel.REVERSIBLE_WRITE,
            "move": RiskLevel.REVERSIBLE_WRITE,
            "resize": RiskLevel.REVERSIBLE_WRITE,
            "minimize": RiskLevel.REVERSIBLE_WRITE,
            "restore": RiskLevel.REVERSIBLE_WRITE,
            "maximize": RiskLevel.REVERSIBLE_WRITE,
            "snap_left": RiskLevel.REVERSIBLE_WRITE,
            "snap_right": RiskLevel.REVERSIBLE_WRITE,
            "close": RiskLevel.REVERSIBLE_WRITE,  # Can reopen
            "exists": RiskLevel.READ_ONLY,
        },
        "open_application": {
            "open": RiskLevel.REVERSIBLE_WRITE,
            "close": RiskLevel.REVERSIBLE_WRITE,
        },
        "run_system_command": {
            "run": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
        },
        "task_runner": {
            "status": RiskLevel.READ_ONLY,
            "recall": RiskLevel.READ_ONLY,
            "list_routines": RiskLevel.READ_ONLY,
            "watch_screen": RiskLevel.READ_ONLY,
            "auto_advance_media": RiskLevel.REVERSIBLE_WRITE,
            "checkpoint_loop": RiskLevel.REVERSIBLE_WRITE,
            "spawn": RiskLevel.REVERSIBLE_WRITE,
            "watch": RiskLevel.REVERSIBLE_WRITE,
            "pause": RiskLevel.REVERSIBLE_WRITE,
            "resume": RiskLevel.REVERSIBLE_WRITE,
            "cancel": RiskLevel.REVERSIBLE_WRITE,
            "compile_routine": RiskLevel.REVERSIBLE_WRITE,
            "run_routine": RiskLevel.REVERSIBLE_WRITE,
            "sandbox_start": RiskLevel.REVERSIBLE_WRITE,
            "sandbox_stop": RiskLevel.REVERSIBLE_WRITE,
            "delete_routine": RiskLevel.REVERSIBLE_WRITE,
        },
        "mcp_bridge": {
            "call": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
            "call_tool": RiskLevel.DESTRUCTIVE_OR_EXTERNAL,
            "connect": RiskLevel.REVERSIBLE_WRITE,
            "register_server": RiskLevel.REVERSIBLE_WRITE,
            "disconnect": RiskLevel.REVERSIBLE_WRITE,
            "disconnect_all": RiskLevel.REVERSIBLE_WRITE,
            "health": RiskLevel.READ_ONLY,
            "list": RiskLevel.READ_ONLY,
            "list_catalog": RiskLevel.READ_ONLY,
            "list_tools": RiskLevel.READ_ONLY,
        },
    }
    
    _DEFAULT_TOOL_ACTIONS: dict[str, str] = {
        "run_system_command": "run",
    }

    @classmethod
    def classify(cls, tool_name: str, action: str = "") -> str:
        """
        Classify a tool action by risk level.
        
        Args:
            tool_name: Canonical tool name (e.g., "file_manager", "web_tools")
            action: Action within the tool (e.g., "write", "delete", "search")
        
        Returns:
            One of: READ_ONLY, REVERSIBLE_WRITE, DESTRUCTIVE_OR_EXTERNAL
        """
        tool_rules = cls._RULES.get(tool_name, {})
        resolved_action = (action or cls._DEFAULT_TOOL_ACTIONS.get(tool_name, "")).strip().lower()
        if not resolved_action:
            # No action specified - default to READ_ONLY for unknown tools
            # to avoid blocking legitimate tool calls
            return RiskLevel.READ_ONLY
        return tool_rules.get(resolved_action, RiskLevel.DESTRUCTIVE_OR_EXTERNAL)  # Default to safest
    
    _DELETE_FILE_ACTIONS = {
        "delete", "delete_file", "delete_dir", "rmdir", "remove", "wipe",
    }
    _DELETE_CMD_RE = re.compile(
        r"\b(?:del|erase|rd|rmdir|remove-item|rm|format|diskpart)\b|"
        r"\bgit\s+(?:push\s+.*(?:-f|--force)|reset\s+--hard|clean\s+.*-[a-z]*f|branch\s+.*-D)\b",
        re.IGNORECASE,
    )

    @classmethod
    def requires_approval(
        cls,
        tool_name: str,
        action: str,
        approval_mode: str = "balanced",
        tool_input: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Determine if an action requires explicit user approval.
        
        Args:
            tool_name: Canonical tool name
            action: Action within the tool
            approval_mode: "strict" (all non-read), "balanced" (destructive only),
                           "delete_only" (destructive deletes only), "auto" (none)
            tool_input: Optional tool input dict for inspecting shell delete commands
        
        Returns:
            True if approval required, False otherwise
        """
        if approval_mode == "auto":
            return False

        if approval_mode == "delete_only":
            act_low = (action or "").strip().lower()
            if tool_name == "file_manager" and act_low in cls._DELETE_FILE_ACTIONS:
                return True
            if tool_name == "run_system_command":
                inp = tool_input or {}
                cmd_str = f"{inp.get('command', '')} {' '.join(str(a) for a in (inp.get('args') or []))}"
                if cls._DELETE_CMD_RE.search(cmd_str):
                    return True
            return False
        
        risk = cls.classify(tool_name, action)
        
        if approval_mode == "strict":
            return risk != RiskLevel.READ_ONLY
        
        # balanced: only DESTRUCTIVE_OR_EXTERNAL requires approval
        return risk == RiskLevel.DESTRUCTIVE_OR_EXTERNAL


# ─── Undo Journal ─────────────────────────────────────────────────────────────

UNDO_DB_PATH = APP_ROOT / "undo_journal" / "undo.db"
UNDO_BLOBS_DIR = APP_ROOT / "undo_journal" / "blobs"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB per file
MAX_ENTRIES = 50  # Retain last 50 entries


@dataclass
class UndoEntry:
    """Single undo journal entry."""
    id: str
    tool_name: str
    action: str
    timestamp: str
    description: str
    snapshot_path: Optional[str] = None  # Path to blob file
    metadata: Optional[Dict[str, Any]] = None
    created: bool = False  # True if this was a newly created file (undo = delete)


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_uint),
        ("flags", ctypes.c_uint),
        ("showCmd", ctypes.c_uint),
        ("ptMinPosition", ctypes.wintypes.POINT),
        ("ptMaxPosition", ctypes.wintypes.POINT),
        ("rcNormalPosition", ctypes.wintypes.RECT),
    ]


class UndoJournal:
    """
    SQLite WAL journal with snapshot blobs for reversible operations.
    
    Tracks:
    - file_manager: write, overwrite, move, delete, apply_patch (snapshot before change)
    - clipboard_write: prior clipboard text
    - window_manager: window state before move/resize/minimize/maximize/close
    - open_application: process info before launch
    
    Provides:
    - undo_last(steps=1): Revert last N operations
    - list_history(limit=20): Show recent reversible actions
    """
    
    _instance: Optional["UndoJournal"] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> "UndoJournal":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        
        UNDO_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        UNDO_BLOBS_DIR.mkdir(parents=True, exist_ok=True)
        
        self._db_lock = threading.Lock()
        self._conn = sqlite3.connect(str(UNDO_DB_PATH), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._create_tables()
        
        logger.info(f"UndoJournal initialized at {UNDO_DB_PATH}")
    
    def _create_tables(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS undo_log (
                id TEXT PRIMARY KEY,
                tool_name TEXT NOT NULL,
                action TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                description TEXT NOT NULL,
                snapshot_path TEXT,
                metadata TEXT,
                created INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_undo_timestamp ON undo_log(timestamp DESC);
        """)
        self._conn.commit()
    
    def _save_blob(self, data: bytes) -> Optional[str]:
        """Save binary blob to file, return relative path."""
        if not data:
            return None
        blob_id = uuid.uuid4().hex[:16]
        blob_path = UNDO_BLOBS_DIR / f"{blob_id}.bin"
        try:
            blob_path.write_bytes(data)
            return f"blobs/{blob_id}.bin"
        except Exception as e:
            logger.error(f"Failed to save undo blob: {e}")
            return None
    
    def _load_blob(self, rel_path: str) -> Optional[bytes]:
        """Load binary blob from file."""
        if not rel_path:
            return None
        blob_path = UNDO_DB_PATH.parent / rel_path
        try:
            return blob_path.read_bytes()
        except Exception as e:
            logger.error(f"Failed to load undo blob: {e}")
            return None
    
    def snapshot_file(
        self,
        file_path: Path,
        tool_name: str = "file_manager",
        action: str = "snapshot",
        description: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        created: bool = False,
    ) -> Optional[str]:
        """
        Snapshot a file before modification. Returns undo entry ID.
        
        Args:
            file_path: Path to file being modified
            tool_name: Tool performing the action
            action: Action being performed
            description: Human-readable description
            metadata: Additional context (e.g., {"old_path": "...", "new_path": "..."} for move)
            created: True if this is a new file (undo = delete the file)
        
        Returns:
            Undo entry ID if snapshotted, None if skipped (too large, etc.)
        """
        if not file_path.exists() and not created:
            return None
        
        # Read file content (with size limit)
        content = b""
        is_dir = file_path.is_dir() if file_path.exists() else False
        if file_path.exists() and file_path.is_file():
            try:
                stat = file_path.stat()
                if stat.st_size > MAX_FILE_SIZE:
                    logger.warning(f"File too large for undo snapshot: {file_path} ({stat.st_size} bytes)")
                    return None
                content = file_path.read_bytes()
            except Exception as e:
                logger.error(f"Failed to read file for snapshot: {e}")
                return None
        
        blob_rel = self._save_blob(content) if content else ""
        if not blob_rel and not created and not is_dir:
            return None
        
        entry_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat()
        
        meta = metadata or {}
        meta["file_path"] = str(file_path)
        meta["is_dir"] = is_dir
        if created:
            meta["created"] = True
        
        with self._db_lock:
            self._conn.execute(
                "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, tool_name, action, now, description, blob_rel, json.dumps(meta), 1 if created else 0)
            )
            self._conn.commit()
        
        self._prune_old_entries()
        logger.debug(f"UndoJournal: snapshotted {file_path} (id={entry_id}, created={created})")
        return entry_id
    
    def snapshot_clipboard(self, prior_text: str, tool_name: str = "knowledge_memory", 
                           action: str = "clipboard_write") -> Optional[str]:
        """Snapshot clipboard text before overwrite."""
        if not prior_text:
            return None
        
        blob_rel = self._save_blob(prior_text.encode("utf-8"))
        if not blob_rel:
            return None
        
        entry_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat()
        
        with self._db_lock:
            self._conn.execute(
                "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, tool_name, action, now, "Clipboard write", blob_rel, json.dumps({"type": "clipboard"}), 0)
            )
            self._conn.commit()
        
        self._prune_old_entries()
        logger.debug(f"UndoJournal: snapshotted clipboard (id={entry_id})")
        return entry_id
    
    def snapshot_window_state(self, hwnd: int, tool_name: str = "window_manager", 
                              action: str = "move") -> Optional[str]:
        """Snapshot window position/size/state before modification."""
        if not hwnd:
            return None
        
        try:
            import ctypes
            import ctypes.wintypes as w
            
            user32 = ctypes.windll.user32
            
            # Get window rect
            rect = w.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            
            # Get window placement (for minimized/maximized state)
            placement = WINDOWPLACEMENT()
            placement.length = ctypes.sizeof(placement)
            user32.GetWindowPlacement(hwnd, ctypes.byref(placement))
            
            # Get window title
            n = user32.GetWindowTextLengthW(hwnd)
            title = ""
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                title = buf.value
            
            state = {
                "hwnd": hwnd,
                "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
                "show_cmd": placement.showCmd,
                "title": title,
            }
            
            blob_rel = self._save_blob(json.dumps(state).encode("utf-8"))
            if not blob_rel:
                return None
            
            entry_id = uuid.uuid4().hex[:12]
            now = datetime.now(timezone.utc).isoformat()
            
            with self._db_lock:
                self._conn.execute(
                    "INSERT INTO undo_log (id, tool_name, action, timestamp, description, snapshot_path, metadata, created) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (entry_id, tool_name, action, now, f"Window state before {action}", 
                     blob_rel, json.dumps({"type": "window_state"}), 0)
                )
                self._conn.commit()
            
            self._prune_old_entries()
            logger.debug(f"UndoJournal: snapshotted window {hwnd} (id={entry_id})")
            return entry_id
            
        except Exception as e:
            logger.error(f"Failed to snapshot window state: {e}")
            return None
    
    def _prune_old_entries(self) -> None:
        """Remove entries beyond MAX_ENTRIES, cleaning up blobs."""
        with self._db_lock:
            # Get entries to delete
            rows = self._conn.execute(
                "SELECT id, snapshot_path FROM undo_log ORDER BY timestamp DESC LIMIT -1 OFFSET ?",
                (MAX_ENTRIES,)
            ).fetchall()
            
            for entry_id, blob_rel in rows:
                if blob_rel:
                    blob_path = UNDO_DB_PATH.parent / blob_rel
                    try:
                        blob_path.unlink(missing_ok=True)
                    except Exception:
                        pass
                
                self._conn.execute("DELETE FROM undo_log WHERE id = ?", (entry_id,))
            
            if rows:
                self._conn.commit()
    
    def undo_last(self, steps: int = 1) -> Dict[str, Any]:
        """
        Undo the last N reversible operations.
        
        Returns:
            Dict with keys: success, undone_count, results (list), error
        """
        if steps < 1:
            return {"success": False, "error": "steps must be >= 1"}
        
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT id, tool_name, action, timestamp, description, snapshot_path, metadata, created "
                "FROM undo_log ORDER BY timestamp DESC LIMIT ?",
                (steps,)
            ).fetchall()
        
        if not rows:
            return {"success": False, "error": "No undo history available"}
        
        results = []
        undone = 0
        
        for row in rows:
            entry_id, tool_name, action, timestamp, description, blob_rel, meta_json, created = row
            meta = json.loads(meta_json) if meta_json else {}
            
            try:
                if created:
                    # This was a newly created file - undo = delete it
                    file_path = Path(meta.get("file_path", ""))
                    if file_path.exists():
                        if file_path.is_dir():
                            file_path.rmdir()
                        else:
                            file_path.unlink()
                        results.append({"id": entry_id, "action": "deleted_created_file", "path": str(file_path)})
                        undone += 1
                    else:
                        results.append({"id": entry_id, "action": "file_already_gone", "path": str(file_path)})
                
                elif blob_rel:
                    blob_data = self._load_blob(blob_rel)
                    if blob_data is None:
                        results.append({"id": entry_id, "action": "blob_missing", "error": "Snapshot data not found"})
                        continue
                    
                    file_path = Path(meta.get("file_path", ""))
                    
                    if meta.get("type") == "clipboard":
                        # Restore clipboard
                        import pyperclip
                        pyperclip.copy(blob_data.decode("utf-8"))
                        results.append({"id": entry_id, "action": "clipboard_restored"})
                        undone += 1
                    
                    elif meta.get("type") == "window_state":
                        # Restore window state
                        state = json.loads(blob_data.decode("utf-8"))
                        hwnd = state.get("hwnd")
                        if hwnd:
                            import ctypes
                            user32 = ctypes.windll.user32
                            
                            rect = state.get("rect", {})
                            if rect:
                                user32.MoveWindow(hwnd, rect["left"], rect["top"], 
                                                  rect["right"] - rect["left"], rect["bottom"] - rect["top"], True)
                            
                            show_cmd = state.get("show_cmd", 1)
                            if show_cmd in (2, 3):  # SW_MINIMIZE, SW_MAXIMIZE
                                user32.ShowWindow(hwnd, show_cmd)
                            
                            results.append({"id": entry_id, "action": "window_restored", "hwnd": hwnd})
                            undone += 1
                        else:
                            results.append({"id": entry_id, "action": "window_hwnd_missing"})
                    
                    else:
                        # Regular file restore
                        if file_path:
                            file_path.write_bytes(blob_data)
                            if action == "move" and meta.get("destination"):
                                destination = Path(meta["destination"])
                                if destination != file_path:
                                    destination.unlink(missing_ok=True)
                            results.append({"id": entry_id, "action": "file_restored", "path": str(file_path)})
                            undone += 1
                        else:
                            results.append({"id": entry_id, "action": "no_file_path"})
                
                # Remove from journal after successful undo
                with self._db_lock:
                    self._conn.execute("DELETE FROM undo_log WHERE id = ?", (entry_id,))
                    if blob_rel:
                        blob_path = UNDO_DB_PATH.parent / blob_rel
                        blob_path.unlink(missing_ok=True)
                    self._conn.commit()
                    
            except Exception as e:
                logger.error(f"Undo failed for {entry_id}: {e}")
                results.append({"id": entry_id, "action": "failed", "error": str(e)})
        
        return {
            "success": undone > 0,
            "undone_count": undone,
            "results": results,
            "error": None if undone > 0 else "No operations could be undone"
        }
    
    def list_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """List recent undoable actions (most recent first)."""
        with self._db_lock:
            rows = self._conn.execute(
                "SELECT id, tool_name, action, timestamp, description, created "
                "FROM undo_log ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            ).fetchall()
        
        return [
            {
                "id": row[0],
                "tool_name": row[1],
                "action": row[2],
                "timestamp": row[3],
                "description": row[4],
                "created": bool(row[5]),
            }
            for row in rows
        ]
    
    def close(self) -> None:
        """Close the database connection."""
        with self._db_lock:
            self._conn.close()


# Global singleton accessor
def get_undo_journal() -> UndoJournal:
    """Get the global UndoJournal singleton."""
    return UndoJournal()


# Convenience functions
def journal_snapshot_file(file_path: Path, tool_name: str, action: str, description: str,
                          metadata: Optional[Dict[str, Any]] = None, created: bool = False) -> Optional[str]:
    return get_undo_journal().snapshot_file(file_path, tool_name, action, description, metadata, created)


def journal_snapshot_clipboard(prior_text: str) -> Optional[str]:
    return get_undo_journal().snapshot_clipboard(prior_text)


def journal_snapshot_window(hwnd: int, tool_name: str = "window_manager", action: str = "move") -> Optional[str]:
    return get_undo_journal().snapshot_window_state(hwnd, tool_name, action)


def journal_undo(steps: int = 1) -> Dict[str, Any]:
    return get_undo_journal().undo_last(steps)


def journal_history(limit: int = 20) -> List[Dict[str, Any]]:
    return get_undo_journal().list_history(limit)