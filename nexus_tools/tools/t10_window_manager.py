"""
NEXUS AI v4.0 — Tool 10: Cross-platform window management.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Lists, focuses, resizes, minimizes, and manages application windows
across Windows, macOS, and Linux.
"""

import json
import logging
import time
import sys
from typing import Optional, List, Dict, Any, Tuple

logger = logging.getLogger("nexus.tool.window_manager")


def window_manager(
    action: str,
    window_title: Optional[str] = None,
    x: Optional[int] = None,
    y: Optional[int] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> str:
    """
    Manage desktop application windows: list, focus, resize, minimize, close, snap.
    
    Use this tool when: The user needs to find a window, switch to an application,
    resize or move a window, minimize, snap left/right, or restore windows.
    
    Args:
        action: One of: "list", "focus", "move", "resize", "minimize",
                "restore", "maximize", "snap_left", "snap_right", "close", "exists"
        window_title: Title (or substring) of the target window.
        x: X position for window (for "move" action).
        y: Y position for window (for "move" action).
        width: Window width (for "resize" action).
        height: Window height (for "resize" action).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result (list of windows for "list").
          - error (str or null): Error message if failed.
          - verified (bool): Post-action verification (mutating ops).
          - post_state (dict): Verified state after action (mutating ops).
    
    Examples:
        >>> window_manager("list")
        >>> window_manager("focus", window_title="Notepad")
        >>> window_manager("resize", window_title="Chrome", width=1280, height=720)
    """
    time.perf_counter()
    
    try:
        if sys.platform == "win32":
            return _windows_window_manager(action, window_title, x, y, width, height)
        elif sys.platform == "darwin":
            return _macos_window_manager(action, window_title, x, y, width, height)
        else:
            return _linux_window_manager(action, window_title, x, y, width, height)
    
    except Exception as e:
        logger.error(f"window_manager error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}",
            "verified": False, "post_state": {}
        })


def _get_windows() -> List[Dict[str, Any]]:
    """Get list of all open windows, resilient to transient WinError 1400 invalid handles."""
    windows: List[Dict[str, Any]] = []
    try:
        import pygetwindow as gw

        for w in gw.getWindowsWithTitle(""):
            try:
                title = str(w.title or "").strip()
                if title:
                    windows.append({
                        "title": title,
                        "x": w.left,
                        "y": w.top,
                        "width": w.width,
                        "height": w.height,
                        "is_minimized": w.isMinimized,
                        "is_maximized": w.isMaximized,
                        "is_active": w.isActive,
                    })
            except Exception:
                continue
        return windows
    except Exception:
        pass

    if sys.platform != "win32":
        return []
    try:
        import ctypes
        import ctypes.wintypes as wt

        u32, _, _ = _get_win32_libs()
        fg = int(u32.GetForegroundWindow() or 0)
        enum_proc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

        def _cb(hwnd: int, _lp: int) -> bool:
            try:
                if not u32.IsWindow(hwnd) or not u32.IsWindowVisible(hwnd):
                    return True
                buf = ctypes.create_unicode_buffer(256)
                n = int(u32.GetWindowTextW(hwnd, buf, 256) or 0)
                title = buf.value[:n].strip()
                if not title:
                    return True
                rc = wt.RECT()
                if not u32.GetWindowRect(hwnd, ctypes.byref(rc)):
                    return True
                windows.append({
                    "title": title,
                    "x": int(rc.left),
                    "y": int(rc.top),
                    "width": int(rc.right - rc.left),
                    "height": int(rc.bottom - rc.top),
                    "is_minimized": bool(u32.IsIconic(hwnd)),
                    "is_maximized": bool(u32.IsZoomed(hwnd)),
                    "is_active": int(hwnd) == fg,
                })
            except Exception:
                pass
            return True

        u32.EnumWindows(enum_proc(_cb), 0)
    except Exception:
        pass
    return windows


_PRIVATE_USER32 = None
_PRIVATE_KERNEL32 = None
_PRIVATE_DWMAPI = None


