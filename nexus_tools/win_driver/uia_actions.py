"""UIA and grounded element action handlers extracted from desktop_automation."""

from __future__ import annotations

import re
import time
from typing import Any, Dict, Optional, Tuple

from nexus_tools.win_driver.keyboard import win32_type_unicode
from nexus_tools.win_driver.mouse import win32_click_at
from nexus_tools.win_driver.uia_queries import (  # noqa: F401
    _BROWSER_PROCS,
    _GENERIC_ROLES,
    _NON_EDITABLE_ROLES,
    _build_evidence,
    _compact_active_controls,
    _cursor_click,
    _elements_contradict,
    _find_control_smart,
    _parse_control_target,
    _verify_foreground_window,
    _verify_uia_focus_or_value,
    build_da_response,
    check_editable_focus,
    collect_post_action_state,
)
from nexus_tools.win_driver.uia_window_ops import (  # noqa: F401
    check_browser_hotkey_safety,
    dispatch_window_action,
    ensure_target_window_focus,
    handle_dry_run,
    handle_scroll_action,
)

_INVOKE_ROLES = {"button", "tabitem", "menuitem", "checkbox"}


def handle_type_action(
    text: str,
    interval: float,
    app: Optional[str],
    window_title: Optional[str],
) -> Dict[str, Any]:
    """Type or paste text with pre-type editable-focus hard refusal and post-action snapshot."""
    from nexus_tools import screen_probe as _sp
    from nexus_tools.win_driver import UIPIBlockedError, clipboard_paste

    try:
        from nexus_tools.browser_cdp import cdp_available_for_foreground, cdp_type

        if not app and not window_title and cdp_available_for_foreground():
            cdp_res = cdp_type(str(text), clear_first=False)
            if cdp_res is not None:
                return cdp_res
    except Exception:
        pass

    is_editable, focused_el, focus_warn = check_editable_focus() if not app else (True, None, None)
    if not is_editable:
        fg_now = _sp.get_foreground_window() or {}
        active_controls = _compact_active_controls(max_items=25, hwnd=int(fg_now.get("hwnd") or 0))
        return {
            "success": False,
            "verified": False,
            "error": focus_warn,
            "focused_element": focused_el,
            "active_controls": active_controls,
            "post_state": {"focused_element": focused_el, "active_controls": active_controls},
        }
    fg_before = _sp.get_foreground_window() or {}
    title_before = str(fg_before.get("title") or "")
    proc_before = str(fg_before.get("process") or "").lower()
    if (
        any(c in text for c in ("\n", "\r", "\t"))
        or any(ord(c) > 127 for c in text)
        or len(text) > 60
        or ((app or window_title or "notepad" in proc_before) and len(text) > 20)
    ):
        clipboard_paste(text, restore_previous=True, snapshot_undo=True)
        result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
    else:
        try:
            _sp.win32_type_unicode(str(text))
        except UIPIBlockedError as uipi_err:
            return {"success": False, "error": str(uipi_err), "uipi_blocked": True, "input_dropped": True}
        except Exception:
            import pyautogui
            pyautogui.write(text, interval=min(interval, 0.02))
        result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
    post_state = collect_post_action_state(title_before=title_before, wait_s=0.10)
    post_state.update({"chars_typed": len(text), "focused_element": focused_el})
    return {"success": True, "result": result, "verified": True, "post_state": post_state}


