"""UIA and grounded element action handlers extracted from desktop_automation."""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from nexus_tools.win_driver.keyboard import win32_type_unicode
from nexus_tools.win_driver.mouse import win32_click_at

_GENERIC_ROLES = {"", "client", "unknown", "custom"}
_INVOKE_ROLES = {"button", "tabitem", "menuitem", "checkbox"}
_NON_EDITABLE_ROLES = {"window", "pane", "tabitem", "button", "toolbar", "menuitem"}
_BROWSER_PROCS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "chrome", "msedge", "firefox", "brave"}


def _cursor_click(x: int, y: int, status: str = "ok", label: str = "") -> None:
    """Animate separate agent cursor (never moves OS mouse or blocks UI)."""
    try:
        from nexus_ui.agent_cursor import get_agent_cursor

        get_agent_cursor().show_click(x, y, status=status, label=label)
    except Exception:
        pass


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


def _parse_control_target(target: Any) -> Dict[str, str]:
    """Parse target string, JSON object string, or dict into {automation_id, name, role}."""
    if isinstance(target, dict):
        data = target
    else:
        raw = str(target or "").strip()
        if raw.startswith("{"):
            try:
                parsed = json.loads(raw)
                data = parsed if isinstance(parsed, dict) else {"name": raw}
            except Exception:
                data = {"name": raw}
        else:
            data = {"name": raw}
    aid = str(data.get("AutomationId") or data.get("automationId") or data.get("automation_id") or "").strip()
    name = str(data.get("Name") or data.get("name") or data.get("title") or "").strip()
    role = str(data.get("Role") or data.get("role") or data.get("control_type") or data.get("type") or "").strip()
    if role.lower() in _GENERIC_ROLES:
        role = ""
    return {"automation_id": aid, "name": name, "role": role}


def _build_evidence(
    post_state: Optional[Dict[str, Any]] = None,
    *,
    foreground_verified: Optional[bool] = None,
    toggle_changed: Optional[bool] = None,
    text_entered: Optional[bool] = None,
) -> Dict[str, Any]:
    """Build a compact standardized evidence dict for mutating UI actions."""
    ps = post_state or {}
    fg = ps.get("foreground") or {}
    ev: Dict[str, Any] = {
        "foreground_verified": (
            bool(foreground_verified)
            if foreground_verified is not None
            else ("error" not in fg if fg else None)
        ),
        "clicked_element": ps.get("clicked_element"),
        "focused_after": ps.get("focused_after"),
        "title_changed": ps.get("window_changed"),
    }
    if toggle_changed is not None:
        ev["toggle_changed"] = bool(toggle_changed)
    if text_entered is not None:
        ev["text_entered"] = bool(text_entered)
    return {k: v for k, v in ev.items() if v is not None}


def build_da_response(
    result: Any,
    verified: bool,
    post_state: Dict[str, Any],
    action: str,
    control_mode: str,
    is_mutating: bool,
    duration_ms: int,
    out: Optional[Dict[str, Any]] = None,
) -> str:
    """Build standardized JSON response for desktop_automation with evidence and claim guard."""
    evidence = out.get("evidence") if isinstance(out, dict) else None
    if is_mutating and evidence is None:
        evidence = _build_evidence(
            post_state,
            text_entered=(True if action in ("type", "type_element", "paste") else None),
        )
    resp: Dict[str, Any] = {
        "success": True,
        "result": result,
        "error": None,
        "verified": verified,
        "post_state": post_state,
        "duration_ms": duration_ms,
        "control_mode": control_mode,
    }
    if evidence is not None:
        resp["evidence"] = evidence
    if is_mutating and not verified:
        resp["unverified_claim_guard"] = True
    return json.dumps(resp)


def _find_control_smart(parsed: Dict[str, str], app: str = "", max_items: int = 80) -> Optional[Dict[str, Any]]:
    """Find a UIA control using parsed AutomationId, Name, and/or Role."""
    from nexus_tools.screen_probe import list_foreground_controls, uia_find_control
    from nexus_tools.tools.t10_window_manager import focus_window_verified

    if app:
        focus_window_verified(app)
    controls = list_foreground_controls(max_items=max_items, include_text=True).get("controls", [])
    aid = parsed.get("automation_id", "").lower()
    want_name = parsed.get("name", "").lower()
    want_role = parsed.get("role", "").lower()

    if aid and want_name:
        for el in controls:
            if (
                str(el.get("automationId") or "").strip().lower() == aid
                and str(el.get("name") or "").strip().lower() == want_name
            ):
                return el
    elif aid:
        for el in controls:
            if str(el.get("automationId") or "").strip().lower() == aid:
                return el
    if want_name:
        for src_controls in (controls, list((__import__("nexus_tools.win_driver.vision", fromlist=["get_mark_cache"]).get_mark_cache() or {}).get("uia_controls") or [])):
            # 1. Exact name + role
            if want_role:
                for el in src_controls:
                    if str(el.get("name") or "").strip().lower() == want_name and str(el.get("type") or "").strip().lower() == want_role:
                        return el
            # 2. Exact name (prefer actionable Button/Hyperlink/Edit/TabItem over passive ListItem/Text)
            exact_matches = [el for el in src_controls if str(el.get("name") or "").strip().lower() == want_name]
            if exact_matches:
                for el in exact_matches:
                    if str(el.get("type") or "").strip().lower() in ("button", "hyperlink", "edit", "combobox", "checkbox", "radiobutton", "tabitem", "menuitem"):
                        return el
                return exact_matches[0]
            # 3. Substring name + role
            if want_role:
                for el in src_controls:
                    if want_name in str(el.get("name") or "").strip().lower() and str(el.get("type") or "").strip().lower() == want_role:
                        return el
            # 4. Substring name
            for el in src_controls:
                if want_name in str(el.get("name") or "").strip().lower():
                    return el
        return uia_find_control(parsed.get("name", ""), app=app, max_items=max_items)
    return None


