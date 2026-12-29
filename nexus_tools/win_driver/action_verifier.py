"""NEXUS AI v6.0-M2 — Fast (<150ms) zero-LLM post-action visual & focus diff verifier."""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from typing import Any, Callable, Dict, Optional

import numpy as np

_PRIVATE_U32: Any = None
_MSS_LOCAL = threading.local()


def _get_user32() -> Any:
    global _PRIVATE_U32
    if _PRIVATE_U32 is None and sys.platform == "win32":
        import ctypes.wintypes as w

        u32 = ctypes.WinDLL("user32")
        try:
            u32.GetForegroundWindow.argtypes = []
            u32.GetForegroundWindow.restype = w.HWND
            u32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
            u32.GetWindowTextW.restype = ctypes.c_int
        except Exception:
            pass
        _PRIVATE_U32 = u32
    return _PRIVATE_U32


def _foreground_info() -> tuple[int, str]:
    if sys.platform != "win32":
        return 0, ""
    try:
        u32 = _get_user32()
        hwnd = int(u32.GetForegroundWindow() or 0)
        if not hwnd:
            return 0, ""
        buf = ctypes.create_unicode_buffer(256)
        n = int(u32.GetWindowTextW(hwnd, buf, 256) or 0)
        return hwnd, buf.value[:n]
    except Exception:
        return 0, ""


def _grab_patch(x: Optional[int], y: Optional[int], radius: int = 64) -> Optional[np.ndarray]:
    if x is None or y is None:
        return None
    try:
        import mss

        sct = getattr(_MSS_LOCAL, "sct", None)
        if sct is None:
            sct = mss.mss()
            _MSS_LOCAL.sct = sct
        mon = {
            "left": max(0, int(x) - radius),
            "top": max(0, int(y) - radius),
            "width": radius * 2,
            "height": radius * 2,
        }
        raw = sct.grab(mon)
        arr = np.frombuffer(raw.bgra, dtype=np.uint8).reshape(raw.height, raw.width, 4)
        # Fast integer luma approximation (B*1 + G*2 + R*1) >> 2
        return ((arr[:, :, 0].astype(np.uint16) + 2 * arr[:, :, 1].astype(np.uint16) + arr[:, :, 2].astype(np.uint16)) >> 2).astype(np.uint8)
    except Exception:
        return None


def capture_action_snapshot(
    x: Optional[int] = None,
    y: Optional[int] = None,
    patch_radius: int = 64,
) -> Dict[str, Any]:
    """Capture foreground HWND/title + optional 128x128 grayscale patch around (x, y) in <30ms."""
    t0 = time.perf_counter()
    hwnd, title = _foreground_info()
    patch = _grab_patch(x, y, radius=patch_radius)
    return {
        "hwnd": hwnd,
        "title": title,
        "patch": patch,
        "ts": time.perf_counter(),
        "capture_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def compute_action_diff(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
    """Compute pixel & window delta between two snapshots in <10ms."""
    t0 = time.perf_counter()
    b_hwnd, a_hwnd = int(before.get("hwnd") or 0), int(after.get("hwnd") or 0)
    b_title, a_title = str(before.get("title") or ""), str(after.get("title") or "")
    window_changed = (b_hwnd != a_hwnd) or (b_title != a_title)

    patch_delta_pct = 0.0
    p1 = before.get("patch")
    p2 = after.get("patch")
    if isinstance(p1, np.ndarray) and isinstance(p2, np.ndarray) and p1.shape == p2.shape and p1.size > 0:
        mean_abs = float(np.abs(p1.astype(np.int16) - p2.astype(np.int16)).mean())
        patch_delta_pct = round((mean_abs / 255.0) * 100.0, 2)

    verified_change = bool(window_changed or patch_delta_pct >= 1.2)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if not verified_change and before.get("exe_name") and before.get("window_rect") and before.get("x") is not None and before.get("y") is not None:
        try:
            from nexus_memory.layout_cache import get_layout_cache
            get_layout_cache().invalidate_near(
                str(before["exe_name"]),
                str(before.get("window_class") or ""),
                int(before["x"]),
                int(before["y"]),
                tuple(before["window_rect"]),
            )
        except Exception:
            pass
    hint = (
        ""
        if verified_change
        else "No visual or window change detected at target — run screen_probe(action='set_of_mark') or screen_probe(action='zoom_ground') or try UIA element name"
    )
    return {
        "verified_change": verified_change,
        "window_changed": window_changed,
        "patch_delta_pct": patch_delta_pct,
        "elapsed_ms": elapsed_ms,
        "hint": hint,
    }


def _default_focus_probe() -> Dict[str, Any]:
    try:
        from nexus_tools import screen_probe as _sp
        fg = _sp.get_foreground_window() or {}
        return {
            "title": str(fg.get("title") or ""),
            "control_type": str(fg.get("control_type") or ""),
            "name": str(fg.get("focus_name") or fg.get("name") or ""),
        }
    except Exception:
        _hwnd, title = _foreground_info()
        return {"title": title, "control_type": "", "name": ""}


def _looks_non_editable_desktop(info: Dict[str, Any]) -> bool:
    title = str(info.get("title") or "").lower()
    ctype = str(info.get("control_type") or "").lower()
    name = str(info.get("name") or "").lower()
    return ("desktop 1" in name) or ("program manager" in title) or (ctype == "pane" and "desktop" in name)


def wait_for_editable_focus(
    *,
    probe_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    timeout_s: float = 0.45,
    step_s: float = 0.075,
) -> Dict[str, Any]:
    """Poll briefly after dialog hotkeys (Ctrl+S, Ctrl+O, Alt+Tab, Win+R) before refusing to type."""
    probe = probe_fn or _default_focus_probe
    info = probe()
    if not _looks_non_editable_desktop(info):
        return {"editable": True, "waited": False, "focus": info}

    deadline = time.monotonic() + max(0.05, float(timeout_s))
    while time.monotonic() < deadline:
        time.sleep(max(0.01, float(step_s)))
        info = probe()
        if not _looks_non_editable_desktop(info):
            return {"editable": True, "waited": True, "focus": info}
    return {"editable": False, "waited": True, "focus": info}