def _get_win32_libs():
    """Return private WinDLL handles with explicit 64-bit signatures (or MagicMock in tests)."""
    global _PRIVATE_USER32, _PRIVATE_KERNEL32, _PRIVATE_DWMAPI
    import ctypes
    import ctypes.wintypes as wt

    if type(getattr(ctypes.windll, "user32", None)).__name__ == "MagicMock":
        return ctypes.windll.user32, getattr(ctypes.windll, "kernel32", None), None

    if _PRIVATE_USER32 is None:
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        hmonitor_t = getattr(wt, "HMONITOR", wt.HANDLE)
        for fn_name, argtypes, restype in (
            ("PostMessageW", [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM], wt.BOOL),
            ("PeekMessageW", [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT], wt.BOOL),
            ("ShowWindow", [wt.HWND, ctypes.c_int], wt.BOOL),
            ("MoveWindow", [wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.BOOL], wt.BOOL),
            ("GetWindowRect", [wt.HWND, ctypes.POINTER(wt.RECT)], wt.BOOL),
            ("IsWindow", [wt.HWND], wt.BOOL),
            ("IsIconic", [wt.HWND], wt.BOOL),
            ("IsZoomed", [wt.HWND], wt.BOOL),
            ("GetForegroundWindow", [], wt.HWND),
            ("SetForegroundWindow", [wt.HWND], wt.BOOL),
            ("BringWindowToTop", [wt.HWND], wt.BOOL),
            ("AllowSetForegroundWindow", [wt.DWORD], wt.BOOL),
            ("AttachThreadInput", [wt.DWORD, wt.DWORD, wt.BOOL], wt.BOOL),
            ("GetWindowThreadProcessId", [wt.HWND, ctypes.POINTER(wt.DWORD)], wt.DWORD),
            ("GetWindowTextLengthW", [wt.HWND], ctypes.c_int),
            ("GetWindowTextW", [wt.HWND, wt.LPWSTR, ctypes.c_int], ctypes.c_int),
            ("MonitorFromWindow", [wt.HWND, wt.DWORD], hmonitor_t),
            ("GetMonitorInfoW", [hmonitor_t, ctypes.c_void_p], wt.BOOL),
            ("SetWindowPos", [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT], wt.BOOL),
        ):
            fn = getattr(u32, fn_name, None)
            if fn is not None:
                fn.argtypes = argtypes
                fn.restype = restype
        _PRIVATE_USER32 = u32

    if _PRIVATE_KERNEL32 is None:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentThreadId.argtypes = []
        k32.GetCurrentThreadId.restype = wt.DWORD
        _PRIVATE_KERNEL32 = k32

    if _PRIVATE_DWMAPI is None:
        try:
            dwm = ctypes.WinDLL("dwmapi", use_last_error=True)
            dwm.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
            dwm.DwmGetWindowAttribute.restype = ctypes.c_long
            _PRIVATE_DWMAPI = dwm
        except Exception:
            _PRIVATE_DWMAPI = False

    return _PRIVATE_USER32, _PRIVATE_KERNEL32, (_PRIVATE_DWMAPI or None)


def _get_window_title_win32(user32: Any, hwnd: int) -> str:
    import ctypes

    try:
        n = int(user32.GetWindowTextLengthW(int(hwnd)) or 0)
        if n <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(int(hwnd), buf, n + 1)
        return str(buf.value or "")
    except Exception:
        return ""


def _same_foreground_or_pid(user32: Any, target_hwnd: int) -> Tuple[bool, int]:
    """Return (matches_fg_hwnd_or_pid, fg_hwnd)."""
    import ctypes
    import ctypes.wintypes as wt

    try:
        fg_hw = int(user32.GetForegroundWindow() or 0)
        if not fg_hw:
            return False, 0
        if fg_hw == int(target_hwnd):
            return True, fg_hw
        p1, p2 = wt.DWORD(0), wt.DWORD(0)
        user32.GetWindowThreadProcessId(fg_hw, ctypes.byref(p1))
        user32.GetWindowThreadProcessId(int(target_hwnd), ctypes.byref(p2))
        return bool(p1.value and p1.value == p2.value), fg_hw
    except Exception:
        return False, 0