def _elements_contradict(expected_name: str, expected_role: str, actual_elem: Optional[Dict[str, Any]]) -> bool:
    """Return True if live ElementFromPoint clearly contradicts the cached mark target."""
    if not actual_elem:
        return False
    exp = (expected_name or "").strip().lower()
    act = str(actual_elem.get("name") or "").strip().lower()
    act_role = str(actual_elem.get("role") or "").strip().lower()
    if not exp or not act:
        return False
    if exp == act or exp in act or act in exp:
        return False
    if exp.startswith("close "):
        exp_rest = exp[6:].strip()
        if act.startswith("close "):
            return exp_rest != act[6:].strip()
        if act != "close" and exp_rest and exp_rest not in act and act not in exp_rest:
            return True
    exp_tokens = {t for t in re.findall(r"[a-z0-9]+", exp) if len(t) > 2}
    act_tokens = {t for t in re.findall(r"[a-z0-9]+", act) if len(t) > 2}
    if act_role in ("button", "tabitem", "menuitem", "hyperlink", "edit", "checkbox", "radiobutton", "listitem", "text"):
        if exp_tokens and act_tokens and not (exp_tokens & act_tokens):
            return True
    return False


def _compact_active_controls(max_items: int = 25, hwnd: int = 0, update_cache: bool = True) -> List[Dict[str, Any]]:
    """Fetch bounded top-N interactive controls (<=350ms) and optionally refresh the Set-of-Mark cache."""
    from nexus_tools.screen_probe import list_foreground_controls, update_mark_cache_from_controls
    from nexus_tools.win_driver.vision import _sort_controls_row_major

    t0 = time.perf_counter()
    raw = list_foreground_controls(max_items=max_items, include_text=False).get("controls", [])
    if time.perf_counter() - t0 > 0.35:
        raw = raw[:max_items]
    if update_cache:
        elems = update_mark_cache_from_controls(raw, hwnd=hwnd)
        return [
            {
                "mark_id": e["id"],
                "name": e.get("name", ""),
                "role": e.get("control_type", ""),
                "cx": e.get("cx"),
                "cy": e.get("cy"),
            }
            for e in elems[:max_items]
        ]
    sorted_raw = _sort_controls_row_major([c for c in raw if "cx" in c and "cy" in c])
    return [
        {
            "mark_id": idx,
            "name": c.get("name", ""),
            "role": c.get("type", ""),
            "cx": c.get("cx"),
            "cy": c.get("cy"),
        }
        for idx, c in enumerate(sorted_raw[:max_items], start=1)
    ]


def collect_post_action_state(
    title_before: str = "",
    px: Optional[int] = None,
    py: Optional[int] = None,
    wait_s: float = 0.10,
) -> Dict[str, Any]:
    """Wait briefly after action and return truthful post_state + updated active_controls (<=350ms)."""
    from nexus_tools.screen_probe import (
        get_foreground_window,
        uia_element_from_point,
        uia_get_focused_element,
    )

    t0 = time.perf_counter()
    if wait_s > 0:
        time.sleep(wait_s)
    fg = get_foreground_window()
    title_after = str(fg.get("title") or "")
    hwnd = int(fg.get("hwnd") or 0)
    clicked_element = uia_element_from_point(px, py) if (px is not None and py is not None) else None
    focused_after = uia_get_focused_element() if (time.perf_counter() - t0) < 0.28 else None
    active_controls = _compact_active_controls(max_items=25, hwnd=hwnd) if (time.perf_counter() - t0) < 0.35 else []
    return {
        "clicked_element": clicked_element,
        "focused_after": focused_after,
        "title_before": title_before,
        "title_after": title_after,
        "window_changed": bool(title_before and title_after and title_before != title_after),
        "active_controls": active_controls,
        "foreground": fg,
        "foreground_title": title_after,
    }


def check_editable_focus() -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Inspect focused UIA element before typing; hard-refuse when focus is non-editable."""
    from nexus_tools.screen_probe import get_foreground_window, uia_get_focused_element

    focused = uia_get_focused_element()
    if not focused:
        return True, None, None
    if focused.get("editable") is True or str(focused.get("ariaRole") or "").strip().lower() in ("textbox", "searchbox", "combobox"):
        return True, focused, None
    role = str(focused.get("role") or "").strip().lower()
    fg = get_foreground_window()
    proc = str(fg.get("process") or "").strip().lower()
    browser_non_editable = {"document", "group", "text", "custom", "listitem", "image", "hyperlink"}
    is_non_editable = (role in _NON_EDITABLE_ROLES and not (proc == "notepad.exe" and role == "window")) or (proc in _BROWSER_PROCS and role in browser_non_editable)
    if is_non_editable:
        warn = (
            f"Refused to type: focused element '{focused.get('role', 'Unknown')}: {focused.get('name', '')}' "
            "is not an editable text box. Click the input box via screen_probe(action='set_of_mark') + "
            "desktop_automation(action='click_mark') first."
        )
        return False, focused, warn
    return True, focused, None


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
