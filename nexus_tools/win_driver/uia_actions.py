"""UIA and grounded element action handlers extracted from desktop_automation."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple

from nexus_tools.win_driver.keyboard import win32_type_unicode
from nexus_tools.win_driver.mouse import win32_click_at


def _verify_foreground_window(
    expected_hwnd: Optional[int] = None,
    expected_title: Optional[str] = None,
) -> Dict[str, Any]:
    """Verify foreground window matches expected state."""
    from nexus_tools.screen_probe import get_foreground_window

    fg = get_foreground_window()
    if "error" in fg:
        return {"verified": False, "error": fg["error"]}

    verified = True
    details: Dict[str, Any] = {}
    if expected_hwnd and fg.get("hwnd") != expected_hwnd:
        verified = False
        details["hwnd_mismatch"] = {"expected": expected_hwnd, "actual": fg.get("hwnd")}
    if expected_title and expected_title.lower() not in (fg.get("title", "").lower()):
        verified = False
        details["title_mismatch"] = {"expected": expected_title, "actual": fg.get("title")}
    return {"verified": verified, "foreground": fg, "details": details}


def _verify_uia_focus_or_value(
    target_name: str,
    app: str = "",
    expected_value: Optional[str] = None,
) -> Dict[str, Any]:
    """Verify UIA focus or value changed after action."""
    from nexus_tools.screen_probe import uia_find_control

    ctrl = uia_find_control(target_name, app=app, max_items=60)
    if not ctrl:
        return {"verified": False, "error": "Control not found after action"}

    verified = True
    details: Dict[str, Any] = {}
    if expected_value is not None:
        actual_value = ctrl.get("value", "")
        if expected_value not in actual_value:
            verified = False
            details["value_mismatch"] = {"expected": expected_value, "actual": actual_value}
    return {"verified": verified, "control": ctrl, "details": details}


def _drive_click_guarded(
    cx: int,
    cy: int,
    *,
    clicks: int = 1,
    button: str = "left",
) -> Optional[Dict[str, Any]]:
    from nexus_tools.automation_guard import (
        get_cursor_pos,
        guard_begin_action,
        guard_check_yield,
        guard_end_action,
    )

    orig_x, orig_y = get_cursor_pos() or (cx, cy)
    guard_begin_action(orig_x, orig_y)
    try:
        win32_click_at(
            cx,
            cy,
            double=(clicks > 1),
            right=(button == "right"),
            restore_cursor=True,
        )
        if guard_check_yield(orig_x, orig_y):
            return {
                "success": False,
                "yielded_to_user": True,
                "error": "Yielded control: user moved the mouse",
                "verified": False,
                "post_state": {},
            }
    finally:
        guard_end_action()
    return None


def handle_elements(app: Optional[str], max_items: int = 80) -> Tuple[Any, bool, Dict[str, Any]]:
    from nexus_tools.screen_probe import (
        find_window_by_app,
        focus_window_handle,
        list_foreground_controls,
    )

    if app:
        hwnd = find_window_by_app(app)
        if hwnd:
            focus_window_handle(hwnd)
    ctrls = list_foreground_controls(max_items=max_items, include_text=True)
    result = ctrls.get("controls", [])
    return result, True, {"controls_count": len(result)}


def handle_click_element(
    target: Optional[str],
    text: Optional[str],
    app: Optional[str],
    control_mode: str,
    clicks: int,
    button: str,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import find_control_by_name, uia_invoke_control

    elem_name = (target or text or "").strip()
    if not elem_name:
        return {"success": False, "result": None, "error": "target or text element name required"}
    ctrl = find_control_by_name(elem_name, app=app or "")
    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
        return {
            "success": False,
            "result": None,
            "error": (
                f"Control '{elem_name}' not found in {app or 'active window'}. "
                "Try desktop_automation('elements') or screen_probe('see')."
            ),
        }
    cx, cy = ctrl["cx"], ctrl["cy"]
    if control_mode == "drive":
        yielded = _drive_click_guarded(cx, cy, clicks=clicks, button=button)
        if yielded:
            return yielded
    else:
        uia_result = uia_invoke_control(elem_name, app=app or "")
        if not uia_result.get("success"):
            return {
                "success": False,
                "verified": False,
                "post_state": {},
                "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
            }
    fg_verify = _verify_foreground_window()
    uia_verify = _verify_uia_focus_or_value(elem_name, app=app or "")
    return {
        "success": True,
        "result": f"Clicked UI element '{ctrl.get('name', elem_name)}' at ({cx}, {cy})",
        "verified": bool(fg_verify.get("verified") and uia_verify.get("verified")),
        "post_state": {**fg_verify, **uia_verify},
    }


def handle_click_mark(
    mark_id: Optional[int],
    control_mode: str,
    clicks: int,
    button: str,
    app: Optional[str] = None,
    text: Optional[str] = None,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import find_mark_by_id, uia_invoke_control, uia_set_value

    if mark_id is None:
        return {"success": False, "result": None, "error": "mark_id required for click_mark"}
    ctrl = find_mark_by_id(mark_id)
    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
        return {
            "success": False,
            "result": None,
            "error": f"Mark #{mark_id} not found or invalid. Call screen_probe(action='set_of_mark') first.",
        }
    cx, cy = ctrl["cx"], ctrl["cy"]
    if control_mode == "drive":
        yielded = _drive_click_guarded(cx, cy, clicks=clicks, button=button)
        if yielded:
            return yielded
    else:
        uia_result = uia_invoke_control(ctrl.get("name", ""), app=app or "")
        if not uia_result.get("success"):
            return {
                "success": False,
                "verified": False,
                "post_state": {},
                "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
            }
        if text:
            set_result = uia_set_value(ctrl.get("name", ""), str(text), app=app or "")
            if not set_result.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "post_state": {},
                    "error": "Could not type text after focusing/invoking click mark",
                }
    fg_verify = _verify_foreground_window()
    uia_verify = _verify_uia_focus_or_value(ctrl.get("name", ""), app=app or "")
    return {
        "success": True,
        "result": f"Clicked mark #{mark_id} '{ctrl.get('name', '')}' at ({cx}, {cy})",
        "verified": bool(fg_verify.get("verified") and uia_verify.get("verified")),
        "post_state": {**fg_verify, **uia_verify},
    }


def handle_click_control(
    target: Optional[str],
    app: Optional[str],
    control_mode: str,
    clicks: int,
    button: str,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import uia_find_control, uia_invoke_control

    if not target:
        return {"success": False, "result": None, "error": "target required for click_control"}
    ctrl = uia_find_control(target, app=app or "", max_items=60)
    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
        return {
            "success": False,
            "result": None,
            "error": f"Control '{target}' not found in {app or 'active window'}. Call screen_probe(action='set_of_mark') first.",
        }
    cx, cy = ctrl["cx"], ctrl["cy"]
    if control_mode == "drive":
        yielded = _drive_click_guarded(cx, cy, clicks=clicks, button=button)
        if yielded:
            return yielded
    else:
        uia_result = uia_invoke_control(target, app=app or "")
        if not uia_result.get("success"):
            return {
                "success": False,
                "verified": False,
                "post_state": {},
                "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
            }
    fg_verify = _verify_foreground_window()
    uia_verify = _verify_uia_focus_or_value(target, app=app or "")
    return {
        "success": True,
        "result": f"Clicked control '{target}' at ({cx}, {cy})",
        "verified": bool(fg_verify.get("verified") and uia_verify.get("verified")),
        "post_state": {**fg_verify, **uia_verify},
    }


def handle_type_element(
    target: Optional[str],
    text: Optional[str],
    app: Optional[str],
    control_mode: str,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import (
        find_control_by_name,
        is_sensitive_element,
        uia_set_value,
    )

    if text is None:
        return {"success": False, "result": None, "error": "text required for type_element"}
    field_name = (target or "").strip()
    if not field_name:
        win32_type_unicode(str(text))
        return {
            "success": True,
            "result": f"Typed {len(str(text))} chars into focused field",
            "verified": True,
            "post_state": {},
        }

    if re.search(r"pass(word|code)|\bpin\b|otp|cvv|card number", field_name, re.I):
        return {
            "success": False,
            "result": None,
            "error": "Refused: cannot type into password/PIN/OTP/card fields.",
        }
    ctrl = find_control_by_name(field_name, app=app or "")
    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
        return {"success": False, "result": None, "error": f"Field '{field_name}' not found"}
    if is_sensitive_element(ctrl):
        return {
            "success": False,
            "result": None,
            "error": "Refused: target UIA element is marked sensitive/password.",
        }

    if control_mode == "background":
        uia_result = uia_set_value(field_name, str(text), app=app or "")
        if not uia_result.get("success"):
            return {
                "success": False,
                "verified": False,
                "post_state": {},
                "error": "Background cursor-free UIA set_value failed; this action requires mode='drive'",
            }
        post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
        return {
            "success": True,
            "result": f"Set value via UIA on '{field_name}'",
            "verified": bool(post_state.get("verified")),
            "post_state": post_state,
        }

    win32_click_at(ctrl["cx"], ctrl["cy"])
    win32_type_unicode(str(text))
    post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
    return {
        "success": True,
        "result": f"Typed {len(str(text))} chars into '{field_name}'",
        "verified": bool(post_state.get("verified")),
        "post_state": post_state,
    }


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
