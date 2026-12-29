"""NEXUS AI v6.0-M2 — Fast (<150ms) zero-LLM post-action visual & focus diff verifier."""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from pathlib import Path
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
    changed_pixel_pct = 0.0
    p1 = before.get("patch")
    p2 = after.get("patch")
    if isinstance(p1, np.ndarray) and isinstance(p2, np.ndarray) and p1.shape == p2.shape and p1.size > 0:
        diff = np.abs(p1.astype(np.int16) - p2.astype(np.int16))
        mean_abs = float(diff.mean())
        patch_delta_pct = round((mean_abs / 255.0) * 100.0, 2)
        changed_pixel_pct = round((float((diff >= 18).sum()) / float(p1.size)) * 100.0, 2)

    verified_change = bool(window_changed or (patch_delta_pct >= 1.2 and changed_pixel_pct >= 1.5))
    verified_by = "window_change" if window_changed else ("visual_diff" if verified_change else "none")
    capture_ms = round(float(before.get("capture_ms") or 0.0) + float(after.get("capture_ms") or 0.0), 2)
    diff_ms = round((time.perf_counter() - t0) * 1000.0, 2)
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
        "changed_pixel_pct": changed_pixel_pct,
        "verified_by": verified_by,
        "capture_ms": capture_ms,
        "diff_ms": diff_ms,
        "settle_ms": 0.0,
        "elapsed_ms": diff_ms,
        "hint": hint,
    }


def verify_postcondition(kind: str, expected: Dict[str, Any]) -> Dict[str, Any]:
    """Verify a deterministic non-visual postcondition (file, clipboard, window title, or UIA value)."""
    t0 = time.perf_counter()
    passed = False
    detail = ""
    try:
        if kind == "file_exists":
            p = Path(str(expected.get("path") or ""))
            min_bytes = expected.get("min_bytes")
            if not p.exists():
                detail = f"File not found: {p}"
            elif min_bytes is not None:
                size = p.stat().st_size if p.is_file() else 0
                passed = p.is_file() and size >= int(min_bytes)
                detail = f"size={size}B (min={int(min_bytes)}B)"
            else:
                passed = True
                detail = f"Exists: {p}"
        elif kind == "file_contains":
            p = Path(str(expected.get("path") or ""))
            sub = str(expected.get("substring") or "")
            if not p.is_file():
                detail = f"File not found: {p}"
            else:
                txt = p.read_text(encoding="utf-8", errors="replace")
                passed = bool(sub) and (sub in txt)
                detail = f"substring_found={passed}"
        elif kind == "clipboard_contains":
            from nexus_brain.fast_path_os_actions import read_clipboard_text

            sub = str(expected.get("substring") or "")
            clip = read_clipboard_text(max_chars=max(2000, len(sub) * 2))
            passed = bool(sub) and (sub in clip)
            detail = f"clipboard_len={len(clip)} substring_found={passed}"
        elif kind == "window_title_contains":
            sub = str(expected.get("substring") or "").lower()
            _hwnd, title = _foreground_info()
            passed = bool(sub) and (sub in title.lower())
            detail = f"title={title!r}"
        elif kind == "uia_value_contains":
            from nexus_tools import screen_probe as _sp

            sub = str(expected.get("substring") or "")
            target = str(expected.get("target") or "").strip()
            app = str(expected.get("app") or "").strip()
            if target:
                ctrl = _sp.uia_find_control(target, app=app, max_items=60) or {}
                val = str(ctrl.get("value") or "")
            else:
                fg = _sp.get_foreground_window() or {}
                val = str(fg.get("focus_value") or fg.get("value") or "")
            passed = bool(sub) and (sub in val)
            detail = f"uia_value_len={len(val)} substring_found={passed}"
        else:
            detail = f"Unknown postcondition kind: {kind}"
    except Exception as exc:
        passed = False
        detail = f"Postcondition error: {exc}"
    return {
        "passed": bool(passed),
        "verified_by": "postcondition" if passed else "none",
        "detail": detail,
        "check_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _default_focus_probe() -> Dict[str, Any]:
    _hwnd, title = _foreground_info()
    if _hwnd and title and "program manager" not in title.lower():
        return {"title": title, "control_type": "", "name": ""}
    try:
        from nexus_tools.screen_probe import uia_get_foreground_window
        fg = uia_get_foreground_window() or {}
        return {
            "title": str(fg.get("title") or title or ""),
            "control_type": str(fg.get("control_type") or ""),
            "name": str(fg.get("focus_name") or fg.get("name") or ""),
        }
    except Exception:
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
    t_p0 = time.perf_counter()
    info = probe()
    capture_ms = (time.perf_counter() - t_p0) * 1000.0
    t_d0 = time.perf_counter()
    non_editable = _looks_non_editable_desktop(info)
    diff_ms = (time.perf_counter() - t_d0) * 1000.0
    if not non_editable:
        return {
            "editable": True,
            "waited": False,
            "focus": info,
            "capture_ms": round(capture_ms, 2),
            "diff_ms": round(diff_ms, 2),
            "settle_ms": 0.0,
        }

    settle_ms = 0.0
    deadline = time.monotonic() + max(0.05, float(timeout_s))
    while time.monotonic() < deadline:
        t_s0 = time.perf_counter()
        time.sleep(max(0.01, float(step_s)))
        settle_ms += (time.perf_counter() - t_s0) * 1000.0
        t_p1 = time.perf_counter()
        info = probe()
        capture_ms += (time.perf_counter() - t_p1) * 1000.0
        t_d1 = time.perf_counter()
        non_editable = _looks_non_editable_desktop(info)
        diff_ms += (time.perf_counter() - t_d1) * 1000.0
        if not non_editable:
            return {
                "editable": True,
                "waited": True,
                "focus": info,
                "capture_ms": round(capture_ms, 2),
                "diff_ms": round(diff_ms, 2),
                "settle_ms": round(settle_ms, 2),
            }
    return {
        "editable": False,
        "waited": True,
        "focus": info,
        "capture_ms": round(capture_ms, 2),
        "diff_ms": round(diff_ms, 2),
        "settle_ms": round(settle_ms, 2),
    }
