"""Native Chromium CDP Controller over stdlib + websockets (zero Playwright/Selenium)."""

from __future__ import annotations

import asyncio
import ctypes
import ctypes.wintypes as wt
import json
import logging
import os
import sys
import threading
import time
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from nexus_tools.browser_cdp_js import (
    JS_DISPATCH_TYPE_EVENTS,
    JS_FIND_ANY_VISIBLE_ELEMENT,
    JS_LOCATE_ELEMENT,
    JS_PREPARE_EDITABLE,
    JS_READ_TEXT,
    JS_SCROLL_AND_READ,
    JS_SELECT_OPTION,
    JS_SOM_COLLECT,
    JS_VIDEO_TELEMETRY,
    JS_VISIBLE_ALERTS,
)

logger = logging.getLogger("nexus.browser_cdp")
_BROWSER_PROCS = frozenset({"chrome.exe", "msedge.exe", "brave.exe", "chrome", "msedge", "brave"})
_PRIVATE_U32 = None
_OBS_LOCK = threading.Lock()
_OBS_STATE: Dict[str, Any] = {"epoch": 0, "tab_id": "", "url": "", "scroll_y": 0, "marks": {}}
_ACTIVE_TAB_ID: str = ""


def get_cdp_port() -> int:
    try:
        return int(os.environ.get("NEXUS_CDP_PORT", "9222") or "9222")
    except Exception:
        return 9222


def _u32():
    global _PRIVATE_U32
    if _PRIVATE_U32 is None and sys.platform == "win32":
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        u32.GetForegroundWindow.argtypes = []
        u32.GetForegroundWindow.restype = wt.HWND
        u32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
        u32.GetWindowThreadProcessId.restype = wt.DWORD
        u32.ClientToScreen.argtypes = [wt.HWND, ctypes.POINTER(wt.POINT)]
        u32.ClientToScreen.restype = wt.BOOL
        u32.IsWindow.argtypes = [wt.HWND]
        u32.IsWindow.restype = wt.BOOL
        _PRIVATE_U32 = u32
    return _PRIVATE_U32


def is_foreground_chromium() -> Tuple[bool, int, str]:
    """Return (is_chromium, hwnd, proc_name) in <5ms without mutating global ctypes.windll."""
    if sys.platform != "win32":
        return False, 0, ""
    try:
        import psutil

        u32 = _u32()
        hwnd = int(u32.GetForegroundWindow() or 0)
        if not hwnd:
            return False, 0, ""
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return False, hwnd, ""
        pname = psutil.Process(pid.value).name().lower()
        return (pname in _BROWSER_PROCS), hwnd, pname
    except Exception:
        return False, 0, ""


def _http_text(url: str, timeout_s: float = 0.15) -> str:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _http_json(url: str, timeout_s: float = 0.15) -> Any:
    return json.loads(_http_text(url, timeout_s=timeout_s))


