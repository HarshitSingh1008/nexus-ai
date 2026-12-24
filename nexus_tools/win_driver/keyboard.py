"""Win32 keyboard primitives (SendInput Unicode typing, hotkeys, key press/hold/release)."""

from __future__ import annotations

import sys
import time
from typing import Any, List

from nexus_tools.win_driver.errors import (
    WIN_INPUT_LOCK,
    UIPIBlockedError,
    is_input_cancelled,
)

_ALIASES = {
    "windows": "win",
    "winleft": "win",
    "winright": "win",
    "super": "win",
    "meta": "win",
    "cmd": "win",
    "control": "ctrl",
    "ctrlleft": "ctrl",
    "ctrlright": "ctrl",
    "option": "alt",
    "altleft": "alt",
    "altright": "alt",
    "esc": "escape",
    "return": "enter",
    "del": "delete",
    "bksp": "backspace",
    "back": "backspace",
    "pgup": "pageup",
    "pgdn": "pagedown",
}

_VK_MAP = {
    "win": 0x5B,
    "ctrl": 0x11,
    "shift": 0x10,
    "alt": 0x12,
    "tab": 0x09,
    "enter": 0x0D,
    "escape": 0x1B,
    "space": 0x20,
    "backspace": 0x08,
    "delete": 0x2E,
    "insert": 0x2D,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pagedown": 0x22,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "printscreen": 0x2C,
    "prtsc": 0x2C,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f6": 0x75,
    "f7": 0x76,
    "f8": 0x77,
    "f9": 0x78,
    "f10": 0x79,
    "f11": 0x7A,
    "f12": 0x7B,
}

_EXTENDED_VKS = {0x5B, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E}
_MODIFIERS = {"win", "ctrl", "shift", "alt"}


def _keybd_input_types():
    import ctypes
    import ctypes.wintypes as w

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", w.WORD),
            ("wScan", w.WORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    return ctypes, KEYBDINPUT, _U, INPUT


def win32_type_unicode(text: str) -> None:
    """Type Unicode text using atomic batched Win32 SendInput (never touches clipboard)."""
    if sys.platform != "win32":
        raise RuntimeError("win32_type_unicode is Windows-only")
    if not text:
        return
    ctypes, KEYBDINPUT, _U, INPUT = _keybd_input_types()
    user32 = ctypes.windll.user32

    events: List[Any] = []
    for ch in text:
        if ch == "\r":
            continue
        if ch == "\n":
            events.append(INPUT(type=1, u=_U(ki=KEYBDINPUT(0x0D, 0, 0x0000, 0, None))))
            events.append(INPUT(type=1, u=_U(ki=KEYBDINPUT(0x0D, 0, 0x0002, 0, None))))
        else:
            code = ord(ch)
            events.append(INPUT(type=1, u=_U(ki=KEYBDINPUT(0, code, 0x0004, 0, None))))
            events.append(INPUT(type=1, u=_U(ki=KEYBDINPUT(0, code, 0x0004 | 0x0002, 0, None))))

    if not events:
        return

    chunk_size = 16  # max 16 INPUT events (8 chars) per SendInput call so Win11 WinUI3 TSF never drops/coalesces
    with WIN_INPUT_LOCK:
        for i in range(0, len(events), chunk_size):
            if is_input_cancelled():
                return
            chunk = events[i : i + chunk_size]
            arr = (INPUT * len(chunk))(*chunk)
            sent = user32.SendInput(len(chunk), arr, ctypes.sizeof(INPUT))
            if sent < len(chunk):
                raise UIPIBlockedError(
                    "uipi_blocked: SendInput dropped synthetic input (target window may be elevated or UIPI-protected)"
                )
            if i + chunk_size < len(events):
                time.sleep(0.008)
        time.sleep(0.04)


def win32_hotkey(keys: List[str]) -> None:
    """Send a Win32 SendInput keyboard shortcut (supports Win, Ctrl, Shift, Alt, F-keys, arrows)."""
    if sys.platform != "win32":
        raise RuntimeError("win32_hotkey is Windows-only")
    ctypes, KEYBDINPUT, _U, INPUT = _keybd_input_types()
    norm_keys = [_ALIASES.get(str(k).strip().lower(), str(k).strip().lower()) for k in keys if str(k).strip()]
    if not norm_keys:
        return

    def _to_vk(k: str) -> int:
        if k in _VK_MAP:
            return _VK_MAP[k]
        if len(k) == 1 and k.isalnum():
            return ord(k.upper())
        raise ValueError(f"Unsupported hotkey token: '{k}'")

    user32 = ctypes.windll.user32

    def _send_vk(vk: int, key_up: bool = False) -> None:
        flags = 0x0002 if key_up else 0x0000
        if vk in _EXTENDED_VKS:
            flags |= 0x0001
        inp = INPUT(type=1, u=_U(ki=KEYBDINPUT(vk, 0, flags, 0, None)))
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent < 1:
            raise UIPIBlockedError("uipi_blocked: SendInput dropped hotkey input")

    mods = [k for k in norm_keys if k in _MODIFIERS]
    mains = [k for k in norm_keys if k not in _MODIFIERS]

    pressed_mods: List[int] = []
    with WIN_INPUT_LOCK:
        try:
            for m in mods:
                mvk = _to_vk(m)
                _send_vk(mvk, key_up=False)
                pressed_mods.append(mvk)
            if mods and mains:
                time.sleep(0.025)
            for k in mains:
                vk = _to_vk(k)
                _send_vk(vk, key_up=False)
                _send_vk(vk, key_up=True)
            if pressed_mods:
                time.sleep(0.025)
        finally:
            for mvk in reversed(pressed_mods):
                try:
                    _send_vk(mvk, key_up=True)
                except Exception:
                    pass


def press_key(key: str) -> None:
    import pyautogui

    pyautogui.press(key)


def hold_key(key: str) -> None:
    import pyautogui

    pyautogui.keyDown(key)


def release_key(key: str) -> None:
    import pyautogui

    pyautogui.keyUp(key)


def type_text(text: str, interval: float = 0.02) -> str:
    """Type short ASCII via SendInput or paste multiline/unicode/>60-char text safely."""
    needs_paste = (
        any(c in text for c in ("\n", "\r", "\t"))
        or any(ord(c) > 127 for c in text)
        or len(text) > 60
    )
    if needs_paste:
        from nexus_tools.win_driver.clipboard import clipboard_paste

        try:
            clipboard_paste(text, restore_previous=True, snapshot_undo=True)
            return f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
        except UIPIBlockedError:
            raise
        except Exception:
            import pyautogui

            pyautogui.write(text, interval=min(interval, 0.02))
            return f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"

    try:
        win32_type_unicode(str(text))
    except UIPIBlockedError:
        raise
    except Exception:
        import pyautogui

        pyautogui.write(text, interval=min(interval, 0.02))
    return f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