def handle_paste_action(text: Optional[str], app: Optional[str]) -> Dict[str, Any]:
    """Paste text (or current clipboard if text is None) with editable-focus hard refusal."""
    from nexus_tools import screen_probe as _sp
    from nexus_tools.win_driver import clipboard_paste

    is_editable, focused_el, focus_warn = check_editable_focus() if not app else (True, None, None)
    if not is_editable:
        fg_now = _sp.get_foreground_window() or {}
        active_controls = _compact_active_controls(max_items=25, hwnd=int(fg_now.get("hwnd") or 0))
        return {
            "success": False,
            "verified": False,
            "error": focus_warn,
            "focused_element": focused_el,
            "active_controls": active_controls,
            "post_state": {"focused_element": focused_el, "active_controls": active_controls},
        }
    title_before = str((_sp.get_foreground_window() or {}).get("title") or "")
    if text is None:
        _sp.win32_hotkey(["ctrl", "v"])
        paste_state = {"pasted_from_clipboard": True}
        result = "Pasted current clipboard via Ctrl+V"
    else:
        paste_state = clipboard_paste(text, restore_previous=False, snapshot_undo=True)
        result = f"Pasted {len(text)} chars via clipboard"
    post_state = collect_post_action_state(title_before=title_before, wait_s=0.10)
    post_state.update(paste_state)
    post_state["focused_element"] = focused_el
    return {"success": True, "result": result, "verified": True, "post_state": post_state}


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
    _cursor_click(cx, cy, status="ok")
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