def find_window(target: str) -> Dict[str, Any]:
    """Unified window resolver supporting title substring, Win11 normalization, and .exe name."""
    raw = str(target or "").strip()
    if not raw:
        return {"win": None, "hwnd": None, "title": ""}
    win = _find_window(raw)
    hwnd = getattr(win, "_hWnd", None) if win is not None else None
    title = getattr(win, "title", None) if win is not None else None
    if not hwnd and sys.platform == "win32":
        try:
            from nexus_tools.screen_probe import find_window_by_app

            cleaned = raw.lstrip("*• \t").strip()
            tail = cleaned.rsplit(" - ", 1)[-1].strip() if " - " in cleaned else cleaned
            hwnd = find_window_by_app(raw) or (find_window_by_app(tail) if tail else None)
            if not hwnd and raw.lower() in ("browser", "web browser", "web"):
                hwnd = find_window_by_app("chrome") or find_window_by_app("msedge")
        except Exception:
            hwnd = None
    return {"win": win, "hwnd": int(hwnd) if hwnd else None, "title": str(title or raw)}


def _find_window(window_title: str):
    """Find a window by title substring, normalizing Win11 leading symbols/tokens."""
    import pygetwindow as gw

    try:
        raw = str(window_title or "").strip()
        if not raw:
            return None
        windows = gw.getWindowsWithTitle(raw)
        if windows:
            return windows[0]

        cleaned = raw.lstrip("*• \t").strip()
        candidates = [raw]
        if raw.lower().endswith(".exe"):
            candidates.append(raw[:-4])
        if cleaned and cleaned != raw:
            candidates.append(cleaned)
            if cleaned.lower().endswith(".exe"):
                candidates.append(cleaned[:-4])
        for sep in (" - ", " — "):
            if sep in cleaned:
                tail = cleaned.rsplit(sep, 1)[-1].strip()
                if tail and tail not in candidates:
                    candidates.append(tail)

        all_wins = gw.getWindowsWithTitle("")
        for cand in candidates:
            cand_low = cand.lower()
            for w in all_wins:
                try:
                    if cand_low in (w.title or "").lower():
                        return w
                except Exception:
                    continue

        if sys.platform == "win32":
            import ctypes
            import ctypes.wintypes as wt
            import psutil

            want_base = raw.lower().removesuffix(".exe")
            user32, _, _ = _get_win32_libs()
            for w in all_wins:
                try:
                    hwnd = getattr(w, "_hWnd", None)
                    if not hwnd or not (w.title or "").strip():
                        continue
                    pid = wt.DWORD()
                    user32.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
                    pname = psutil.Process(pid.value).name().lower()
                    if pname == raw.lower() or pname.removesuffix(".exe") == want_base:
                        return w
                except Exception:
                    continue

        return None
    except Exception:
        return None


