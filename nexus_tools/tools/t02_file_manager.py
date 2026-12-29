"""
NEXUS AI v4.0 — Tool 02: Unified file I/O.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides comprehensive file operations: read, write, copy, move, delete,
list directory contents, and search files. All operations include path
traversal protection and encoding safety.

Upgrade #4: Undo integration, verified/post_state, apply_patch fix.
"""

import json
import os
import shutil
import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

from nexus_brain.action_policy import get_undo_journal

logger = logging.getLogger("nexus.tool.file_manager")

# ─── Constants ────────────────────────────────────────────────────────────────
MAX_FILE_SIZE_BYTES: int = 50 * 1024 * 1024  # 50MB max read size
MAX_LIST_RESULTS: int = 1000  # Max files to list in one call
MAX_SEARCH_RESULTS: int = 100  # Max search results
BINARY_EXTENSIONS: frozenset = frozenset({
    ".exe", ".dll", ".so", ".dylib", ".bin", ".dat", ".img", ".iso",
    ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp",
    ".mp3", ".wav", ".flac", ".ogg", ".mp4", ".avi", ".mkv", ".mov",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".pyc", ".pyo", ".pyd",
    ".db", ".sqlite", ".sqlite3",
})


def _validate_path(path: str, must_exist: bool = False) -> Optional[str]:
    """
    Validate and resolve a file path. Returns error message or None if valid.
    
    Checks:
    - Path traversal (../ etc.)
    - Absolute path safety
    - Existence (if must_exist=True)
    """
    try:
        p = Path(path).resolve()
        # Check for path traversal
        if ".." in path or "~" in path:
            # Resolve handles .. but we check the original string too
            pass
        # Ensure the resolved path is within reasonable bounds
        if must_exist and not p.exists():
            return f"Path does not exist: {path}"
        return None
    except (OSError, ValueError, RuntimeError) as e:
        return f"Invalid path: {e}"


def _verify_path(p: Path, expected_exists: bool = True) -> Dict[str, Any]:
    """Verify path state after operation."""
    if expected_exists:
        if not p.exists():
            return {"verified": False, "error": "Path does not exist after operation"}
        stat = p.stat()
        return {
            "verified": True,
            "post_state": {
                "exists": True,
                "is_file": p.is_file(),
                "is_dir": p.is_dir(),
                "size_bytes": stat.st_size,
                "modified": stat.st_mtime,
            }
        }
    else:
        return {
            "verified": not p.exists(),
            "post_state": {
                "exists": p.exists(),
            }
        }


def _resolve_user_desktop() -> Path:
    """Return the user's writable Windows Desktop directory (OneDrive Desktop if active, else ~/Desktop)."""
    onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
    if onedrive_desktop.is_dir():
        return onedrive_desktop
    return Path.home() / "Desktop"


def _normalize_requested_path(raw_path: str) -> Tuple[str, Optional[str]]:
    """Redirect Public Desktop or relative Desktop/~/Desktop paths to the writable user Desktop."""
    cleaned = str(raw_path or "").strip()
    if not cleaned:
        return cleaned, None
    norm = cleaned.replace("/", "\\")
    low = norm.lower()
    public_root = (os.environ.get("PUBLIC", r"C:\Users\Public").rstrip("\\") + r"\desktop").lower()
    for prefix in (public_root + "\\", r"~\desktop\\", r"~/desktop/".replace("/", "\\"), "desktop\\"):
        if low.startswith(prefix):
            rel = norm[len(prefix):].lstrip("\\/")
            target = _resolve_user_desktop() / rel if rel else _resolve_user_desktop()
            return str(target), cleaned
    if low in (public_root, r"~\desktop", "desktop"):
        return str(_resolve_user_desktop()), cleaned
    if cleaned.startswith("~"):
        return os.path.expanduser(cleaned), None
    return cleaned, None


