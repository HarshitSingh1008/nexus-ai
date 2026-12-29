"""NEXUS AI v6.1 — Pure local (<50ms / <100ms) OS fast-path actions (zero LLM, private WinDLL)."""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from collections import deque
from pathlib import Path
from typing import Any, Dict, List

_PRIVATE_U32: Any = None
_PRIVATE_K32: Any = None


def _get_win32() -> tuple[Any, Any]:
    global _PRIVATE_U32, _PRIVATE_K32
    if sys.platform != "win32":
        return None, None
    if _PRIVATE_U32 is None:
        import ctypes.wintypes as w

        u32 = ctypes.WinDLL("user32")
        k32 = ctypes.WinDLL("kernel32")
        try:
            u32.GetForegroundWindow.argtypes = []
            u32.GetForegroundWindow.restype = w.HWND
            u32.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
            u32.ShowWindow.restype = w.BOOL
            u32.MoveWindow.argtypes = [w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.BOOL]
            u32.MoveWindow.restype = w.BOOL
            u32.SetForegroundWindow.argtypes = [w.HWND]
            u32.SetForegroundWindow.restype = w.BOOL
            u32.FindWindowW.argtypes = [w.LPCWSTR, w.LPCWSTR]
            u32.FindWindowW.restype = w.HWND
            u32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
            u32.PostMessageW.restype = w.BOOL
            u32.SystemParametersInfoW.argtypes = [w.UINT, w.UINT, ctypes.c_void_p, w.UINT]
            u32.SystemParametersInfoW.restype = w.BOOL
            u32.OpenClipboard.argtypes = [w.HWND]
            u32.OpenClipboard.restype = w.BOOL
            u32.CloseClipboard.argtypes = []
            u32.CloseClipboard.restype = w.BOOL
            u32.EmptyClipboard.argtypes = []
            u32.EmptyClipboard.restype = w.BOOL
            u32.GetClipboardData.argtypes = [w.UINT]
            u32.GetClipboardData.restype = w.HANDLE
            u32.SetClipboardData.argtypes = [w.UINT, w.HANDLE]
            u32.SetClipboardData.restype = w.HANDLE
            k32.GlobalAlloc.argtypes = [w.UINT, ctypes.c_size_t]
            k32.GlobalAlloc.restype = w.HGLOBAL
            k32.GlobalLock.argtypes = [w.HGLOBAL]
            k32.GlobalLock.restype = ctypes.c_void_p
            k32.GlobalUnlock.argtypes = [w.HGLOBAL]
            k32.GlobalUnlock.restype = w.BOOL
        except Exception:
            pass
        _PRIVATE_U32, _PRIVATE_K32 = u32, k32
    return _PRIVATE_U32, _PRIVATE_K32


def read_clipboard_text(max_chars: int = 500) -> str:
    """Read CF_UNICODETEXT from Windows clipboard safely."""
    u32, k32 = _get_win32()
    if u32 is None or not u32.OpenClipboard(None):
        return ""
    try:
        h = u32.GetClipboardData(13)  # CF_UNICODETEXT
        if not h:
            return ""
        ptr = k32.GlobalLock(h)
        if not ptr:
            return ""
        try:
            return str(ctypes.wstring_at(ptr))[:max_chars]
        finally:
            k32.GlobalUnlock(h)
    finally:
        u32.CloseClipboard()


def write_clipboard_text(text: str) -> bool:
    """Write text to Windows clipboard as CF_UNICODETEXT."""
    u32, k32 = _get_win32()
    if u32 is None or not u32.OpenClipboard(None):
        return False
    try:
        u32.EmptyClipboard()
        raw = (str(text or "") + "\0").encode("utf-16-le")
        h = k32.GlobalAlloc(0x0042, len(raw))  # GMEM_MOVEABLE | GMEM_ZEROINIT
        if not h:
            return False
        ptr = k32.GlobalLock(h)
        if not ptr:
            return False
        try:
            ctypes.memmove(ptr, raw, len(raw))
        finally:
            k32.GlobalUnlock(h)
        return bool(u32.SetClipboardData(13, h))
    finally:
        u32.CloseClipboard()


def focus_window(target: str) -> Dict[str, Any]:
    """Find matching visible window by case-insensitive substring and bring to foreground."""
    needle = str(target or "").strip().lower()
    if not needle:
        return {"success": False, "error": "Window target required."}
    try:
        import pygetwindow as gw

        for win in gw.getAllWindows():
            try:
                title = str(getattr(win, "title", "") or "").strip()
                if title and needle in title.lower():
                    if getattr(win, "isMinimized", False):
                        win.restore()
                    win.activate()
                    return {"success": True, "result": f"Focused window: {title}", "verified": True}
            except Exception:
                continue
    except Exception as exc:
        return {"success": False, "error": str(exc)}
    return {"success": False, "error": f"No visible window matching '{target}'."}