def focus_window_verified(target: Any) -> Dict[str, Any]:
    """Focus target window (title, .exe, or HWND) and verify foreground HWND/PID."""
    if sys.platform != "win32":
        return {"success": False, "focus_failed": True, "verified": False, "unverified_claim_guard": True, "error": "Windows-only"}
    import ctypes
    import ctypes.wintypes as wt

    user32, kernel32, _ = _get_win32_libs()
    win = None
    if isinstance(target, int) and target > 0:
        hwnd = int(target)
        title = _get_window_title_win32(user32, hwnd) or str(hwnd)
    else:
        found = find_window(str(target or ""))
        win = found.get("win")
        hwnd = found.get("hwnd")
        title = found.get("title") or str(target or "")
    if not hwnd:
        actual = _get_window_title_win32(user32, int(user32.GetForegroundWindow() or 0)) or "unknown"
        return {
            "success": False,
            "focus_failed": True,
            "verified": False,
            "unverified_claim_guard": True,
            "actual_title": actual,
            "error": f"No window found matching '{target}' (foreground is '{actual}').",
            "evidence": {"foreground_verified": False},
        }

    # Fast short-circuit (<20ms) if already foreground by HWND or owning PID
    same_fg, fg_hwnd = _same_foreground_or_pid(user32, hwnd)
    if same_fg:
        return {
            "success": True,
            "already_focused": True,
            "hwnd": fg_hwnd or hwnd,
            "title": title,
            "verified": True,
            "evidence": {"foreground_verified": True, "already_focused": True},
        }

    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE

    msg = wt.MSG()
    cur_tid = int(kernel32.GetCurrentThreadId()) if kernel32 is not None else 0
    for _ in range(3):
        fg_hw = int(user32.GetForegroundWindow() or 0)
        fg_tid = int(user32.GetWindowThreadProcessId(fg_hw, None) or 0) if fg_hw else 0
        attached = False
        try:
            user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
            if cur_tid and fg_tid and fg_tid != cur_tid:
                attached = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
            user32.AllowSetForegroundWindow(0xFFFFFFFF)  # ASFW_ANY
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        except Exception:
            pass
        finally:
            if attached:
                try:
                    user32.AttachThreadInput(cur_tid, fg_tid, False)
                except Exception:
                    pass
        time.sleep(0.05)
        same_fg, fg_hwnd = _same_foreground_or_pid(user32, hwnd)
        if same_fg:
            return {
                "success": True,
                "already_focused": False,
                "hwnd": fg_hwnd or hwnd,
                "title": title,
                "verified": True,
                "evidence": {"foreground_verified": True, "already_focused": False},
            }

    if win is not None:
        try:
            win.activate()
            time.sleep(0.05)
        except Exception:
            pass
        same_fg, fg_hwnd = _same_foreground_or_pid(user32, hwnd)
        if same_fg:
            return {
                "success": True,
                "already_focused": False,
                "hwnd": fg_hwnd or hwnd,
                "title": title,
                "verified": True,
                "evidence": {"foreground_verified": True, "already_focused": False},
            }

    fg_hwnd_now = int(user32.GetForegroundWindow() or 0)
    actual_title = _get_window_title_win32(user32, fg_hwnd_now) or "unknown"
    return {
        "success": False,
        "focus_failed": True,
        "verified": False,
        "unverified_claim_guard": True,
        "hwnd": hwnd,
        "actual_title": actual_title,
        "error": f"Could not bring '{title}' to foreground (foreground is '{actual_title}').",
        "evidence": {"foreground_verified": False},
    }


def snap_window(hwnd: int, direction: str, title: str = "") -> Dict[str, Any]:
    """Deterministically snap a window to a monitor work-area region with DWM border compensation."""
    import ctypes
    import ctypes.wintypes as wt

    user32, _, dwmapi = _get_win32_libs()

    class _MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wt.DWORD),
            ("rcMonitor", wt.RECT),
            ("rcWork", wt.RECT),
            ("dwFlags", wt.DWORD),
        ]

    if user32.IsIconic(int(hwnd)) or user32.IsZoomed(int(hwnd)):
        user32.ShowWindow(int(hwnd), 9)  # SW_RESTORE
    hmon = user32.MonitorFromWindow(int(hwnd), 2)  # MONITOR_DEFAULTTONEAREST
    mi = _MONITORINFO()
    mi.cbSize = ctypes.sizeof(_MONITORINFO)
    if not (hmon and user32.GetMonitorInfoW(hmon, ctypes.byref(mi))):
        return {
            "success": False,
            "verified": False,
            "unverified_claim_guard": True,
            "result": None,
            "error": "Could not query monitor work area for snap",
            "post_state": {},
            "evidence": {"rect_moved": False},
        }

    wk = mi.rcWork
    work_w = max(100, int(wk.right) - int(wk.left))
    work_h = max(100, int(wk.bottom) - int(wk.top))
    half_w = work_w // 2
    half_h = work_h // 2
    norm = direction.lower().replace("snap_", "")
    if norm == "left":
        tx, ty, tw, th = int(wk.left), int(wk.top), half_w, work_h
    elif norm == "right":
        tx, ty, tw, th = int(wk.left) + half_w, int(wk.top), work_w - half_w, work_h
    elif norm == "top":
        tx, ty, tw, th = int(wk.left), int(wk.top), work_w, half_h
    elif norm == "bottom":
        tx, ty, tw, th = int(wk.left), int(wk.top) + half_h, work_w, work_h - half_h
    else:  # maximize
        tx, ty, tw, th = int(wk.left), int(wk.top), work_w, work_h

    # Compensate for invisible Win11 DWM extended frame borders
    if dwmapi is not None:
        try:
            wr, ex = wt.RECT(), wt.RECT()
            if user32.GetWindowRect(int(hwnd), ctypes.byref(wr)) and dwmapi.DwmGetWindowAttribute(
                int(hwnd), 9, ctypes.byref(ex), ctypes.sizeof(ex)
            ) == 0:
                tx -= (int(ex.left) - int(wr.left))
                ty -= (int(ex.top) - int(wr.top))
                tw += (int(wr.right) - int(wr.left)) - (int(ex.right) - int(ex.left))
                th += (int(wr.bottom) - int(wr.top)) - (int(ex.bottom) - int(ex.top))
        except Exception:
            pass

    user32.SetWindowPos(int(hwnd), 0, int(tx), int(ty), int(tw), int(th), 0x0014)  # SWP_NOZORDER | SWP_NOACTIVATE
    vr = wt.RECT()
    rect_ok = bool(user32.GetWindowRect(int(hwnd), ctypes.byref(vr)))
    snap_ok = rect_ok
    if rect_ok:
        if norm == "right":
            snap_ok = int(vr.left) >= (int(wk.left) + half_w - 40)
        elif norm == "left":
            snap_ok = int(vr.left) <= (int(wk.left) + 40)
        elif norm == "bottom":
            snap_ok = int(vr.top) >= (int(wk.top) + half_h - 40)
        elif norm == "top":
            snap_ok = int(vr.top) <= (int(wk.top) + 40)
    rect_after = {"left": int(vr.left), "top": int(vr.top), "right": int(vr.right), "bottom": int(vr.bottom)}
    same_fg, _ = _same_foreground_or_pid(user32, int(hwnd))
    out: Dict[str, Any] = {
        "success": snap_ok,
        "verified": snap_ok,
        "result": f"Snapped {title or hwnd} ({direction})" if snap_ok else None,
        "error": None if snap_ok else f"Snap {direction} rect verification failed (left={vr.left}, top={vr.top})",
        "post_state": rect_after,
        "evidence": {"rect_after": rect_after, "rect_moved": snap_ok, "foreground_verified": same_fg},
    }
    if not snap_ok:
        out["unverified_claim_guard"] = True
    return out


