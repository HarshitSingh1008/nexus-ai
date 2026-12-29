"""UIA target resolution, post-action state collection, and evidence helpers."""

from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple

_GENERIC_ROLES = {"", "client", "unknown", "custom"}
_NON_EDITABLE_ROLES = {"window", "pane", "tabitem", "button", "toolbar", "menuitem"}
_BROWSER_PROCS = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe",
    "opera.exe", "vivaldi.exe", "chrome", "msedge", "firefox", "brave",
}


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
        cached = list((__import__("nexus_tools.win_driver.vision", fromlist=["get_mark_cache"]).get_mark_cache() or {}).get("uia_controls") or [])
        for src_controls in (controls, cached):
            if want_role:
                for el in src_controls:
                    if str(el.get("name") or "").strip().lower() == want_name and str(el.get("type") or "").strip().lower() == want_role:
                        return el
            exact_matches = [el for el in src_controls if str(el.get("name") or "").strip().lower() == want_name]
            if exact_matches:
                for el in exact_matches:
                    if str(el.get("type") or "").strip().lower() in ("button", "hyperlink", "edit", "combobox", "checkbox", "radiobutton", "tabitem", "menuitem"):
                        return el
                return exact_matches[0]
            if want_role:
                for el in src_controls:
                    if want_name in str(el.get("name") or "").strip().lower() and str(el.get("type") or "").strip().lower() == want_role:
                        return el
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
