"""Shared error types and DPI-aware virtual screen coordinate helpers."""

from __future__ import annotations

import sys
import threading
from typing import Tuple

WIN_INPUT_LOCK = threading.RLock()
_INPUT_CANCEL_EVENT = threading.Event()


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


def enable_dpi_awareness() -> bool:
    """Enable Per-Monitor V2 DPI awareness on Windows so UIA, ImageGrab & SendInput share physical pixels."""
    if sys.platform != "win32":
        return False
    import ctypes

    user32 = getattr(ctypes.windll, "user32", None)
    if user32 is not None and hasattr(user32, "SetProcessDpiAwarenessContext"):
        try:
            if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
                return True
        except Exception:
            pass
    shcore = getattr(ctypes.windll, "shcore", None)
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
    """Return (vx, vy, vw, vh) for the Windows virtual screen."""
    if sys.platform != "win32":
        raise RuntimeError("get_virtual_screen_bounds is Windows-only")
    import ctypes

    user32 = ctypes.windll.user32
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