def _verify_window_state(window_title: str, expected_action: str) -> Dict[str, Any]:
    """Verify window state after action by re-querying."""
    try:
        import pygetwindow as gw
        time.sleep(0.1)  # Wait ~100ms for state to settle
        
        windows = gw.getWindowsWithTitle(window_title)
        if not windows:
            # Try case-insensitive search
            for w in gw.getWindowsWithTitle(""):
                try:
                    if window_title.lower() in w.title.lower():
                        windows = [w]
                        break
                except Exception:
                    continue
        
        if windows:
            w = windows[0]
            return {
                "verified": True,
                "post_state": {
                    "title": w.title,
                    "x": w.left,
                    "y": w.top,
                    "width": w.width,
                    "height": w.height,
                    "is_minimized": w.isMinimized,
                    "is_maximized": w.isMaximized,
                    "is_active": w.isActive,
                }
            }
        else:
            if expected_action == "close":
                return {"verified": True, "post_state": {"closed": True}}
            return {"verified": False, "post_state": {}, "error": "Window not found after action"}
    except Exception as e:
        return {"verified": False, "post_state": {}, "error": str(e)}


def _windows_window_manager(action, window_title, x, y, width, height):
    """Window management on Windows."""
    try:
        import importlib.util

        if importlib.util.find_spec("pygetwindow") is None:
            raise ImportError("pygetwindow")
        
        if action == "list":
            windows = _get_windows()
            return json.dumps({
                "success": True,
                "result": windows[:100],
                "error": None,
                "verified": True,
                "post_state": {"count": len(windows)},
                "metadata": {"count": len(windows), "platform": "Windows"}
            })
        
        elif action in ("focus", "move", "resize", "minimize", "restore", "maximize", "snap_left", "snap_right", "close", "exists"):
            import ctypes
            import ctypes.wintypes as wintypes

            user32, _, _ = _get_win32_libs()
            if action in ("snap_left", "snap_right") and not window_title:
                fg_hwnd = int(user32.GetForegroundWindow() or 0)
                if not fg_hwnd:
                    return json.dumps({
                        "success": False, "verified": False, "unverified_claim_guard": True,
                        "result": None, "error": "No active foreground window to snap", "post_state": {},
                    })
                return json.dumps(snap_window(fg_hwnd, action, title=_get_window_title_win32(user32, fg_hwnd)))
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required for this action", "verified": False, "post_state": {}})

            found = find_window(window_title)
            win, hwnd, title = found["win"], found["hwnd"], found["title"]
            if not win and not hwnd:
                return json.dumps({"success": False, "result": None, "error": f"No window found matching: '{window_title}'", "verified": False, "unverified_claim_guard": True, "post_state": {}})

            if action == "exists":
                return json.dumps({"success": True, "result": True, "error": None, "verified": True, "post_state": {"exists": True, "hwnd": hwnd}})

            if action == "focus":
                res = focus_window_verified(int(hwnd) if hwnd else window_title)
                if not res.get("success"):
                    res.setdefault("post_state", _verify_window_state(title, "focus").get("post_state", {}))
                    res["result"] = None
                    return json.dumps(res)
                verified_state = _verify_window_state(title, "focus")
                res.update({
                    "result": f"Focused: {title}",
                    "error": None,
                    "verified": bool(verified_state["verified"] or res.get("verified")),
                    "post_state": verified_state["post_state"] or {"hwnd": hwnd, "title": title},
                })
                return json.dumps(res)

            elif action in ("snap_left", "snap_right"):
                if not hwnd:
                    return json.dumps({"success": False, "verified": False, "unverified_claim_guard": True, "result": None, "error": f"No HWND for '{title}' to snap", "post_state": {}})
                return json.dumps(snap_window(int(hwnd), action, title=title))

            elif action == "move":
                if x is None or y is None:
                    return json.dumps({"success": False, "result": None, "error": "x and y required for move action", "verified": False, "post_state": {}})
                if hwnd:
                    rect = wintypes.RECT()
                    if user32.GetWindowRect(int(hwnd), ctypes.byref(rect)):
                        user32.MoveWindow(int(hwnd), int(x), int(y), max(1, rect.right - rect.left), max(1, rect.bottom - rect.top), True)
                elif win is not None:
                    win.moveTo(x, y)
                verified_state = _verify_window_state(title, "move")
                return json.dumps({
                    "success": True,
                    "result": f"Moved to ({x}, {y})",
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })

            elif action == "resize":
                if width is None or height is None:
                    return json.dumps({"success": False, "result": None, "error": "width and height required for resize action", "verified": False, "post_state": {}})
                if hwnd:
                    rect = wintypes.RECT()
                    if user32.GetWindowRect(int(hwnd), ctypes.byref(rect)):
                        user32.MoveWindow(int(hwnd), rect.left, rect.top, int(width), int(height), True)
                elif win is not None:
                    win.resizeTo(width, height)
                verified_state = _verify_window_state(title, "resize")
                return json.dumps({
                    "success": True,
                    "result": f"Resized to {width}x{height}",
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })

            elif action == "minimize":
                if hwnd:
                    user32.ShowWindow(int(hwnd), 6)  # SW_MINIMIZE
                elif win is not None:
                    win.minimize()
                verified_state = _verify_window_state(title, "minimize")
                return json.dumps({
                    "success": True,
                    "verified": verified_state["verified"],
                    "result": "Window minimized",
                    "error": None,
                    "post_state": verified_state["post_state"],
                })

            elif action == "restore":
                if hwnd:
                    user32.ShowWindow(int(hwnd), 9)  # SW_RESTORE
                elif win is not None:
                    win.restore()
                verified_state = _verify_window_state(title, "restore")
                return json.dumps({
                    "success": True,
                    "result": "Window restored",
                    "error": None,
                    "verified": verified_state["verified"],
                    "post_state": verified_state["post_state"],
                })

            elif action == "maximize":
                if hwnd:
                    user32.ShowWindow(int(hwnd), 3)  # SW_MAXIMIZE
                elif win is not None:
                    win.maximize()
                verified_state = _verify_window_state(title, "maximize")
                return json.dumps({
                    "success": True,
                    "verified": verified_state["verified"],
                    "result": "Window maximized",
                    "error": None,
                    "post_state": verified_state["post_state"],
                })

            elif action == "close":
                if hwnd:
                    user32.PostMessageW(int(hwnd), 0x0010, 0, 0)  # WM_CLOSE
                    closed_ok = False
                    for _ in range(15):
                        time.sleep(0.1)
                        if not user32.IsWindow(int(hwnd)):
                            closed_ok = True
                            break
                    post_state = {"closed": closed_ok, "hwnd": int(hwnd)}
                else:
                    win.close()
                    verified_state = _verify_window_state(window_title, "close")
                    closed_ok = bool(verified_state.get("verified"))
                    post_state = verified_state["post_state"]
                return json.dumps({
                    "success": closed_ok,
                    "result": "Window closed" if closed_ok else None,
                    "error": None if closed_ok else (
                        f"Window '{title}' did not close — stayed open (likely an unsaved-changes Save/Don't Save dialog "
                        "is blocking close — click 'Don't save' or press Alt+N/Enter to dismiss it)"
                    ),
                    "verified": closed_ok,
                    "post_state": post_state,
                })
        
        else:
            return json.dumps({
                "success": False, "result": None,
                "error": f"Unknown action: '{action}'",
                "verified": False, "post_state": {}
            })
    
    except ImportError:
        return json.dumps({
            "success": False, "result": None,
            "error": "pygetwindow not installed. Install with: pip install pygetwindow pyrect",
            "verified": False, "post_state": {}
        })


