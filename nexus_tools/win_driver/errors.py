"""Shared error types and DPI-aware virtual screen coordinate helpers."""

from __future__ import annotations

import logging
import sys
import threading
from typing import Optional, Tuple

logger = logging.getLogger("nexus.win_driver")

WIN_INPUT_LOCK = threading.RLock()
_INPUT_CANCEL_EVENT = threading.Event()
_LAST_SYNTHETIC_CURSOR: Optional[Tuple[int, int]] = None


def set_last_synthetic_cursor(x: int, y: int) -> None:
    """Record Nexus's last synthetic cursor destination (caller holds WIN_INPUT_LOCK or is in sequence)."""
    global _LAST_SYNTHETIC_CURSOR
    _LAST_SYNTHETIC_CURSOR = (int(x), int(y))


def get_last_synthetic_cursor() -> Optional[Tuple[int, int]]:
    """Return Nexus's last synthetic cursor destination, if active."""
    return _LAST_SYNTHETIC_CURSOR


def clear_last_synthetic_cursor() -> None:
    """Clear Nexus's last synthetic cursor destination."""
    global _LAST_SYNTHETIC_CURSOR
    _LAST_SYNTHETIC_CURSOR = None


def cancel_active_input() -> None:
    """Signal any in-flight Win32 input primitive to abort cooperatively."""
    _INPUT_CANCEL_EVENT.set()


def clear_input_cancel() -> None:
    """Reset the cooperative Win32 input cancellation signal."""
    _INPUT_CANCEL_EVENT.clear()


def is_input_cancelled() -> bool:
    """Return True if cooperative input cancellation has been requested."""
    return _INPUT_CANCEL_EVENT.is_set()


class UIPIBlockedError(RuntimeError):
    """Raised when Windows UIPI drops synthetic SendInput events."""


class UserTakeoverError(RuntimeError):
    """Raised when the user physically moves the mouse >45px during an active sequence."""


def enable_dpi_awareness() -> bool:
    """Enable Per-Monitor V2 DPI awareness on Windows so UIA, ImageGrab & SendInput share physical pixels."""
    if sys.platform != "win32":
        return False
    import ctypes

    is_mock = type(getattr(ctypes.windll, "user32", None)).__name__ == "MagicMock"
    user32 = ctypes.windll.user32 if is_mock else ctypes.WinDLL("user32", use_last_error=True)
    if user32 is not None and hasattr(user32, "SetProcessDpiAwarenessContext"):
        try:
            if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
                return True
        except Exception:
            pass
    shcore = getattr(ctypes.windll, "shcore", None) if is_mock else ctypes.WinDLL("shcore")
    if shcore is not None and hasattr(shcore, "SetProcessDpiAwareness"):
        try:
            # 2 = PROCESS_PER_MONITOR_DPI_AWARE; S_OK (0) or E_ACCESSDENIED (already set)
            hr = shcore.SetProcessDpiAwareness(2)
            if hr in (0, -2147024891):
                return True
        except Exception:
            pass
    if user32 is not None and hasattr(user32, "SetProcessDPIAware"):
        try:
            return bool(user32.SetProcessDPIAware())
        except Exception:
            pass
    return False


def get_virtual_screen_bounds() -> Tuple[int, int, int, int]:
    """Return (vx, vy, vw, vh) for the Windows virtual screen in physical pixels."""
    if sys.platform != "win32":
        raise RuntimeError("get_virtual_screen_bounds is Windows-only")
    import ctypes

    is_mock = type(getattr(ctypes.windll, "user32", None)).__name__ == "MagicMock"
    if not is_mock:
        enable_dpi_awareness()
    user32 = ctypes.windll.user32 if is_mock else ctypes.WinDLL("user32", use_last_error=True)
    vx = int(user32.GetSystemMetrics(76))  # SM_XVIRTUALSCREEN
    vy = int(user32.GetSystemMetrics(77))  # SM_YVIRTUALSCREEN
    vw = max(1, int(user32.GetSystemMetrics(78)))  # SM_CXVIRTUALSCREEN
    vh = max(1, int(user32.GetSystemMetrics(79)))  # SM_CYVIRTUALSCREEN
    return vx, vy, vw, vh


def to_absolute_mouse_coords(
    x: int,
    y: int,
    bounds: Tuple[int, int, int, int] | None = None,
) -> Tuple[int, int]:
    """Convert pixel coordinates (x, y) into clamped [0..65535] SendInput absolute coords."""
    vx, vy, vw, vh = bounds if bounds is not None else get_virtual_screen_bounds()
    nx = int(((int(x) - vx) * 65535) / max(1, vw))
    ny = int(((int(y) - vy) * 65535) / max(1, vh))
    return max(0, min(65535, nx)), max(0, min(65535, ny))


