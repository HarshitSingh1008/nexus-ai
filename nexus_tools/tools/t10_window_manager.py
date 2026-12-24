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
from typing import Optional, List, Dict, Any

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
    """Get list of all open windows using pygetwindow."""
    try:
        import pygetwindow as gw
        
        windows = []
        for w in gw.getWindowsWithTitle(""):
            try:
                if w.title.strip():
                    windows.append({
                        "title": w.title,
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
    except ImportError:
        return []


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

        # Process-name fallback (e.g. 'chrome.exe' or 'notepad.exe' -> matching PID exe)
        if sys.platform == "win32":
            import ctypes
            import ctypes.wintypes as wt
            import psutil

            want_base = raw.lower().removesuffix(".exe")
            user32 = ctypes.windll.user32 if type(ctypes.windll.user32).__name__ == "MagicMock" else ctypes.WinDLL("user32", use_last_error=True)
            for w in all_wins:
                try:
                    hwnd = getattr(w, "_hWnd", None)
                    if not hwnd or not (w.title or "").strip():
                        continue
                    pid = wt.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    pname = psutil.Process(pid.value).name().lower()
                    if pname == raw.lower() or pname.removesuffix(".exe") == want_base:
                        return w
                except Exception:
                    continue

        return None
    except Exception:
        return None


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
            if action in ("snap_left", "snap_right") and not window_title:
                import ctypes
                from nexus_tools.win_driver.keyboard import win32_hotkey

                fg_hwnd = ctypes.windll.user32.GetForegroundWindow()
                if not fg_hwnd:
                    return json.dumps({"success": False, "verified": False, "result": None, "error": "No active foreground window to snap", "post_state": {}})
                win32_hotkey(["win", "left" if action == "snap_left" else "right"])
                return json.dumps({"success": True, "verified": True, "result": f"Snapped active window ({action})", "error": None, "post_state": {"action": action}})
            if not window_title:
                return json.dumps({"success": False, "result": None, "error": "window_title required for this action", "verified": False, "post_state": {}})
            
            win = _find_window(window_title)
            hwnd_direct = None
            if not win:
                try:
                    from nexus_tools.screen_probe import find_window_by_app
                    cleaned = str(window_title or "").lstrip("*• \t").strip()
                    tail = cleaned.rsplit(" - ", 1)[-1].strip() if " - " in cleaned else cleaned
                    hwnd_direct = find_window_by_app(window_title) or (find_window_by_app(tail) if tail else None)
                except Exception:
                    hwnd_direct = None
            if not win and not hwnd_direct:
                return json.dumps({"success": False, "result": None, "error": f"No window found matching: '{window_title}'", "verified": False, "post_state": {}})

            hwnd = getattr(win, "_hWnd", None) or hwnd_direct
            title = getattr(win, "title", None) or window_title

            if action == "exists":
                return json.dumps({"success": True, "result": True, "error": None, "verified": True, "post_state": {"exists": True, "hwnd": hwnd}})

            import ctypes
            import ctypes.wintypes as wintypes
            user32 = ctypes.windll.user32 if type(ctypes.windll.user32).__name__ == "MagicMock" else ctypes.WinDLL("user32", use_last_error=True)
            if type(user32).__name__ != "MagicMock":
                try:
                    for fn_name, argtypes, restype in (
                        ("PostMessageW", [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM], wintypes.BOOL),
                        ("ShowWindow", [wintypes.HWND, ctypes.c_int], wintypes.BOOL),
                        ("MoveWindow", [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL], wintypes.BOOL),
                        ("GetWindowRect", [wintypes.HWND, ctypes.POINTER(wintypes.RECT)], wintypes.BOOL),
                        ("IsWindow", [wintypes.HWND], wintypes.BOOL),
                        ("GetForegroundWindow", [], wintypes.HWND),
                        ("GetWindowThreadProcessId", [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
                        ("MonitorFromWindow", [wintypes.HWND, wintypes.DWORD], getattr(wintypes, "HMONITOR", wintypes.HANDLE)),
                        ("GetMonitorInfoW", [wintypes.HANDLE, ctypes.c_void_p], wintypes.BOOL),
                        ("SetWindowPos", [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT], wintypes.BOOL),
                    ):
                        fn = getattr(user32, fn_name, None)
                        if fn is not None and hasattr(fn, "argtypes"):
                            fn.argtypes = argtypes
                            fn.restype = restype
                except Exception:
                    pass

            def _same_fg(target_hw: int) -> bool:
                try:
                    fg_hw = user32.GetForegroundWindow()
                    if fg_hw == target_hw:
                        return True
                    if not fg_hw:
                        return False
                    p1, p2 = wintypes.DWORD(), wintypes.DWORD()
                    user32.GetWindowThreadProcessId(int(fg_hw), ctypes.byref(p1))
                    user32.GetWindowThreadProcessId(int(target_hw), ctypes.byref(p2))
                    return bool(p1.value and p1.value == p2.value)
                except Exception:
                    return False

            if action == "focus":
                if hwnd and _same_fg(int(hwnd)):
                    return json.dumps({
                        "success": True,
                        "already_focused": True,
                        "result": f"Already focused: {title}",
                        "error": None,
                        "verified": True,
                        "post_state": {"hwnd": int(hwnd), "title": title},
                    })
                focused = False
                if hwnd:
                    try:
                        from nexus_tools.screen_probe import focus_window_handle
                        focused = focus_window_handle(int(hwnd))
                    except Exception:
                        focused = False
                if not focused and win is not None:
                    try:
                        win.activate()
                    except Exception:
                        pass
                fg_ok = bool(hwnd and _same_fg(int(hwnd))) or bool(focused)
                if not fg_ok:
                    return json.dumps({
                        "success": False,
                        "focus_failed": True,
                        "verified": False,
                        "result": None,
                        "error": f"Could not bring '{title}' to foreground",
                        "post_state": _verify_window_state(title, "focus").get("post_state", {}),
                    })
                verified_state = _verify_window_state(title, "focus")
                return json.dumps({
                    "success": True,
                    "result": f"Focused: {title}",
                    "error": None,
                    "verified": verified_state["verified"] or fg_ok,
                    "post_state": verified_state["post_state"],
                })

            elif action in ("snap_left", "snap_right"):
                if hwnd:
                    class _MONITORINFO(ctypes.Structure):
                        _fields_ = [
                            ("cbSize", wintypes.DWORD),
                            ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT),
                            ("dwFlags", wintypes.DWORD),
                        ]

                    user32.ShowWindow(int(hwnd), 9)  # SW_RESTORE
                    hmon = user32.MonitorFromWindow(int(hwnd), 2)  # MONITOR_DEFAULTTONEAREST
                    mi = _MONITORINFO()
                    mi.cbSize = ctypes.sizeof(_MONITORINFO)
                    if hmon and user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                        wk = mi.rcWork
                        work_w = max(100, wk.right - wk.left)
                        work_h = max(100, wk.bottom - wk.top)
                        half_w = work_w // 2
                        tx = wk.left if action == "snap_left" else (wk.left + half_w)
                        ty = wk.top
                        tw = half_w
                        th = work_h
                        # Compensate for DWM invisible frame borders when available
                        try:
                            dwmapi = ctypes.WinDLL("dwmapi")
                            wr, ex = wintypes.RECT(), wintypes.RECT()
                            if user32.GetWindowRect(int(hwnd), ctypes.byref(wr)) and dwmapi.DwmGetWindowAttribute(
                                int(hwnd), 9, ctypes.byref(ex), ctypes.sizeof(ex)
                            ) == 0:
                                tx -= (ex.left - wr.left)
                                ty -= (ex.top - wr.top)
                                tw += (wr.right - wr.left) - (ex.right - ex.left)
                                th += (wr.bottom - wr.top) - (ex.bottom - ex.top)
                        except Exception:
                            pass
                        user32.SetWindowPos(int(hwnd), 0, int(tx), int(ty), int(tw), int(th), 0x0014)  # SWP_NOZORDER | SWP_NOACTIVATE
                        vr = wintypes.RECT()
                        snap_ok = bool(user32.GetWindowRect(int(hwnd), ctypes.byref(vr)))
                        if snap_ok:
                            if action == "snap_right":
                                snap_ok = vr.left >= (wk.left + half_w - 40)
                            else:
                                snap_ok = vr.left <= (wk.left + 40)
                        return json.dumps({
                            "success": snap_ok,
                            "verified": snap_ok,
                            "result": f"Snapped {title} ({action})" if snap_ok else None,
                            "error": None if snap_ok else f"Snap {action} rect verification failed (left={vr.left})",
                            "post_state": {"left": vr.left, "top": vr.top, "right": vr.right, "bottom": vr.bottom},
                        })
                from nexus_tools.win_driver.keyboard import win32_hotkey

                win32_hotkey(["win", "left" if action == "snap_left" else "right"])
                verified_state = _verify_window_state(title, action)
                return json.dumps({
                    "success": True,
                    "verified": verified_state["verified"],
                    "result": f"Snapped {title} ({action})",
                    "error": None,
                    "post_state": verified_state["post_state"],
                })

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