def _macos_window_manager(action, window_title, x, y, width, height):
    """Window management on macOS using applescript."""
    import subprocess
    
    if action == "list":
        script = '''
        tell application "System Events"
            set windowList to {}
            repeat with proc in every process whose visible is true
                set procName to name of proc
                try
                    repeat with win in windows of proc
                        set winTitle to title of win
                        if winTitle is not "" then
                            set end of windowList to {name:procName, title:winTitle}
                        end if
                    end repeat
                end try
            end repeat
            return windowList
        end tell
        '''
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        windows = []
        for line in result.stdout.strip().split(","):
            if line.strip():
                windows.append({"title": line.strip()})
        return json.dumps({"success": True, "result": windows, "error": None, "metadata": {"platform": "macOS"}})
    
    else:
        if not window_title:
            return json.dumps({"success": False, "result": None, "error": "window_title required"})
        
        if action == "focus":
            script = f'''
            tell application "{window_title}"
                activate
            end tell
            '''
        elif action == "close":
            script = f'''
            tell application "{window_title}"
                close window 1
            end tell
            '''
        elif action == "minimize":
            script = f'''
            tell application "System Events"
                tell process "{window_title}"
                    set miniaturized of window 1 to true
                end tell
            end tell
            '''
        elif action == "restore":
            script = f'''
            tell application "System Events"
                tell process "{window_title}"
                    set miniaturized of window 1 to false
                end tell
            end tell
            '''
        else:
            return json.dumps({"success": False, "result": None, "error": f"Action '{action}' not supported on macOS"})
        
        try:
            subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return json.dumps({"success": True, "result": f"{action} performed on {window_title}", "error": None})
        except Exception as e:
            return json.dumps({"success": False, "result": None, "error": str(e)})