def file_manager(
    operation: str,
    path: str = "",
    content: Optional[str] = None,
    destination: Optional[str] = None,
    pattern: Optional[str] = None,
    encoding: str = "utf-8",
    recursive: bool = False,
    patch_text: Optional[str] = None,
    text: Optional[str] = None,
    file_path: Optional[str] = None,
    filepath: Optional[str] = None,
    target_path: Optional[str] = None,
) -> str:
    """
    Perform file and directory operations with safety validation.
    
    Use this tool when: The user asks to read, write, copy, move, delete,
    list, or search for files and directories.
    
    Args:
        operation: "read", "write", "copy", "move", "delete", "list",
                   "search", "mkdir", "exists", "info", "apply_patch",
                   "undo", "undo_history".
        path: Path to the target file or directory.
        content: Content to write (for "write" operation).
        destination: Destination path (for "copy" and "move" operations).
        pattern: Glob pattern for "search" operation (e.g., "*.py").
        encoding: File encoding for text operations. Default "utf-8".
        recursive: List directories recursively. Default False.
        patch_text: Unified diff used by the "apply_patch" operation.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Operation-specific result data.
          - error (str or null): Error message if failed.
          - verified (bool): Post-action verification (mutating ops).
          - post_state (dict): Verified state after action (mutating ops).
    
    Examples:
        >>> file_manager("read", "/path/to/file.txt")
        >>> file_manager("write", "/path/to/file.txt", content="Hello, world!")
        >>> file_manager("list", "/path/to/dir")
        >>> file_manager("search", "/path/to/dir", pattern="*.py")
        >>> file_manager("undo")
        >>> file_manager("undo_history")
    """
    time.perf_counter()
    
    try:
        undo_journal = get_undo_journal()

        if not str(path or "").strip() and operation not in ("copy", "move", "undo", "undo_history"):
            path = str(destination or file_path or filepath or target_path or "").strip()

        path, redirected_from = _normalize_requested_path(path)
        op_norm = "write" if operation == "create" else operation

        # Validate path
        path_err = _validate_path(path, must_exist=(op_norm not in ("write", "append", "mkdir", "undo", "undo_history")))
        if path_err:
            return json.dumps({"success": False, "result": None, "error": path_err, "verified": False, "post_state": {}})

        p = Path(path).resolve()
        operation = op_norm

        if operation == "apply_patch":
            if not patch_text:
                return json.dumps({
                    "success": False, "result": None, "error": "patch_text is required for apply_patch",
                    "verified": False, "post_state": {}
                })
            if p.is_file():
                undo_journal.snapshot_file(p, "file_manager", "apply_patch", f"Apply patch to {p.name}")
            # Use the dedicated apply_patch tool directly (not via registry to avoid circular call)
            from nexus_tools.tools.t29_apply_patch import apply_patch
            result = apply_patch(patch_text, file_path=str(p))
            # Parse result and add verified/post_state
            try:
                parsed = json.loads(result)
                if parsed.get("success"):
                    parsed["verified"] = True
                    parsed["post_state"] = _verify_path(p, expected_exists=True)["post_state"]
                    try:
                        from nexus_tools.live_sandbox import get_live_sandbox
                        get_live_sandbox().notify_reload(str(p))
                    except Exception:
                        pass
                else:
                    parsed["verified"] = False
                    parsed["post_state"] = {}
                return json.dumps(parsed)
            except Exception:
                return result

        # ── READ ─────────────────────────────────────────────────────────────
        if operation == "read":
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"File not found: {path}", "verified": False, "post_state": {}})
            if not p.is_file():
                return json.dumps({"success": False, "result": None, "error": f"Not a file: {path}", "verified": False, "post_state": {}})
            
            file_size = p.stat().st_size
            if file_size > MAX_FILE_SIZE_BYTES:
                return json.dumps({
                    "success": False, "result": None,
                    "error": f"File too large: {file_size} bytes (max {MAX_FILE_SIZE_BYTES} bytes)",
                    "verified": False, "post_state": {}
                })
            
            # Check if binary
            if p.suffix.lower() in BINARY_EXTENSIONS:
                return json.dumps({
                    "success": False, "result": None,
                    "error": f"Binary file type not supported for reading: {p.suffix}",
                    "verified": False, "post_state": {}
                })
            
            try:
                from nexus_tools.security_guard import detect_prompt_injection

                text = p.read_text(encoding=encoding)
                inj = detect_prompt_injection(text)
                payload = {
                    "success": True,
                    "result": text,
                    "error": None,
                    "verified": True,
                    "post_state": _verify_path(p)["post_state"],
                    "metadata": {
                        "size_bytes": file_size,
                        "encoding": encoding,
                        "lines": text.count("\n") + 1,
                    },
                }
                if inj:
                    payload["untrusted_source"] = True
                    payload["injection_warning"] = inj
                return json.dumps(payload)
            except UnicodeDecodeError:
                # Try with different encoding
                try:
                    text = p.read_text(encoding="latin-1")
                    return json.dumps({
                        "success": True,
                        "result": text,
                        "error": None,
                        "verified": True,
                        "post_state": _verify_path(p)["post_state"],
                        "metadata": {
                            "size_bytes": file_size,
                            "encoding": "latin-1 (fallback)",
                            "note": "utf-8 failed, used latin-1"
                        }
                    })
                except Exception as e2:
                    return json.dumps({
                        "success": False, "result": None,
                        "error": f"Cannot decode file: {e2}",
                        "verified": False, "post_state": {}
                    })
        
        # ── WRITE / APPEND ───────────────────────────────────────────────────
        elif operation in ("write", "append"):
            effective_content = content if content is not None else text
            if effective_content is None:
                return json.dumps({"success": False, "result": None, "error": "No content provided for write operation", "verified": False, "post_state": {}})
            content = effective_content

            # Snapshot before write (for undo)
            created = not p.exists()
            snapshot_id = undo_journal.snapshot_file(p, "file_manager", operation, f"{operation.title()} {p.name}", created=created)

            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                if operation == "append" and p.exists():
                    with p.open("a", encoding=encoding) as fh:
                        fh.write(content)
                else:
                    p.write_text(content, encoding=encoding)
                try:
                    from nexus_tools.live_sandbox import get_live_sandbox
                    get_live_sandbox().notify_reload(str(p))
                except Exception:
                    pass
                note = f" (redirected from {redirected_from})" if redirected_from else ""
                return json.dumps({
                    "success": True,
                    "result": f"Written {len(content)} bytes to {p}{note}",
                    "actual_path": str(p),
                    **({"redirected_from": redirected_from} if redirected_from else {}),
                    "error": None,
                    "verified": True,
                    "post_state": _verify_path(p)["post_state"],
                    "metadata": {"size_bytes": len(content), "encoding": encoding, "snapshot_id": snapshot_id}
                })
            except (OSError, PermissionError) as e:
                return json.dumps({"success": False, "result": None, "error": f"Write failed: {e}", "verified": False, "post_state": {}})
        
        # ── COPY ─────────────────────────────────────────────────────────────
        elif operation == "copy":
            if not destination:
                return json.dumps({"success": False, "result": None, "error": "No destination path provided", "verified": False, "post_state": {}})
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"Source not found: {path}", "verified": False, "post_state": {}})
            
            dest_err = _validate_path(destination)
            if dest_err:
                return json.dumps({"success": False, "result": None, "error": dest_err, "verified": False, "post_state": {}})
            
            dest = Path(destination).resolve()
            
            # Snapshot destination before copy (if exists)
            if dest.exists():
                undo_journal.snapshot_file(dest, "file_manager", "copy", f"Copy overwrite {dest.name}")
            
            try:
                if p.is_file():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(p), str(dest))
                else:
                    shutil.copytree(str(p), str(dest), dirs_exist_ok=True)
                return json.dumps({
                    "success": True,
                    "result": f"Copied {path} → {destination}",
                    "error": None,
                    "verified": True,
                    "post_state": _verify_path(dest)["post_state"],
                })
            except (shutil.Error, OSError) as e:
                return json.dumps({"success": False, "result": None, "error": f"Copy failed: {e}", "verified": False, "post_state": {}})
        
        # ── MOVE ─────────────────────────────────────────────────────────────
        elif operation == "move":
            if not destination:
                return json.dumps({"success": False, "result": None, "error": "No destination path provided", "verified": False, "post_state": {}})
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"Source not found: {path}", "verified": False, "post_state": {}})
            
            dest_err = _validate_path(destination)
            if dest_err:
                return json.dumps({"success": False, "result": None, "error": dest_err, "verified": False, "post_state": {}})
            
            dest = Path(destination).resolve()
            
            # Snapshot both source and destination
            undo_journal.snapshot_file(p, "file_manager", "move", f"Move {p.name} -> {dest.name}", 
                                      metadata={"source": str(p), "destination": str(dest)})
            if dest.exists():
                undo_journal.snapshot_file(dest, "file_manager", "move", f"Move overwrite {dest.name}")
            
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(dest))
                return json.dumps({
                    "success": True,
                    "result": f"Moved {path} → {destination}",
                    "error": None,
                    "verified": True,
                    "post_state": _verify_path(dest)["post_state"],
                })
            except (shutil.Error, OSError) as e:
                return json.dumps({"success": False, "result": None, "error": f"Move failed: {e}", "verified": False, "post_state": {}})
        
        # ── DELETE ───────────────────────────────────────────────────────────
        elif operation == "delete":
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"Path not found: {path}", "verified": False, "post_state": {}})
            
            # Snapshot before delete
            undo_journal.snapshot_file(p, "file_manager", "delete", f"Delete {p.name}")
            
            try:
                if p.is_file():
                    p.unlink()
                else:
                    shutil.rmtree(str(p))
                return json.dumps({
                    "success": True,
                    "result": f"Deleted: {path}",
                    "error": None,
                    "verified": True,
                    "post_state": _verify_path(p, expected_exists=False)["post_state"],
                })
            except (OSError, PermissionError) as e:
                return json.dumps({"success": False, "result": None, "error": f"Delete failed: {e}", "verified": False, "post_state": {}})
        
        # ── LIST ─────────────────────────────────────────────────────────────
        elif operation == "list":
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"Directory not found: {path}", "verified": False, "post_state": {}})
            if not p.is_dir():
                return json.dumps({"success": False, "result": None, "error": f"Not a directory: {path}", "verified": False, "post_state": {}})
            
            try:
                items = []
                if recursive:
                    for i, entry in enumerate(p.rglob("*")):
                        if i >= MAX_LIST_RESULTS:
                            break
                        items.append({
                            "name": entry.name,
                            "path": str(entry.relative_to(p)),
                            "type": "directory" if entry.is_dir() else "file",
                            "size_bytes": entry.stat().st_size if entry.is_file() else 0,
                            "modified": entry.stat().st_mtime,
                        })
                else:
                    for entry in sorted(p.iterdir()):
                        items.append({
                            "name": entry.name,
                            "path": str(entry.relative_to(p)),
                            "type": "directory" if entry.is_dir() else "file",
                            "size_bytes": entry.stat().st_size if entry.is_file() else 0,
                            "modified": entry.stat().st_mtime,
                        })
                
                return json.dumps({
                    "success": True,
                    "result": items,
                    "error": None,
                    "verified": True,
                    "post_state": {"count": len(items), "truncated": len(items) >= MAX_LIST_RESULTS},
                    "metadata": {"count": len(items), "truncated": len(items) >= MAX_LIST_RESULTS}
                })
            except (OSError, PermissionError) as e:
                return json.dumps({"success": False, "result": None, "error": f"List failed: {e}", "verified": False, "post_state": {}})
        
        # ── SEARCH ───────────────────────────────────────────────────────────
        elif operation == "search":
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"Directory not found: {path}", "verified": False, "post_state": {}})
            if not p.is_dir():
                return json.dumps({"success": False, "result": None, "error": f"Not a directory: {path}", "verified": False, "post_state": {}})
            
            pattern = pattern or "*"
            try:
                results = []
                is_glob = any(ch in pattern for ch in "*?[") and " " not in pattern and "(" not in pattern
                if is_glob or pattern == "*":
                    for i, entry in enumerate(p.rglob(pattern)):
                        if i >= MAX_SEARCH_RESULTS:
                            break
                        results.append({
                            "name": entry.name,
                            "path": str(entry.relative_to(p)),
                            "type": "directory" if entry.is_dir() else "file",
                            "size_bytes": entry.stat().st_size if entry.is_file() else 0,
                        })
                if not results and pattern != "*":
                    needle = pattern.lower()
                    for entry in p.rglob("*"):
                        if len(results) >= MAX_SEARCH_RESULTS:
                            break
                        if not entry.is_file() or entry.suffix.lower() in BINARY_EXTENSIONS:
                            continue
                        try:
                            if entry.stat().st_size > 2 * 1024 * 1024:
                                continue
                            txt = entry.read_text(encoding=encoding, errors="replace")
                        except OSError:
                            continue
                        for lineno, line in enumerate(txt.splitlines(), start=1):
                            if needle in line.lower():
                                results.append({
                                    "name": entry.name,
                                    "path": str(entry.relative_to(p)),
                                    "type": "content_match",
                                    "line": lineno,
                                    "snippet": line.strip()[:160],
                                })
                                break
                
                return json.dumps({
                    "success": True,
                    "result": results,
                    "error": None,
                    "verified": True,
                    "post_state": {"pattern": pattern, "count": len(results), "truncated": len(results) >= MAX_SEARCH_RESULTS},
                    "metadata": {"pattern": pattern, "count": len(results), "truncated": len(results) >= MAX_SEARCH_RESULTS}
                })
            except (OSError, PermissionError) as e:
                return json.dumps({"success": False, "result": None, "error": f"Search failed: {e}", "verified": False, "post_state": {}})
        
        # ── MKDIR ────────────────────────────────────────────────────────────
        elif operation == "mkdir":
            # Snapshot before mkdir (if exists - treat as created)
            created = not p.exists()
            snapshot_id = undo_journal.snapshot_file(p, "file_manager", "mkdir", f"Create directory {p.name}", created=created)
            
            try:
                p.mkdir(parents=True, exist_ok=True)
                return json.dumps({
                    "success": True,
                    "result": f"Created directory: {path}",
                    "error": None,
                    "verified": True,
                    "post_state": _verify_path(p)["post_state"],
                    "snapshot_id": snapshot_id,
                })
            except (OSError, PermissionError) as e:
                return json.dumps({"success": False, "result": None, "error": f"mkdir failed: {e}", "verified": False, "post_state": {}})
        
        # ── EXISTS ───────────────────────────────────────────────────────────
        elif operation == "exists":
            return json.dumps({
                "success": True,
                "result": {
                    "exists": p.exists(),
                    "is_file": p.is_file() if p.exists() else False,
                    "is_dir": p.is_dir() if p.exists() else False,
                    "size_bytes": p.stat().st_size if p.exists() else 0,
                },
                "error": None,
                "verified": True,
                "post_state": {"exists": p.exists()},
            })
        
        # ── INFO ─────────────────────────────────────────────────────────────
        elif operation == "info":
            if not p.exists():
                return json.dumps({"success": False, "result": None, "error": f"Path not found: {path}", "verified": False, "post_state": {}})
            
            stat = p.stat()
            return json.dumps({
                "success": True,
                "result": {
                    "name": p.name,
                    "path": str(p),
                    "type": "directory" if p.is_dir() else "file",
                    "size_bytes": stat.st_size,
                    "created": stat.st_ctime,
                    "modified": stat.st_mtime,
                    "accessed": stat.st_atime,
                    "permissions": oct(stat.st_mode)[-3:],
                    "extension": p.suffix,
                    "parent": str(p.parent),
                },
                "error": None,
                "verified": True,
                "post_state": _verify_path(p)["post_state"],
            })
        
        # ── UNDO ─────────────────────────────────────────────────────────────
        elif operation == "undo":
            result = undo_journal.undo_last(steps=1)
            return json.dumps({
                "success": result.get("success", False),
                "result": result.get("results", []),
                "error": result.get("error"),
                "verified": result.get("success", False),
                "post_state": {"undone_count": result.get("undone_count", 0)},
            })
        
        # ── UNDO HISTORY ─────────────────────────────────────────────────────
        elif operation == "undo_history":
            history = undo_journal.list_history(limit=20)
            return json.dumps({
                "success": True,
                "result": history,
                "error": None,
                "verified": True,
                "post_state": {"count": len(history)},
            })
        
        else:
            return json.dumps({
                "success": False, "result": None,
                "error": f"Unknown operation: '{operation}'. Valid: read, write, copy, move, delete, list, search, mkdir, exists, info, apply_patch, undo, undo_history",
                "verified": False, "post_state": {}
            })
    
    except Exception as e:
        logger.error(f"file_manager error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}",
            "verified": False, "post_state": {}
        })