def snap_active_window(mode: str) -> Dict[str, Any]:
    """Snap left/right or maximize the active foreground window within Windows work area."""
    u32, _ = _get_win32()
    if u32 is None:
        return {"success": False, "error": "Win32 only"}
    hwnd = int(u32.GetForegroundWindow() or 0)
    if not hwnd:
        return {"success": False, "error": "No foreground window"}
    if mode == "maximize":
        u32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
        return {"success": True, "result": "Maximized active window.", "verified": True}

    import ctypes.wintypes as w

    rc = w.RECT()
    if not u32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rc), 0):
        return {"success": False, "error": "Failed to query work area"}
    u32.ShowWindow(hwnd, 9)  # SW_RESTORE
    ww, wh = int(rc.right - rc.left), int(rc.bottom - rc.top)
    half = ww // 2
    x = int(rc.left) if mode == "left" else int(rc.left + half)
    u32.MoveWindow(hwnd, x, int(rc.top), half, wh, True)
    return {"success": True, "result": f"Snapped window {mode}.", "verified": True}


def minimize_all_windows() -> Dict[str, Any]:
    """Minimize all windows / show desktop cleanly via Shell_TrayWnd."""
    u32, _ = _get_win32()
    if u32 is None:
        return {"success": False, "error": "Win32 only"}
    tray = int(u32.FindWindowW("Shell_TrayWnd", None) or 0)
    if tray:
        u32.PostMessageW(tray, 0x0111, 419, 0)  # WM_COMMAND, MIN_ALL
        return {"success": True, "result": "Minimized all windows.", "verified": True}
    return {"success": False, "error": "Shell_TrayWnd not found"}


def open_bookmark_url(url: str) -> Dict[str, Any]:
    ok = webbrowser.open(url)
    return {"success": bool(ok), "result": f"Opened {url}", "verified": bool(ok)}


def find_local_files(query: str, max_results: int = 5) -> Dict[str, Any]:
    """Instant file lookup via Everything CLI (es.exe) or breadth-limited local folder scan (<90ms)."""
    q = str(query or "").strip()
    if not q:
        return {"success": False, "error": "File query required."}

    es = shutil.which("es") or (r"C:\Program Files\Everything\es.exe" if Path(r"C:\Program Files\Everything\es.exe").exists() else None)
    if es:
        try:
            proc = subprocess.run(
                [es, "-n", str(max_results), q],
                capture_output=True,
                text=True,
                timeout=0.5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            )
            hits = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()][:max_results]
            if hits:
                return {"success": True, "result": "Found:\n" + "\n".join(hits), "matches": hits, "verified": True}
        except Exception:
            pass

    q_low = q.lower()
    roots = [
        Path.home() / "Desktop",
        Path.home() / "OneDrive" / "Desktop",
        Path.home() / "Documents",
        Path.home() / "Downloads",
    ]
    matches: List[str] = []
    deadline = time.perf_counter() + 0.085
    queue: deque[tuple[Path, int]] = deque((r, 0) for r in roots if r.is_dir())
    while queue and len(matches) < max_results and time.perf_counter() < deadline:
        cur, depth = queue.popleft()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    if time.perf_counter() >= deadline:
                        break
                    if q_low in entry.name.lower():
                        matches.append(entry.path)
                        if len(matches) >= max_results:
                            break
                    if depth < 3 and entry.is_dir(follow_symlinks=False) and not entry.name.startswith("."):
                        queue.append((Path(entry.path), depth + 1))
        except OSError:
            continue

    if matches:
        return {"success": True, "result": "Found:\n" + "\n".join(matches), "matches": matches, "verified": True}
    return {"success": False, "error": f"No files matching '{q}' found in Desktop/Documents/Downloads."}


def execute_os_fast_path(intent: Dict[str, Any]) -> Dict[str, Any]:
    """Dispatch an unambiguous local OS fast-path action."""
    act = str(intent.get("action") or "")
    if act == "focus_window":
        return focus_window(str(intent.get("target") or ""))
    if act in ("snap_left", "snap_right", "maximize_window"):
        return snap_active_window("left" if act == "snap_left" else ("right" if act == "snap_right" else "maximize"))
    if act == "minimize_all":
        return minimize_all_windows()
    if act == "read_clipboard":
        txt = read_clipboard_text(500)
        return {"success": True, "result": txt or "(Clipboard is empty)", "verified": True}
    if act == "write_clipboard":
        ok = write_clipboard_text(str(intent.get("text") or ""))
        return {"success": ok, "result": "Copied to clipboard." if ok else "Clipboard write failed.", "verified": ok}
    if act == "open_bookmark":
        return open_bookmark_url(str(intent.get("url") or ""))
    if act == "find_file":
        return find_local_files(str(intent.get("query") or ""))
    return {"success": False, "error": f"Unknown OS fast-path: {act}"}