def _linux_window_manager(action, window_title, x, y, width, height):
    """Window management on Linux using wmctrl."""
    import subprocess
    
    try:
        if action == "list":
            result = subprocess.run(
                ["wmctrl", "-l"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            windows = []
            for line in result.stdout.strip().split("\n"):
                if line:
                    parts = line.split(None, 3)
                    if len(parts) >= 4:
                        windows.append({
                            "id": parts[0],
                            "desktop": parts[1],
                            "pid": parts[2],
                            "title": parts[3],
                        })
                    elif len(parts) >= 1:
                        windows.append({"id": parts[0], "title": line})
            return json.dumps({"success": True, "result": windows, "error": None, "metadata": {"platform": "Linux"}})
        
        elif action == "focus":
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required"})
            subprocess.run(
                ["wmctrl", "-a", window_title],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return json.dumps({"success": True, "result": f"Focused: {window_title}", "error": None})
        
        elif action == "close":
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required"})
            subprocess.run(
                ["wmctrl", "-c", window_title],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return json.dumps({"success": True, "result": f"Closed: {window_title}", "error": None})
        
        else:
            return json.dumps({"success": False, "result": None, "error": f"Action '{action}' not supported on Linux"})
    
    except FileNotFoundError:
        return json.dumps({
            "success": False, "result": None,
            "error": "wmctrl not installed. Install with: sudo apt-get install wmctrl (or equivalent)"
        })