def _execute_control_click(
    ctrl_spec: Dict[str, Any],
    *,
    ctrl_name: str,
    ctrl_role: str,
    cx: int,
    cy: int,
    control_mode: str,
    clicks: int,
    button: str,
    app: Optional[str],
    text: Optional[str],
    hwnd_before: int,
    title_before: str,
    result_label: str,
) -> Dict[str, Any]:
    """Single authoritative execution path for click_mark and click_control."""
    from nexus_tools.screen_probe import uia_invoke_control, uia_invoke_element, uia_set_value

    invoked_directly = False
    toggle_changed: Optional[bool] = None
    if clicks == 1 and button == "left" and ctrl_role.lower() in _INVOKE_ROLES:
        inv = uia_invoke_element(ctrl_spec, hwnd=hwnd_before or None)
        invoked_directly = bool(inv.get("success"))
        if ctrl_role.lower() == "checkbox":
            toggle_changed = invoked_directly

    if not invoked_directly:
        if control_mode == "drive":
            yielded = _drive_click_guarded(cx, cy, clicks=clicks, button=button)
            if yielded:
                return yielded
            if ctrl_role.lower() == "checkbox":
                toggle_changed = True
            if text:
                if ctrl_role.lower() == "combobox":
                    import pyautogui
                    from nexus_tools.win_driver.keyboard import press_key
                    time.sleep(0.15)
                    pyautogui.write(str(text), interval=0.03)
                    time.sleep(0.05)
                    press_key("enter")
                else:
                    time.sleep(0.15)
                    typed_out = handle_type_action(str(text), 0.02, app, None)
                    if not typed_out.get("success"):
                        return typed_out
        else:
            uia_result = uia_invoke_control(ctrl_name, app=app or "")
            if not uia_result.get("success"):
                return {
                    "success": False,
                    "verified": False,
                    "unverified_claim_guard": True,
                    "post_state": {},
                    "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                }
            if text:
                set_result = uia_set_value(ctrl_name, str(text), app=app or "")
                if not set_result.get("success"):
                    return {
                        "success": False,
                        "verified": False,
                        "unverified_claim_guard": True,
                        "post_state": {},
                        "error": "Could not type text after focusing/invoking control",
                    }
    _cursor_click(cx, cy, status="ok")
    post_state = collect_post_action_state(title_before=title_before, px=cx, py=cy)
    if ctrl_role.lower() == "combobox" and not text:
        post_state["hint"] = "ComboBox clicked; to select an option use desktop_automation(action='type_element', target='<label>', text='<option>')."
    fg_ok = "error" not in (post_state.get("foreground") or {})
    out: Dict[str, Any] = {
        "success": True,
        "result": result_label,
        "verified": bool(fg_ok),
        "post_state": post_state,
        "active_controls": post_state.get("active_controls", []),
        "evidence": _build_evidence(post_state, foreground_verified=fg_ok, toggle_changed=toggle_changed, text_entered=bool(text) if text else None),
    }
    if not fg_ok:
        out["unverified_claim_guard"] = True
    return out


def handle_click_mark(
    mark_id: Optional[int],
    control_mode: str,
    clicks: int,
    button: str,
    app: Optional[str] = None,
    text: Optional[str] = None,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import find_mark_by_id, get_foreground_window, uia_element_from_point

    if mark_id is None:
        return {"success": False, "result": None, "verified": False, "unverified_claim_guard": True, "error": "mark_id required for click_mark"}
    ctrl = find_mark_by_id(mark_id)
    if ctrl and ctrl.get("source") == "cdp":
        try:
            from nexus_tools.browser_cdp import cdp_click

            cdp_res = cdp_click(mark_id=mark_id, clicks=clicks, button=button, text=text)
            if cdp_res is not None:
                return cdp_res
        except Exception:
            pass
    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
        available = _compact_active_controls(max_items=15, update_cache=False)
        return {
            "success": False,
            "result": None,
            "verified": False,
            "unverified_claim_guard": True,
            "error": f"Mark #{mark_id} not found or invalid. Use one of the valid mark_id values in available_marks.",
            "available_marks": [
                {"mark_id": c["mark_id"], "role": c.get("role", ""), "name": c.get("name", "")}
                for c in available
            ],
        }
    cx, cy = int(ctrl["cx"]), int(ctrl["cy"])
    expected_name = str(ctrl.get("name") or "")
    expected_role = str(ctrl.get("control_type") or ctrl.get("type") or "")

    # Pre-click stale_target safety via live ElementFromPoint
    live_el = uia_element_from_point(cx, cy)
    if _elements_contradict(expected_name, expected_role, live_el):
        _cursor_click(cx, cy, status="stale", label="STALE")
        fg_now = get_foreground_window()
        active_controls = _compact_active_controls(max_items=25, hwnd=int(fg_now.get("hwnd") or 0))
        actual_name = (live_el or {}).get("name", "") or (live_el or {}).get("role", "unknown")
        return {
            "success": False,
            "stale_target": True,
            "verified": False,
            "unverified_claim_guard": True,
            "error": (
                f"UI shifted: mark {mark_id} expected '{expected_name}' "
                f"but '{actual_name}' is now at that spot. Re-check updated controls and retry."
            ),
            "active_controls": active_controls,
            "post_state": {"expected": {"name": expected_name, "role": expected_role}, "actual": live_el},
        }

    fg_before = get_foreground_window()
    return _execute_control_click(
        {"name": expected_name, "type": expected_role, "automationId": ctrl.get("automation_id", ""), "cx": cx, "cy": cy},
        ctrl_name=expected_name,
        ctrl_role=expected_role,
        cx=cx,
        cy=cy,
        control_mode=control_mode,
        clicks=clicks,
        button=button,
        app=app,
        text=text,
        hwnd_before=int(fg_before.get("hwnd") or 0),
        title_before=str(fg_before.get("title") or ""),
        result_label=f"Clicked mark #{mark_id} '{expected_name}' at ({cx}, {cy})",
    )


def handle_click_control(
    target: Any,
    app: Optional[str],
    control_mode: str,
    clicks: int,
    button: str,
    mark_id: Optional[int] = None,
    text: Optional[str] = None,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import get_foreground_window

    if not target and mark_id is not None:
        if text is not None:
            return handle_click_mark(mark_id, control_mode, clicks, button, app=app, text=text)
        return handle_click_mark(mark_id, control_mode, clicks, button, app=app)
    if not target:
        available = _compact_active_controls(max_items=15)
        return {
            "success": False,
            "result": None,
            "verified": False,
            "unverified_claim_guard": True,
            "error": "target or mark_id required for click_control. Pass target='Name' or mark_id from available_marks.",
            "available_marks": [
                {"mark_id": c["mark_id"], "role": c.get("role", ""), "name": c.get("name", "")}
                for c in available
            ],
        }

    parsed = _parse_control_target(target)
    try:
        from nexus_tools.browser_cdp import cdp_available_for_foreground, cdp_click, cdp_close_tab, cdp_switch_tab

        if not app and cdp_available_for_foreground():
            t_str = str(parsed.get("name") or target).strip()
            if t_str.lower().startswith("close "):
                tab_res = cdp_close_tab(t_str[6:].strip())
                if tab_res is not None and tab_res.get("success"):
                    return tab_res
            cdp_res = cdp_click(target=t_str, clicks=clicks, button=button, text=text)
            if cdp_res is not None:
                return cdp_res
            if not t_str.lower().startswith("close "):
                tab_res = cdp_switch_tab(t_str)
                if tab_res is not None and tab_res.get("success"):
                    return tab_res
    except Exception:
        pass
    ctrl = _find_control_smart(parsed, app=app or "", max_items=80)
    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
        return {
            "success": False,
            "result": None,
            "verified": False,
            "unverified_claim_guard": True,
            "error": f"Control '{target}' not found in {app or 'active window'}. Call screen_probe(action='set_of_mark') first.",
        }
    cx, cy = int(ctrl["cx"]), int(ctrl["cy"])
    ctrl_name = str(ctrl.get("name") or parsed.get("name") or target)
    ctrl_role = str(ctrl.get("type") or parsed.get("role") or "")
    fg_before = get_foreground_window()
    return _execute_control_click(
        ctrl,
        ctrl_name=ctrl_name,
        ctrl_role=ctrl_role,
        cx=cx,
        cy=cy,
        control_mode=control_mode,
        clicks=clicks,
        button=button,
        app=app,
        text=text,
        hwnd_before=int(fg_before.get("hwnd") or 0),
        title_before=str(fg_before.get("title") or ""),
        result_label=f"Clicked control '{ctrl_name}' at ({cx}, {cy})",
    )


def handle_type_element(
    target: Optional[str],
    text: Optional[str],
    app: Optional[str],
    control_mode: str,
    mark_id: Optional[int] = None,
) -> Dict[str, Any]:
    from nexus_tools.screen_probe import (
        find_control_by_name,
        is_sensitive_element,
        uia_set_value,
    )

    if text is None:
        return {"success": False, "result": None, "error": "text required for type_element"}
    field_name = (target or "").strip()
    if not field_name and mark_id is not None:
        return handle_click_mark(mark_id, control_mode, 1, "left", app=app, text=text)
    if not field_name:
        return handle_type_action(str(text), 0.02, app, None)

    if re.search(r"pass(word|code)|\bpin\b|otp|cvv|card number", field_name, re.I):
        return {
            "success": False,
            "result": None,
            "error": "Refused: cannot type into password/PIN/OTP/card fields.",
        }
    try:
        from nexus_tools.browser_cdp import cdp_available_for_foreground, cdp_select_option, cdp_type

        if not app and cdp_available_for_foreground():
            sel_res = cdp_select_option(target=field_name, mark_id=mark_id, text=str(text))
            if sel_res is not None and (sel_res.get("success") or sel_res.get("is_select")):
                return sel_res
            cdp_res = cdp_type(str(text), target=field_name, mark_id=mark_id, clear_first=True)
            if cdp_res is not None:
                return cdp_res
    except Exception:
        pass
    ctrl = _find_control_smart(_parse_control_target(field_name), app=app or "", max_items=80) or find_control_by_name(field_name, app=app or "")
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
    time.sleep(0.12)
    if str(ctrl.get("type") or "").lower() == "combobox":
        import pyautogui
        from nexus_tools.win_driver.keyboard import press_key
        time.sleep(0.05)
        pyautogui.write(str(text), interval=0.03)
        time.sleep(0.05)
        press_key("enter")
        return {
            "success": True,
            "result": f"Selected '{text}' in ComboBox '{field_name}'",
            "verified": True,
            "post_state": collect_post_action_state(px=ctrl["cx"], py=ctrl["cy"], wait_s=0.10),
        }
    win32_type_unicode(str(text))
    post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
    return {
        "success": True,
        "result": f"Typed {len(str(text))} chars into '{field_name}'",
        "verified": bool(post_state.get("verified")),
        "post_state": post_state,
    }
