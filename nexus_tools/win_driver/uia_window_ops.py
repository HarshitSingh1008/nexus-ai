"""Scroll, dry-run, browser hotkey safety, and window dispatch helpers."""

from __future__ import annotations

import re
import time
from typing import Any, Dict, Optional

from nexus_tools.win_driver.uia_queries import (
    _BROWSER_PROCS,
    _compact_active_controls,
    check_editable_focus,
)


def check_browser_hotkey_safety(combo_or_key: str) -> Optional[Dict[str, Any]]:
    """Hard-refuse ctrl+a / backspace / delete in browsers when focus is not in an editable box."""
    norm = re.sub(r"\s+", "", str(combo_or_key or "").lower())
    if norm not in ("ctrl+a", "backspace", "delete", "del", "bksp"):
        return None
    from nexus_tools.screen_probe import get_foreground_window

    fg = get_foreground_window()
    proc = str(fg.get("process") or "").strip().lower()
    if proc not in _BROWSER_PROCS:
        return None
    is_editable, focused_el, focus_warn = check_editable_focus()
    if is_editable:
        return None
    active_controls = _compact_active_controls(max_items=25, hwnd=int(fg.get("hwnd") or 0))
    return {
        "success": False,
        "verified": False,
        "error": focus_warn or "Refused browser edit hotkey outside an editable text box.",
        "focused_element": focused_el,
        "active_controls": active_controls,
        "post_state": {"focused_element": focused_el, "active_controls": active_controls},
    }


def handle_scroll_action(
    scroll_amount: int,
    x: Optional[int],
    y: Optional[int],
    coord_space: str = "pixels",
) -> Dict[str, Any]:
    """Scroll meaningfully inside the foreground viewport (or specified coords) and return post_state."""
    from nexus_tools.screen_probe import get_foreground_window
    from nexus_tools.win_driver import resolve_screen_coords, win32_scroll

    sx, sy = resolve_screen_coords(x, y, coord_space=coord_space) if (x is not None and y is not None) else (None, None)
    if sx is None and sy is None:
        try:
            from nexus_tools.browser_cdp import cdp_scroll

            cdp_res = cdp_scroll(scroll_amount)
            if cdp_res is not None:
                return cdp_res
        except Exception:
            pass
    fg = get_foreground_window() or {}
    if sx is None or sy is None:
        rect = fg.get("rect") or {}
        if all(k in rect for k in ("left", "top", "right", "bottom")):
            left, top, right, bottom = int(rect["left"]), int(rect["top"]), int(rect["right"]), int(rect["bottom"])
            sx = left + max(1, right - left) // 2
            sy = top + int(max(1, bottom - top) * 0.55)
    amt_in = int(scroll_amount if scroll_amount not in (None, 0) else -12)
    if amt_in == -1:
        amt_in = -12
    elif amt_in == 1:
        amt_in = 12
    amt = win32_scroll(amt_in, x=sx, y=sy)
    time.sleep(0.10)
    post = {"scroll_amount": amt, "x": sx, "y": sy, "scrolled_ok": True, "foreground_title": str(fg.get("title") or "")}
    res = f"Scrolled {amt} at ({sx}, {sy})" if (sx is not None and sy is not None) else f"Scrolled {amt}"
    return {"success": True, "result": res, "verified": True, "post_state": post}