def list_tabs(port: Optional[int] = None) -> Optional[List[Dict[str, Any]]]:
    """Return active CDP page targets or None if CDP port is unreachable (<150ms)."""
    p = port or get_cdp_port()
    try:
        raw = _http_json(f"http://127.0.0.1:{p}/json/list", timeout_s=0.15)
        if not isinstance(raw, list):
            return None
        pages = [t for t in raw if isinstance(t, dict) and t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        return [
            {
                "id": str(t.get("id") or ""),
                "title": str(t.get("title") or ""),
                "url": str(t.get("url") or ""),
                "ws_url": str(t.get("webSocketDebuggerUrl") or ""),
                "active": idx == 0,
            }
            for idx, t in enumerate(pages)
        ]
    except Exception:
        return None


def cdp_available_for_foreground(*, require_fg: bool = True) -> Optional[Dict[str, Any]]:
    """Return {port, hwnd, proc, tabs, active_tab} if CDP is active for foreground browser, else None."""
    is_chr, hwnd, proc = is_foreground_chromium()
    if require_fg and not is_chr:
        return None
    tabs = list_tabs()
    if not tabs:
        return None
    active = next((t for t in tabs if _ACTIVE_TAB_ID and t["id"] == _ACTIVE_TAB_ID), tabs[0])
    return {"port": get_cdp_port(), "hwnd": hwnd, "proc": proc, "tabs": tabs, "active_tab": active}


def _run_coro(coro: Any) -> Any:
    """Run an async CDP coroutine cleanly whether or not an event loop is running."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    holder: Dict[str, Any] = {}

    def _runner() -> None:
        try:
            holder["res"] = asyncio.run(coro)
        except BaseException as exc:
            holder["err"] = exc

    t = threading.Thread(target=_runner, name="nexus-cdp-sync", daemon=True)
    t.start()
    t.join(timeout=12.0)
    if "err" in holder:
        raise holder["err"]
    return holder.get("res")


async def _cdp_rpc(ws_url: str, calls: List[Tuple[str, Dict[str, Any]]]) -> List[Dict[str, Any]]:
    import websockets

    results: List[Dict[str, Any]] = []
    async with websockets.connect(ws_url, open_timeout=1.5, close_timeout=1.0, max_size=8_000_000) as ws:
        for idx, (method, params) in enumerate(calls, start=1):
            await ws.send(json.dumps({"id": idx, "method": method, "params": params}))
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=8.0)
                msg = json.loads(raw)
                if msg.get("id") == idx:
                    if "error" in msg:
                        raise RuntimeError(str(msg["error"]))
                    results.append(msg.get("result") or {})
                    break
            if method == "Page.bringToFront":
                await asyncio.sleep(0.05)
            elif method == "Input.dispatchMouseEvent":
                await asyncio.sleep(0.02)
    return results


def _eval_tab(ws_url: str, expr: str) -> Any:
    res = _run_coro(_cdp_rpc(ws_url, [("Runtime.evaluate", {"expression": expr, "returnByValue": True})]))
    r0 = (res[0] if res else {}).get("result") or {}
    return r0.get("value")


def _css_to_physical(hwnd: int, css_x: int, css_y: int, dpr: float = 1.0, outer_h: int = 0, inner_h: int = 0) -> Tuple[int, int]:
    """Map CSS viewport coordinates to physical screen coordinates for agent_cursor alignment."""
    if sys.platform != "win32" or not hwnd:
        return int(css_x), int(css_y)
    try:
        u32 = _u32()
        pt = wt.POINT(0, 0)
        if u32.IsWindow(hwnd) and u32.ClientToScreen(hwnd, ctypes.byref(pt)):
            chrome_top = max(0, int(outer_h) - int(inner_h) - 8) if (outer_h and inner_h) else 0
            px = int(pt.x) + int(round(css_x * float(dpr or 1.0)))
            py = int(pt.y) + int(round((css_y + chrome_top) * float(dpr or 1.0)))
            return px, py
    except Exception:
        pass
    return int(css_x), int(css_y)


def _animate_cursor(px: int, py: int, status: str = "ok", label: str = "") -> None:
    try:
        from nexus_ui.agent_cursor import get_agent_cursor

        get_agent_cursor().show_click(px, py, status=status, label=label)
    except Exception:
        pass


def cdp_list_tabs() -> Optional[Dict[str, Any]]:
    tabs = list_tabs()
    if tabs is None:
        return None
    return {"success": True, "tabs": [{"id": t["id"], "title": t["title"], "url": t["url"], "active": t["active"]} for t in tabs]}


def cdp_switch_tab(query: str) -> Optional[Dict[str, Any]]:
    global _ACTIVE_TAB_ID
    ctx = cdp_available_for_foreground(require_fg=False)
    if not ctx:
        return None
    q = str(query or "").strip().lower()
    tabs = ctx["tabs"]
    match = next((t for t in tabs if q in t["title"].lower() or q in t["url"].lower()), None)
    if not match:
        return {"success": False, "verified": False, "unverified_claim_guard": True, "error": f"No CDP tab matching '{query}'", "tabs": [t["title"] for t in tabs]}
    _http_text(f"http://127.0.0.1:{ctx['port']}/json/activate/{match['id']}", timeout_s=0.5)
    _ACTIVE_TAB_ID = match["id"]
    return {"success": True, "verified": True, "result": f"Switched to tab '{match['title']}'", "post_state": {"tab": match}, "evidence": {"title_changed": True}}


def _normalize_tab_query(s: str) -> str:
    import re
    q = str(s or "").strip().lower()
    if q.startswith("close "):
        q = q[6:].strip()
    q = re.sub(r"\s*-\s*(memory usage|google chrome|microsoft edge).*$", "", q).strip()
    return q


def cdp_close_tab(query: str) -> Optional[Dict[str, Any]]:
    global _ACTIVE_TAB_ID
    ctx = cdp_available_for_foreground(require_fg=False)
    if not ctx:
        return None
    q = _normalize_tab_query(query)
    tabs = ctx["tabs"]
    exact = [t for t in tabs if _normalize_tab_query(t["title"]) == q or t["url"].strip().lower() == q]
    matches = exact or [t for t in tabs if q in _normalize_tab_query(t["title"]) or q in t["url"].lower()]
    if not matches:
        return {"success": False, "verified": False, "unverified_claim_guard": True, "error": f"No CDP tab matching '{query}'"}
    if len(matches) > 1 and not exact:
        return {"success": False, "verified": False, "unverified_claim_guard": True, "error": f"Ambiguous tab close '{query}': matched {[m['title'] for m in matches]}"}
    target = matches[0]
    prev_active_id = str(ctx.get("active_tab", {}).get("id") or "")
    for t in tabs:
        if t["id"] == _ACTIVE_TAB_ID:
            prev_active_id = t["id"]
            break
    _http_text(f"http://127.0.0.1:{ctx['port']}/json/close/{target['id']}", timeout_s=0.5)
    if _ACTIVE_TAB_ID == target["id"]:
        _ACTIVE_TAB_ID = ""
    closed_ok = False
    remaining: List[Dict[str, Any]] = []
    for _ in range(15):
        time.sleep(0.06)
        remaining = list_tabs(ctx["port"]) or []
        if all(t["id"] != target["id"] for t in remaining):
            closed_ok = True
            break
    prev_tab_still_active = any(t["id"] == prev_active_id and t.get("active") for t in remaining)
    if closed_ok and prev_active_id and prev_active_id != target["id"] and any(t["id"] == prev_active_id for t in remaining) and not prev_tab_still_active:
        time.sleep(0.12)
        for _ in range(2):
            _http_text(f"http://127.0.0.1:{ctx['port']}/json/activate/{prev_active_id}", timeout_s=0.5)
            _ACTIVE_TAB_ID = prev_active_id
            prev_obj = next((t for t in (list_tabs(ctx["port"]) or []) if t["id"] == prev_active_id), None)
            if prev_obj and _eval_tab(prev_obj["ws_url"], "document.visibilityState") == "visible":
                break
            time.sleep(0.08)
    return {
        "success": closed_ok,
        "verified": closed_ok,
        "result": f"Closed tab '{target['title']}'" if closed_ok else None,
        "error": None if closed_ok else f"Tab '{target['title']}' still open",
        "post_state": {"closed_tab": target["title"], "remaining_tabs": [t["title"] for t in remaining]},
        "evidence": {"title_changed": closed_ok},
    }


def cdp_set_of_mark(max_elements: int = 40) -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    tab = ctx["active_tab"]
    data = _eval_tab(tab["ws_url"], f"({JS_SOM_COLLECT})({int(max_elements)})")
    if not isinstance(data, dict):
        return None
    dpr = float(data.get("dpr") or 1.0)
    oh, ih = int(data.get("outer_h") or 0), int(data.get("viewport_h") or 0)
    elements: List[Dict[str, Any]] = []
    for e in data.get("elements", []):
        px, py = _css_to_physical(ctx["hwnd"], int(e["cx"]), int(e["cy"]), dpr=dpr, outer_h=oh, inner_h=ih)
        elements.append({
            "id": e["id"], "name": e.get("name", ""), "control_type": e.get("role", "button"),
            "automation_id": f"cdp:{e['id']}", "cx": px, "cy": py,
            "css_x": int(e["cx"]), "css_y": int(e["cy"]),
            "rect": e.get("rect", {}), "in_modal": bool(e.get("in_modal")),
            "checked": e.get("checked"), "source": "cdp",
        })
    with _OBS_LOCK:
        _OBS_STATE["epoch"] += 1
        _OBS_STATE["tab_id"] = tab["id"]
        _OBS_STATE["url"] = str(data.get("url") or "")
        _OBS_STATE["scroll_y"] = int(data.get("scroll_y") or 0)
        _OBS_STATE["marks"] = {el["id"]: el for el in elements}
        epoch = _OBS_STATE["epoch"]
    return {"elements": elements, "count": len(elements), "timestamp": time.time(), "foreground_hwnd": ctx["hwnd"], "obs_epoch": epoch, "source": "cdp"}


def _dispatch_cdp_click(ws_url: str, css_x: int, css_y: int, clicks: int = 1, button: str = "left") -> None:
    btn = "right" if button == "right" else "left"
    calls: List[Tuple[str, Dict[str, Any]]] = [
        ("Page.bringToFront", {}),
        ("Emulation.setFocusEmulationEnabled", {"enabled": True}),
        ("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": float(css_x), "y": float(css_y), "button": "none", "buttons": 0}),
    ]
    for c in range(1, max(1, int(clicks)) + 1):
        calls.append(("Input.dispatchMouseEvent", {"type": "mousePressed", "x": float(css_x), "y": float(css_y), "button": btn, "buttons": 1, "clickCount": c}))
        calls.append(("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": float(css_x), "y": float(css_y), "button": btn, "buttons": 0, "clickCount": c}))
    _run_coro(_cdp_rpc(ws_url, calls))


def cdp_click(
    *,
    mark_id: Optional[int] = None,
    target: Optional[str] = None,
    clicks: int = 1,
    button: str = "left",
    text: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    tab = ctx["active_tab"]
    if mark_id is not None:
        with _OBS_LOCK:
            same_tab = _OBS_STATE["tab_id"] == tab["id"]
            cached_url = _OBS_STATE["url"]
        if same_tab and cached_url and cached_url != tab["url"]:
            refreshed = cdp_set_of_mark(40) or {}
            return {
                "success": False, "stale_target": True, "verified": False, "unverified_claim_guard": True,
                "error": f"UI shifted: page navigated before click_mark({mark_id}). Use refreshed active_controls.",
                "active_controls": [{"mark_id": e["id"], "name": e["name"], "role": e["control_type"]} for e in refreshed.get("elements", [])[:25]],
            }
    spec = {"mark_id": mark_id, "target": target}
    loc = _eval_tab(tab["ws_url"], f"({JS_LOCATE_ELEMENT})({json.dumps(spec)})")
    if not isinstance(loc, dict) or not loc.get("found"):
        if target and mark_id is None:
            sel_try = cdp_select_option(text=target)
            if isinstance(sel_try, dict) and sel_try.get("success"):
                return sel_try
        return None if target and mark_id is None else {
            "success": False, "verified": False, "unverified_claim_guard": True,
            "error": f"CDP element not found (mark_id={mark_id}, target={target})",
        }
    if loc.get("is_select") and text is not None:
        return cdp_select_option(target=target, mark_id=mark_id, text=text)
    if loc.get("is_select") and text is None:
        _eval_tab(
            tab["ws_url"],
            f"(() => {{ const r = ({JS_LOCATE_ELEMENT})({json.dumps(spec)}); const el = r && r.cx !== undefined ? document.elementFromPoint(r.cx, r.cy) : null; if (el && el.focus) el.focus(); }})()",
        )
        return {
            "success": True, "verified": True,
            "result": f"Focused <select> '{loc.get('name') or target or mark_id}'",
            "post_state": {"hint": "Use desktop_automation(action='type_element', target='<label>', text='<option>') or click_control(target='<option>') to choose an option."},
            "evidence": {"foreground_verified": True},
        }

    cx, cy = int(loc["cx"]), int(loc["cy"])
    px, py = _css_to_physical(ctx["hwnd"], cx, cy, float(loc.get("dpr") or 1.0), int(loc.get("outer_h") or 0), int(loc.get("inner_h") or 0))
    _animate_cursor(px, py, status="ok")
    _dispatch_cdp_click(tab["ws_url"], cx, cy, clicks=clicks, button=button)
    time.sleep(0.08)

    post_loc = _eval_tab(tab["ws_url"], f"({JS_LOCATE_ELEMENT})({json.dumps(spec)})") or {}
    checked_before = loc.get("checked")
    checked_after = post_loc.get("checked") if isinstance(post_loc, dict) else None
    toggle_changed = (checked_before is not None and checked_after is not None and checked_before != checked_after)
    if checked_before is not None and not toggle_changed:
        post_loc = _eval_tab(tab["ws_url"], f"({JS_LOCATE_ELEMENT})({json.dumps({**spec, 'click_fallback': True})})") or {}
        checked_after = post_loc.get("checked") if isinstance(post_loc, dict) else None
        toggle_changed = (checked_before is not None and checked_after is not None and checked_before != checked_after)

    if text is not None:
        typed = cdp_type(text, mark_id=mark_id, target=target, clear_first=False)
        if typed is not None:
            return typed

    refreshed = cdp_set_of_mark(25) or {}
    active_controls = [{"mark_id": e["id"], "name": e["name"], "role": e["control_type"]} for e in refreshed.get("elements", [])]
    title_after = str(post_loc.get("title") or tab["title"])
    url_after = str(post_loc.get("url") or tab["url"])
    visible_alerts = str(_eval_tab(tab["ws_url"], JS_VISIBLE_ALERTS) or "").strip()
    ev: Dict[str, Any] = {
        "foreground_verified": True,
        "clicked_element": {"name": loc.get("name", ""), "role": loc.get("role", ""), "tag": loc.get("tag", "")},
        "title_changed": bool(title_after != tab["title"] or url_after != tab["url"]),
    }
    if checked_before is not None:
        ev["toggle_changed"] = bool(toggle_changed)
    post_st: Dict[str, Any] = {"foreground_title": title_after, "url": url_after, "checked": checked_after, "active_controls": active_controls}
    if visible_alerts:
        post_st["visible_alerts"] = visible_alerts
        return {
            "success": True,
            "verified": False,
            "validation_error": visible_alerts,
            "unverified_claim_guard": True,
            "result": f"CDP clicked '{loc.get('name') or target or mark_id}' at ({px}, {py}) [validation_error: {visible_alerts}]",
            "hint": f"Form/action rejected with validation error: '{visible_alerts}'. Fix the offending field (use clear_first=True to replace invalid text) before clicking submit again.",
            "post_state": post_st,
            "active_controls": active_controls,
            "evidence": ev,
        }
    return {
        "success": True,
        "verified": True,
        "result": f"CDP clicked '{loc.get('name') or target or mark_id}' at ({px}, {py})",
        "post_state": post_st,
        "active_controls": active_controls,
        "evidence": ev,
    }


def cdp_find_element_rect(target: str) -> Optional[Dict[str, Any]]:
    """Locate any visible on-screen DOM node (including non-interactive badges) for zero-click annotate."""
    ctx = cdp_available_for_foreground(require_fg=False)
    if not ctx or not str(target or "").strip():
        return None
    tab = ctx["active_tab"]
    res = _eval_tab(tab["ws_url"], f"({JS_FIND_ANY_VISIBLE_ELEMENT})({json.dumps(str(target))})")
    if not isinstance(res, dict) or "cx" not in res:
        return None
    px, py = _css_to_physical(ctx["hwnd"], int(res["cx"]), int(res["cy"]), float(res.get("dpr") or 1.0), int(res.get("outer_h") or 0), int(res.get("inner_h") or 0))
    rad = max(24, int(max(int(res.get("w") or 24), int(res.get("h") or 24)) * 0.6))
    return {"px": px, "py": py, "radius": rad, "tag": res.get("tag", ""), "name": res.get("name", "")}


def cdp_select_option(*, target: Optional[str] = None, mark_id: Optional[int] = None, text: str = "") -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    tab = ctx["active_tab"]
    res = _eval_tab(tab["ws_url"], f"({JS_SELECT_OPTION})({json.dumps({'target': target, 'mark_id': mark_id, 'text': text})})")
    if not isinstance(res, dict) or not res.get("ok"):
        return {
            "success": False,
            "verified": False,
            "is_select": bool((res or {}).get("is_select")),
            "unverified_claim_guard": True,
            "error": (res or {}).get("error", "Select failed"),
        }
    px, py = _css_to_physical(ctx["hwnd"], int(res["cx"]), int(res["cy"]), float(res.get("dpr") or 1.0), int(res.get("outer_h") or 0), int(res.get("inner_h") or 0))
    _animate_cursor(px, py, status="ok")
    return {
        "success": True, "verified": True,
        "result": f"Selected '{res.get('selected_text')}' in <select>",
        "post_state": {"selected_value": res.get("selected_value"), "selected_text": res.get("selected_text")},
        "evidence": {"foreground_verified": True, "text_entered": True},
    }


def cdp_type(text: str, *, target: Optional[str] = None, mark_id: Optional[int] = None, clear_first: bool = False, press_enter: bool = False) -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    tab = ctx["active_tab"]
    prep = _eval_tab(tab["ws_url"], f"({JS_PREPARE_EDITABLE})({json.dumps({'target': target, 'mark_id': mark_id, 'clear_first': False})})")
    if not isinstance(prep, dict) or not prep.get("ok"):
        if target is None and mark_id is None:
            return None
        return {
            "success": False, "verified": False, "unverified_claim_guard": True,
            "error": (prep or {}).get("error", "No editable DOM element focused"),
        }
    text_before = str(prep.get("current_text") or "")
    if clear_first:
        _eval_tab(tab["ws_url"], f"({JS_PREPARE_EDITABLE})({json.dumps({'target': target, 'mark_id': mark_id, 'clear_first': True})})")
    px, py = _css_to_physical(ctx["hwnd"], int(prep["cx"]), int(prep["cy"]), float(prep.get("dpr") or 1.0), int(prep.get("outer_h") or 0), int(prep.get("inner_h") or 0))
    _animate_cursor(px, py, status="ok")
    _run_coro(_cdp_rpc(tab["ws_url"], [("Input.insertText", {"text": str(text)})]))
    after = _eval_tab(tab["ws_url"], f"({JS_PREPARE_EDITABLE})({json.dumps({'target': target, 'mark_id': mark_id, 'clear_first': False})})") or {}
    cur_text = str(after.get("current_text") or "")
    if str(text) not in cur_text:
        after = _eval_tab(tab["ws_url"], f"({JS_PREPARE_EDITABLE})({json.dumps({'target': target, 'mark_id': mark_id, 'clear_first': clear_first, 'fallback_text': str(text)})})") or {}
        cur_text = str(after.get("current_text") or "")
    ev_info = _eval_tab(tab["ws_url"], f"({JS_DISPATCH_TYPE_EVENTS})({json.dumps({'press_enter': press_enter})})") or {}
    visible_alerts = str(_eval_tab(tab["ws_url"], JS_VISIBLE_ALERTS) or "").strip() if press_enter else ""
    entered = str(text) in cur_text
    ps: Dict[str, Any] = {"value_after": cur_text[:200], "chars_typed": len(str(text))}
    if isinstance(ev_info, dict) and ev_info.get("visible_links"):
        ps["visible_links"] = ev_info["visible_links"]
    out: Dict[str, Any] = {
        "success": entered,
        "verified": entered and not visible_alerts,
        **({} if (entered and not visible_alerts) else {"unverified_claim_guard": True}),
        "result": f"CDP typed {len(str(text))} chars" if entered else None,
        "error": None if entered else "CDP text verification failed after insertText",
        "post_state": ps,
        "evidence": {"foreground_verified": True, "text_entered": entered, "text_before": text_before[:200], "text_after": cur_text[:200], "cleared": bool(clear_first)},
    }
    if not clear_first and text_before.strip():
        out["note"] = "Appended to existing text. Pass clear_first=True to replace existing content completely."
    if visible_alerts:
        out["validation_error"] = visible_alerts
        ps["visible_alerts"] = visible_alerts
    return out


def cdp_scroll(scroll_amount: int = -12) -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    tab = ctx["active_tab"]
    notches = int(scroll_amount if scroll_amount not in (None, 0) else -12)
    if notches == -1:
        notches = -12
    elif notches == 1:
        notches = 12
    delta_px = -notches * 60  # negative notches = scroll down (positive deltaY)
    res = _eval_tab(tab["ws_url"], f"({JS_SCROLL_AND_READ})({delta_px})")
    if not isinstance(res, dict):
        return None
    return {
        "success": True, "verified": True,
        "result": f"CDP scrolled {delta_px}px (scroll_y={res.get('scroll_y')}/{res.get('max_scroll_y')})",
        "post_state": res,
        "evidence": {"foreground_verified": True},
    }


def cdp_read_text(query: str = "") -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    tab = ctx["active_tab"]
    res = _eval_tab(tab["ws_url"], JS_READ_TEXT)
    if not isinstance(res, dict):
        return None
    text = str(res.get("text") or "")
    matched = None
    if query:
        q = query.strip().lower()
        lines = [ln.strip() for ln in text.splitlines() if q in ln.lower()]
        matched = lines[:10]
    return {
        "text": text[:16000],
        "title": res.get("title", ""),
        "url": res.get("url", ""),
        "scroll_y": res.get("scroll_y", 0),
        **({"matches": matched} if matched is not None else {}),
        "source": "cdp",
    }


def cdp_get_video_telemetry() -> Optional[Dict[str, Any]]:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return None
    res = _eval_tab(ctx["active_tab"]["ws_url"], JS_VIDEO_TELEMETRY)
    return res if isinstance(res, dict) else None


def cdp_advance_video() -> bool:
    ctx = cdp_available_for_foreground(require_fg=True)
    if not ctx:
        return False
    ws_url = ctx["active_tab"]["ws_url"]
    _run_coro(_cdp_rpc(ws_url, [
        ("Input.dispatchKeyEvent", {"type": "keyDown", "key": "ArrowDown", "code": "ArrowDown", "windowsVirtualKeyCode": 40}),
        ("Input.dispatchKeyEvent", {"type": "keyUp", "key": "ArrowDown", "code": "ArrowDown", "windowsVirtualKeyCode": 40}),
    ]))
    return True