def resolve_screen_coords(
    x: float | int,
    y: float | int,
    coord_space: str = "pixels",
    bounds: Tuple[int, int, int, int] | None = None,
) -> Tuple[int, int]:
    """Resolve (x, y) from 'normalized_1000' [0..999] or 'pixels' to physical screen pixels."""
    space = (coord_space or "pixels").strip().lower()
    if space in ("normalized_1000", "norm_1000", "normalized"):
        vx, vy, vw, vh = bounds if bounds is not None else get_virtual_screen_bounds()
        nx = max(0.0, min(999.0, float(x)))
        ny = max(0.0, min(999.0, float(y)))
        px = vx + int(round((nx / 999.0) * max(1, vw - 1)))
        py = vy + int(round((ny / 999.0) * max(1, vh - 1)))
        px = max(vx, min(vx + vw - 1, px))
        py = max(vy, min(vy + vh - 1, py))
        logger.debug("Coord resolve: (%s, %s, %s) -> (%d, %d) bounds=%s", x, y, space, px, py, (vx, vy, vw, vh))
        return px, py
    px = int(round(float(x)))
    py = int(round(float(y)))
    logger.debug("Coord resolve: (%s, %s, %s) -> (%d, %d)", x, y, space, px, py)
    return px, py


def _is_token_elevated(h_proc: int) -> bool:
    import ctypes
    import ctypes.wintypes as w

    advapi32 = ctypes.windll.advapi32
    kernel32 = ctypes.windll.kernel32
    h_tok = w.HANDLE()
    if not advapi32.OpenProcessToken(h_proc, 0x0008, ctypes.byref(h_tok)):  # TOKEN_QUERY
        return ctypes.get_last_error() == 5 or kernel32.GetLastError() == 5
    try:
        elev = w.DWORD(0)
        ret_len = w.DWORD(0)
        ok = advapi32.GetTokenInformation(
            h_tok, 20, ctypes.byref(elev), ctypes.sizeof(elev), ctypes.byref(ret_len)
        )
        return bool(ok and elev.value)
    finally:
        kernel32.CloseHandle(h_tok)


def is_current_process_elevated() -> bool:
    """Return True if Nexus itself is running with elevated Administrator privileges."""
    if sys.platform != "win32":
        return False
    import ctypes

    try:
        kernel32 = getattr(ctypes.windll, "kernel32", None)
        if kernel32 is None or getattr(ctypes.windll, "advapi32", None) is None:
            return False
        return _is_token_elevated(kernel32.GetCurrentProcess())
    except Exception:
        return False


def is_window_elevated(hwnd: int) -> bool:
    """Return True if the process owning *hwnd* is elevated (or denies TOKEN_QUERY)."""
    if sys.platform != "win32" or not hwnd:
        return False
    import ctypes
    import ctypes.wintypes as w

    user32 = getattr(ctypes.windll, "user32", None)
    kernel32 = getattr(ctypes.windll, "kernel32", None)
    if user32 is None or kernel32 is None:
        return False
    pid = w.DWORD(0)
    user32.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
    if not pid.value:
        return False
    h_proc = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h_proc:
        return kernel32.GetLastError() == 5  # ERROR_ACCESS_DENIED => elevated/protected
    try:
        return _is_token_elevated(h_proc)
    finally:
        kernel32.CloseHandle(h_proc)


def check_target_uipi_elevated(hwnd: Optional[int] = None) -> Optional[dict]:
    """Refuse synthetic input if target window is elevated while Nexus is non-elevated."""
    if sys.platform != "win32":
        return None
    import ctypes

    user32 = ctypes.windll.user32
    target_hwnd = int(hwnd) if hwnd else int(user32.GetForegroundWindow() or 0)
    if not target_hwnd:
        return None
    if not is_current_process_elevated() and is_window_elevated(target_hwnd):
        n = user32.GetWindowTextLengthW(target_hwnd)
        title = ""
        if n > 0:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(target_hwnd, buf, n + 1)
            title = buf.value
        return {
            "success": False,
            "uipi_blocked": True,
            "verified": False,
            "error": (
                f"Target window '{title or 'Administrator window'}' is running as Administrator; "
                "Windows UIPI blocks synthetic input from non-elevated Nexus. "
                "Perform this step manually (read-only vision still works)."
            ),
        }
    return None
