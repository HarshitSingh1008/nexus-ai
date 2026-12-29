"""Win32 mouse primitives (click, drag, move, scroll) with UIPI & AutomationGuard support."""

from __future__ import annotations

import sys
import time
from typing import Optional

from nexus_tools.win_driver.errors import (
    WIN_INPUT_LOCK,
    UIPIBlockedError,
    UserTakeoverError,
    cancel_active_input,
    clear_input_cancel,
    clear_last_synthetic_cursor,
    get_virtual_screen_bounds,
    is_input_cancelled,
    set_last_synthetic_cursor,
    to_absolute_mouse_coords,
)


def _mouse_input_types():
    import ctypes
    import ctypes.wintypes as w

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", w.LONG),
            ("dy", w.LONG),
            ("mouseData", w.DWORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    return ctypes, w, MOUSEINPUT, _U, INPUT


def win32_click_at(
    x: int,
    y: int,
    *,
    double: bool = False,
    right: bool = False,
    restore_cursor: bool = True,
) -> None:
    """Move cursor to (x, y), synthesize SendInput click(s), and optionally restore cursor."""
    if sys.platform != "win32":
        raise RuntimeError("win32_click_at is Windows-only")
    ctypes, w, MOUSEINPUT, _U, INPUT = _mouse_input_types()
    user32 = ctypes.windll.user32

    orig_pos = None
    if restore_cursor:
        pt = w.POINT()
        if user32.GetCursorPos(ctypes.byref(pt)):
            orig_pos = (pt.x, pt.y)

    nx, ny = to_absolute_mouse_coords(x, y)
    abs_flags = 0x8000 | 0x4000  # MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK
    down, up = (0x0008, 0x0010) if right else (0x0002, 0x0004)

    with WIN_INPUT_LOCK:
        try:
            from nexus_ui.agent_cursor import get_agent_cursor
            get_agent_cursor().show_click(int(x), int(y), status="ok", label="Clicking")
        except Exception:
            pass
        set_last_synthetic_cursor(int(x), int(y))
        user32.SetCursorPos(int(x), int(y))
        time.sleep(0.01)

        for _ in range(2 if double else 1):
            pair = (INPUT * 2)(
                INPUT(type=0, u=_U(mi=MOUSEINPUT(nx, ny, 0, down | abs_flags, 0, None))),
                INPUT(type=0, u=_U(mi=MOUSEINPUT(nx, ny, 0, up | abs_flags, 0, None))),
            )
            sent = user32.SendInput(2, pair, ctypes.sizeof(INPUT))
            if sent < 2:
                raise UIPIBlockedError("uipi_blocked: SendInput dropped mouse click input")
            time.sleep(0.01)

        if restore_cursor and orig_pos:
            from nexus_ui.cursor_controller import CursorController
            cur_pt = w.POINT()
            if not user32.GetCursorPos(ctypes.byref(cur_pt)) or CursorController.should_restore_parked_pos(cur_pt.x, cur_pt.y, int(x), int(y)):
                set_last_synthetic_cursor(orig_pos[0], orig_pos[1])
                user32.SetCursorPos(orig_pos[0], orig_pos[1])
        clear_last_synthetic_cursor()


def win32_drag(
    start_x: int,
    start_y: int,
    end_x: int,
    end_y: int,
    button: str = "left",
    duration_ms: int = 300,
) -> None:
    """Smooth interpolated Win32 SendInput mouse drag across virtual screen coordinates."""
    if sys.platform != "win32":
        raise RuntimeError("win32_drag is Windows-only")
    ctypes, _w, MOUSEINPUT, _U, INPUT = _mouse_input_types()
    user32 = ctypes.windll.user32
    bounds = get_virtual_screen_bounds()

    MOUSEEVENTF_MOVE = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP = 0x0010
    abs_flags = 0x8000 | 0x4000

    down_flag = MOUSEEVENTF_RIGHTDOWN if button == "right" else MOUSEEVENTF_LEFTDOWN
    up_flag = MOUSEEVENTF_RIGHTUP if button == "right" else MOUSEEVENTF_LEFTUP
    sx, sy = to_absolute_mouse_coords(start_x, start_y, bounds=bounds)
    ex, ey = to_absolute_mouse_coords(end_x, end_y, bounds=bounds)

    def _send(dx: int, dy: int, flags: int) -> None:
        inp = INPUT(type=0, u=_U(mi=MOUSEINPUT(dx, dy, 0, flags | abs_flags, 0, None)))
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent < 1:
            raise UIPIBlockedError("uipi_blocked: SendInput dropped mouse drag input")

    with WIN_INPUT_LOCK:
        clear_input_cancel()
        set_last_synthetic_cursor(int(start_x), int(start_y))
        _send(sx, sy, MOUSEEVENTF_MOVE)
        time.sleep(0.02)
        _send(sx, sy, down_flag)
        steps = 20
        step_sleep = max(0.005, (max(50, int(duration_ms)) / 1000.0) / steps)
        ix, iy = sx, sy
        try:
            from nexus_tools.automation_guard import guard_check_user_takeover

            for i in range(1, steps + 1):
                if is_input_cancelled():
                    _send(ix, iy, up_flag)
                    return
                if guard_check_user_takeover():
                    _send(ix, iy, up_flag)
                    cancel_active_input()
                    raise UserTakeoverError("Paused: user moved mouse manually")
                px_step = int(int(start_x) + (int(end_x) - int(start_x)) * (i / steps))
                py_step = int(int(start_y) + (int(end_y) - int(start_y)) * (i / steps))
                ix = int(sx + (ex - sx) * (i / steps))
                iy = int(sy + (ey - sy) * (i / steps))
                set_last_synthetic_cursor(px_step, py_step)
                _send(ix, iy, MOUSEEVENTF_MOVE)
                time.sleep(step_sleep)
            _send(ex, ey, up_flag)
        finally:
            clear_last_synthetic_cursor()


def win32_move(x: int, y: int, duration: float = 0.2) -> None:
    """Move cursor to (x, y), using pyautogui when available or Win32 SetCursorPos."""
    try:
        import pyautogui

        pyautogui.moveTo(int(x), int(y), duration=duration)
    except Exception:
        if sys.platform != "win32":
            raise
        import ctypes

        ctypes.windll.user32.SetCursorPos(int(x), int(y))


def win32_scroll(
    scroll_amount: int,
    x: Optional[int] = None,
    y: Optional[int] = None,
) -> int:
    """Move to (x, y) if provided and scroll, scaling |amount| <= 20 by 120 on Windows."""
    import pyautogui

    if x is not None and y is not None:
        pyautogui.moveTo(int(x), int(y), duration=0.05)
    amt = int(scroll_amount or -3)
    if sys.platform == "win32" and 0 < abs(amt) <= 20:
        amt = amt * 120
    pyautogui.scroll(amt)
    return amt
