"""Modular Windows OS driver for mouse, keyboard, clipboard, UIA, and Set-of-Mark vision."""

from nexus_tools.win_driver.clipboard import (
    clipboard_copy,
    clipboard_paste,
    clipboard_read,
    clipboard_write,
)
from nexus_tools.win_driver.errors import (
    UIPIBlockedError,
    enable_dpi_awareness,
    get_virtual_screen_bounds,
    resolve_screen_coords,
    to_absolute_mouse_coords,
)
from nexus_tools.win_driver.keyboard import (
    hold_key,
    press_key,
    release_key,
    type_text,
    win32_hotkey,
    win32_type_unicode,
)
from nexus_tools.win_driver.mouse import (
    win32_click_at,
    win32_drag,
    win32_move,
    win32_scroll,
)

__all__ = [
    "UIPIBlockedError",
    "enable_dpi_awareness",
    "get_virtual_screen_bounds",
    "resolve_screen_coords",
    "to_absolute_mouse_coords",
    "win32_click_at",
    "win32_drag",
    "win32_move",
    "win32_scroll",
    "win32_type_unicode",
    "win32_hotkey",
    "press_key",
    "hold_key",
    "release_key",
    "type_text",
    "clipboard_read",
    "clipboard_write",
    "clipboard_copy",
    "clipboard_paste",
]