def handle_dry_run(
    action: str,
    x: Optional[int],
    y: Optional[int],
    text: Optional[str],
    button: str,
    clicks: int,
    app: Optional[str],
    target: Optional[str],
    mark_id: Optional[int],
) -> Dict[str, Any]:
    from nexus_overlay.core_integration import get_overlay_integration
    from nexus_tools import screen_probe as _sp

    if action in ("click", "double_click", "right_click"):
        if x is None or y is None:
            return {"success": False, "result": None, "error": "x and y required for dry-run click", "dry_run": True}
        integ = get_overlay_integration()
        if getattr(integ, "_ws_server", None):
            integ._ws_server.send_ui_pointer(x, y, label=f"dry_run:{action}", duration_ms=3000)
        planned = {"action": action, "x": x, "y": y, "button": button, "clicks": clicks}
        return {"success": True, "result": f"Dry-run: would {action} at ({x}, {y})", "error": None, "dry_run": True, "planned": planned, "verified": False, "post_state": {}}
    if action in ("click_element", "click_mark", "click_control"):
        if action == "click_mark":
            if mark_id is None:
                return {"success": False, "result": None, "error": "mark_id required for click_mark", "dry_run": True}
            ctrl = _sp.find_mark_by_id(mark_id)
        elif action == "click_control":
            if not target:
                return {"success": False, "result": None, "error": "target required for click_control", "dry_run": True}
            ctrl = _sp.uia_find_control(target, app=app or "", max_items=60)
        else:
            elem_name = (target or text or "").strip()
            if not elem_name:
                return {"success": False, "result": None, "error": "target or text element name required", "dry_run": True}
            ctrl = _sp.find_control_by_name(elem_name, app=app or "")
        if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
            return {"success": False, "result": None, "error": f"Could not resolve target for {action}", "dry_run": True}
        integ = get_overlay_integration()
        if getattr(integ, "_ws_server", None):
            integ._ws_server.send_ui_pointer(ctrl["cx"], ctrl["cy"], label=f"dry_run:{action}:{ctrl.get('name', '')}", duration_ms=3000)
        planned = {"action": action, "mark_id": mark_id, "target": target, "app": app, "resolved": {"cx": ctrl["cx"], "cy": ctrl["cy"], "name": ctrl.get("name")}}
        return {"success": True, "result": f"Dry-run: would click '{ctrl.get('name', target)}' at ({ctrl['cx']}, {ctrl['cy']})", "error": None, "dry_run": True, "planned": planned, "verified": False, "post_state": {}}
    if action in ("type", "type_element", "paste"):
        planned = {"action": action, "text_length": len(text or ""), "target": target, "app": app}
        return {"success": True, "result": f"Dry-run: would {action} {len(text or '')} chars", "error": None, "dry_run": True, "planned": planned, "verified": False, "post_state": {}}
    return {"success": True, "result": f"Dry-run: would execute {action}", "error": None, "dry_run": True, "planned": {"action": action}, "verified": False, "post_state": {}}


def dispatch_window_action(
    wm_action: str,
    window_title: Optional[str],
    target: Optional[str],
    app: Optional[str],
    text: Optional[str],
    x: Optional[int],
    y: Optional[int],
    width: Optional[int],
    height: Optional[int],
) -> str:
    """Route desktop_automation window actions to window_manager with app/target fallback."""
    import json
    from nexus_tools.tools.t10_window_manager import window_manager

    primary = window_title or target or app or text
    raw_wm = window_manager(wm_action, window_title=primary, x=x, y=y, width=width, height=height)
    try:
        parsed_wm = json.loads(raw_wm)
    except Exception:
        parsed_wm = {}
    fallback = app or target
    if not parsed_wm.get("success") and fallback and fallback != primary:
        return window_manager(wm_action, window_title=fallback, x=x, y=y, width=width, height=height)
    return raw_wm


def ensure_target_window_focus(
    action: str,
    app: Optional[str],
    window_title: Optional[str],
) -> Optional[str]:
    """Focus and verify target app/window before keyboard/clipboard actions; return error msg on failure."""
    from nexus_tools.tools.t10_window_manager import focus_window_verified

    target_label = str(app or window_title)
    res = focus_window_verified(target_label)
    if not res.get("success") and app and window_title and str(app) != str(window_title):
        res = focus_window_verified(str(window_title))
    if not res.get("success"):
        actual_title = str(res.get("actual_title") or "unknown")
        return f"Aborted input: could not focus '{target_label}' (foreground is '{actual_title}')."
    return None
