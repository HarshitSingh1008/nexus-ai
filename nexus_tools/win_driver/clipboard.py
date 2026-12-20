"""Safe Windows clipboard primitives with CF_UNICODETEXT guard and UndoJournal snapshots."""

from __future__ import annotations

import ctypes
import sys
import time
from typing import Any, Dict, Optional

from nexus_tools.win_driver.errors import WIN_INPUT_LOCK, UIPIBlockedError
from nexus_tools.win_driver.keyboard import win32_hotkey

CF_UNICODETEXT = 13


def _has_unicode_text() -> bool:
    if sys.platform != "win32":
        return True
    try:
        return bool(ctypes.windll.user32.IsClipboardFormatAvailable(CF_UNICODETEXT))
    except Exception:
        return False


def _send_ctrl_combo(key: str) -> None:
    if sys.platform == "win32":
        try:
            win32_hotkey(["ctrl", key])
            return
        except UIPIBlockedError:
            raise
        except Exception:
            pass
    import pyautogui

    pyautogui.hotkey("ctrl", key)


def clipboard_read() -> str:
    """Read plain text from clipboard only if CF_UNICODETEXT is present."""
    import pyperclip

    if not _has_unicode_text():
        return ""
    try:
        return pyperclip.paste() or ""
    except Exception:
        return ""


def clipboard_write(text: str, *, snapshot_undo: bool = True) -> Dict[str, Any]:
    """Write text to clipboard, optionally snapshotting previous plain text to UndoJournal."""
    import pyperclip

    if snapshot_undo and _has_unicode_text():
        try:
            prev_clip = pyperclip.paste()
            if prev_clip:
                from nexus_brain.action_policy import journal_snapshot_clipboard

                journal_snapshot_clipboard(prev_clip)
        except Exception:
            pass
    pyperclip.copy(str(text))
    return {"chars": len(str(text))}


def clipboard_copy() -> str:
    """Send Ctrl+C, wait briefly, and return plain-text clipboard contents."""
    _send_ctrl_combo("c")
    time.sleep(0.20)
    return clipboard_read()


def clipboard_paste(
    text: Optional[str] = None,
    *,
    restore_previous: bool = False,
    snapshot_undo: bool = True,
) -> Dict[str, Any]:
    """Paste text via clipboard (preserving non-text clipboard and restoring prior text if asked)."""
    import pyperclip

    prev_clip: Optional[str] = None
    has_text_clip = _has_unicode_text()
    if has_text_clip:
        try:
            prev_clip = pyperclip.paste()
        except Exception:
            prev_clip = None
            has_text_clip = False

    if snapshot_undo and prev_clip:
        try:
            from nexus_brain.action_policy import journal_snapshot_clipboard

            journal_snapshot_clipboard(prev_clip)
        except Exception:
            pass

    with WIN_INPUT_LOCK:
        if text is not None:
            pyperclip.copy(str(text))
            time.sleep(0.05)

        _send_ctrl_combo("v")
        time.sleep(0.18)

        if restore_previous and has_text_clip and prev_clip is not None:
            try:
                pyperclip.copy(prev_clip)
            except Exception:
                pass

    return {"chars_pasted": len(str(text)) if text is not None else 0}
