"""Action dispatch body extracted from t06_desktop_automation."""

from __future__ import annotations

import json
import sys
import time
from typing import Any, Dict, List, Optional

from nexus_tools import screen_probe as _sp
from nexus_tools.automation_guard import guard_check_abort, guard_disarm
from nexus_tools.win_driver import (
    UIPIBlockedError,
    clipboard_copy,
    clipboard_read,
    clipboard_write,
    hold_key,
    release_key,
    resolve_screen_coords,
)
from nexus_tools.win_driver.action_verifier import (
    capture_action_snapshot,
    compute_action_diff,
    wait_for_editable_focus,
)
from nexus_tools.win_driver.creative_actions import (
    cursor_hint as _cursor_hint,
    handle_annotate,
    handle_batch_action,
    handle_draw_path,
    handle_key_hold,
    handle_physical_click,
    handle_set_overlay_style,
)
from nexus_tools.win_driver.errors import UserTakeoverError
from nexus_tools.win_driver.uia_actions import (
    build_da_response,
    ensure_target_window_focus,
    handle_click_control,
    handle_click_element,
    handle_click_mark,
    handle_elements,
    handle_paste_action,
    handle_type_action,
    handle_type_element,
)
from nexus_tools.win_driver.vision import locate_on_screen, take_screenshot

GROUNDING_MAX_DISTANCE_PX = 32
GROUNDING_MAX_AGE_SECONDS = 30.0


def _normalize_key_name(k: str) -> str:
    s = str(k or "").strip().lower()
    return {
        "return": "enter", "escape": "esc", "pgdn": "pagedown", "page_down": "pagedown",
        "pgup": "pageup", "page_up": "pageup", "spacebar": "space",
    }.get(s, s)


def _err(msg: str, **extra: Any) -> str:
    return json.dumps({"success": False, "result": None, "error": msg, "verified": False, "post_state": {}, **extra})


def dispatch_desktop_action(
    *,
    pyautogui: Any,
    start_time: float,
    control_mode: str,
    is_mutating: bool,
    obs_differ: Any,
    action: str,
    x: Optional[int],
    y: Optional[int],
    text: Optional[str],
    button: str,
    clicks: int,
    interval: float,
    duration: float,
    image_path: Optional[str],
    confidence: float,
    scroll_amount: int,
    region: Optional[List[int]],
    return_base64: bool,
    app: Optional[str],
    target: Optional[str],
    mode: Optional[str],
    mark_id: Optional[int],
    allow_ungrounded: Optional[bool],
    window_title: Optional[str],
    shapes: Optional[List[Dict[str, Any]]],
    preset: Optional[str],
    start_x: Optional[int],
    start_y: Optional[int],
    end_x: Optional[int],
    end_y: Optional[int],
    x1: Optional[int],
    y1: Optional[int],
    x2: Optional[int],
    y2: Optional[int],
    duration_ms: int,
    coord_space: str,
    steps: Optional[List[Dict[str, Any]]],
    strokes: Optional[List[List[List[int]]]],
    shape: Optional[str],
    radius: int,
    label: Optional[str],
    color: Optional[str],
    clip_to_rect: Optional[List[int]],
    cursor_speed: Optional[str],
    text_color: Optional[str],
    bg_color: Optional[str],
    border_color: Optional[str],
    font_size: Optional[int],
    active_border: Optional[bool],
    key: Optional[str],
    keys: Optional[Any],
    combo: Optional[Any],
    step_ms: int,
    clear_first: bool,
) -> str:
    """Execute a non-window, non-dry-run desktop_automation action and return JSON response."""
    result, verified, post_state = None, False, {}
    out: Optional[Dict[str, Any]] = None
    if action in ("type", "paste", "type_element", "hotkey", "key_press", "keypress", "copy") and (app or window_title):
        focus_err = ensure_target_window_focus(action, app, window_title)
        if focus_err:
            return _err(focus_err, focus_failed=True, unverified_claim_guard=True)
    if action == "batch":
        return json.dumps(handle_batch_action(steps, app, window_title, control_mode))
    if action == "annotate":
        ann_dur = 12.0 if (duration is None or abs(float(duration) - 0.2) < 1e-6) else float(duration)
        return json.dumps(handle_annotate(shape=shape or "circle", x=x, y=y, x2=end_x or x2, y2=end_y or y2, radius=radius, label=label or text or "", color=color or "#00E5FF", coord_space=coord_space, duration_s=ann_dur, target=target))
    if action == "set_overlay_style":
        return json.dumps(handle_set_overlay_style(cursor_speed=cursor_speed, text_color=text_color, bg_color=bg_color, border_color=border_color, font_size=font_size, active_border=active_border))
    if action == "draw_path":
        return json.dumps(handle_draw_path(strokes, coord_space=coord_space, window_title=window_title, app=app, step_ms=step_ms, clip_to_rect=clip_to_rect))
    if action == "key_hold":
        return json.dumps(handle_key_hold(key or text or target or "", duration_ms=duration_ms, window_title=window_title, app=app))
    if action == "elements":
        result, verified, post_state = handle_elements(app)
    elif action in ("click_element", "click_mark", "click_control", "type_element", "click", "double_click", "right_click"):
        pre_snap = capture_action_snapshot(x, y) if action in ("click", "click_mark", "click_control", "double_click") else None
        if action == "click_element":
            out = handle_click_element(target, text, app, control_mode, clicks, button)
        elif action == "click_mark":
            out = handle_click_mark(mark_id, control_mode, clicks, button, app=app, text=text)
        elif action == "click_control":
            out = handle_click_control(target, app, control_mode, clicks, button, mark_id=mark_id, text=text)
        elif action == "type_element":
            out = handle_type_element(target, text, app, control_mode, mark_id=mark_id)
        else:
            out = handle_physical_click(action, x, y, button, clicks, control_mode, allow_ungrounded, coord_space=coord_space, max_dist_px=GROUNDING_MAX_DISTANCE_PX, max_age_s=GROUNDING_MAX_AGE_SECONDS)
        if not out.get("success"):
            return json.dumps(out)
        result, verified, post_state = out["result"], bool(out.get("verified")), out.get("post_state", {})
        if pre_snap is not None:
            post_state["action_diff"] = compute_action_diff(pre_snap, capture_action_snapshot(x, y))
    elif action == "type":
        if not text:
            return _err("Text required for type action")
        if not app and not window_title:
            wait_for_editable_focus()
        _cursor_hint("type")
        if clear_first and not app and not window_title:
            from nexus_tools.browser_cdp import cdp_available_for_foreground, cdp_type
            if cdp_available_for_foreground():
                cdp_res = cdp_type(str(text), target=target, mark_id=mark_id, clear_first=True)
                if cdp_res is not None:
                    return json.dumps(cdp_res)
        out = handle_type_action(text, interval, app, window_title)
        if not out.get("success"):
            return json.dumps(out)
        result, verified, post_state = out["result"], bool(out.get("verified")), out.get("post_state", {})
    elif action == "paste":
        out = handle_paste_action(text, app)
        if not out.get("success"):
            return json.dumps(out)
        result, verified, post_state = out["result"], bool(out.get("verified")), out.get("post_state", {})
    elif action == "copy":
        result = clipboard_copy()
        verified, post_state = True, {"copied_chars": len(result)}
    elif action == "clipboard_read":
        result = clipboard_read()
        verified, post_state = True, {"chars": len(result)}
    elif action == "clipboard_write":
        if text is None:
            return _err("Text required for clipboard_write")
        post_state = clipboard_write(text)
        result, verified = f"Wrote {len(str(text))} chars to clipboard", True
    elif action == "hotkey":
        import nexus_tools.tools.t06_desktop_automation as _da_mod
        hk_text = keys if keys is not None else (combo if combo is not None else (key if key is not None else (text or target)))
        if not hk_text:
            return _err("Key combination required for hotkey (pass text/key/keys/combo='ctrl+c')")
        raw_keys = list(hk_text) if isinstance(hk_text, (list, tuple)) else str(hk_text).split("+")
        norm_keys = [_normalize_key_name(k) for k in raw_keys if str(k).strip()]
        hk_err = _da_mod.check_browser_hotkey_safety("+".join(norm_keys))
        if hk_err:
            return json.dumps(hk_err)
        if sys.platform == "win32":
            try:
                _da_mod._sp.win32_hotkey(norm_keys)
            except UIPIBlockedError as uipi_err:
                return _err(str(uipi_err), uipi_blocked=True, input_dropped=True)
            except Exception:
                pyautogui.hotkey(*norm_keys)
        else:
            pyautogui.hotkey(*norm_keys)
        result, verified, post_state = f"Pressed: {'+'.join(norm_keys)}", True, {"keys": norm_keys}
    elif action in ("key_press", "keypress"):
        import nexus_tools.tools.t06_desktop_automation as _da_mod
        kp_src = key if key is not None else (combo if combo is not None else (keys[0] if isinstance(keys, (list, tuple)) and keys else (keys or text or target)))
        kp = _normalize_key_name(str(kp_src or ""))
        if not kp:
            return _err("Key name required for key_press")
        kp_err = _da_mod.check_browser_hotkey_safety(kp)
        if kp_err:
            return json.dumps(kp_err)
        _da_mod.press_key(kp)
        result, verified, post_state = f"Pressed key: {kp}", True, {"key": kp}
    elif action in ("hold", "release"):
        if not text:
            return _err(f"Key name required for {action} action")
        (hold_key if action == "hold" else release_key)(text)
        result, verified, post_state = f"{'Holding' if action == 'hold' else 'Released'} key: {text}", True, {"key": text, "state": "down" if action == "hold" else "up"}
    elif action == "move":
        import nexus_tools.tools.t06_desktop_automation as _da_mod
        if x is None or y is None or control_mode != "drive":
            return _err("x, y and drive mode required for move action")
        mx, my = _da_mod.resolve_screen_coords(x, y, coord_space=coord_space)
        _cursor_hint("move", mx, my)
        _da_mod.win32_move(mx, my, duration=duration)
        result, verified, post_state = f"Moved to ({mx}, {my})", True, {"x": mx, "y": my}
    elif action == "drag":
        if control_mode != "drive":
            return _err("Drag requires 'drive' mode")
        sx, sy = (start_x if start_x is not None else x1), (start_y if start_y is not None else y1)
        ex, ey = (end_x if end_x is not None else x2), (end_y if end_y is not None else y2)
        if sx is not None and sy is not None and ex is not None and ey is not None:
            sx, sy = resolve_screen_coords(sx, sy, coord_space=coord_space)
            ex, ey = resolve_screen_coords(ex, ey, coord_space=coord_space)
            _cursor_hint("drag", int(sx), int(sy), int(ex), int(ey))
            try:
                _sp.win32_drag(int(sx), int(sy), int(ex), int(ey), button=button, duration_ms=duration_ms or int(float(duration or 0.3) * 1000))
            except UserTakeoverError as ut_err:
                return _err(str(ut_err), user_takeover=True)
            except UIPIBlockedError as uipi_err:
                return _err(str(uipi_err), uipi_blocked=True, input_dropped=True)
            except Exception:
                pyautogui.moveTo(int(sx), int(sy), duration=0.05)
                pyautogui.dragTo(int(ex), int(ey), duration=max(0.15, float(duration or 0.3)), button=button)
            result, verified, post_state = f"Dragged from ({sx}, {sy}) to ({ex}, {ey})", True, {"start_x": sx, "start_y": sy, "end_x": ex, "end_y": ey}
        elif x is not None and y is not None:
            pyautogui.drag(x, y, duration=duration, button=button)
            result, verified, post_state = f"Dragged by ({x}, {y})", True, {"dx": x, "dy": y}
        else:
            return _err("start_x/start_y/end_x/end_y (or x/y) required for drag action")
    elif action == "scroll":
        import nexus_tools.tools.t06_desktop_automation as _da_mod
        _cursor_hint("scroll", *(_da_mod.resolve_screen_coords(x, y, coord_space=coord_space) if (x is not None and y is not None) else (0, 0)), direction=("up" if int(scroll_amount or 0) > 0 else "down"))
        out = _da_mod.handle_scroll_action(scroll_amount, x, y, coord_space=coord_space)
        result, verified, post_state = out["result"], bool(out.get("verified")), out.get("post_state", {})
    elif action == "wait":
        secs = max(0.1, min(float(duration or 2.0), 30.0))
        time.sleep(secs)
        result, verified = f"Waited {secs:.1f}s", True
    elif action == "screenshot":
        result, post_state = take_screenshot(region=region, return_base64=return_base64)
        verified = True
    elif action == "locate":
        if not image_path:
            return _err("image_path required for locate action")
        result = locate_on_screen(image_path, confidence=confidence)
        verified, post_state = True, {"found": result is not None}
    elif action == "position":
        pos = pyautogui.position()
        result, verified, post_state = {"x": pos.x, "y": pos.y}, True, {"x": pos.x, "y": pos.y}
    elif action in ("canvas_annotate", "canvas_mode", "canvas_clear"):
        from nexus_ui.canvas_overlay import get_canvas_overlay
        canvas = get_canvas_overlay()
        res = canvas.annotate(shapes or []) if action == "canvas_annotate" else (canvas.set_mode((mode or target or "click_through").strip().lower(), preset=preset) if action == "canvas_mode" else canvas.clear())  # type: ignore[arg-type]
        return json.dumps({"success": bool(res.get("success")), "result": res, "error": res.get("error"), "verified": bool(res.get("success")) if action == "canvas_mode" else True, "post_state": res})
    else:
        return _err(f"Unknown action: '{action}'.")

    if is_mutating and guard_check_abort():
        guard_disarm()
        return json.dumps({"success": False, "result": result, "error": "Halted by user double-Escape kill switch", "aborted": True, "verified": verified, "post_state": post_state})
    if obs_differ is not None:
        try:
            post_state["ui_diff"] = obs_differ.diff("desktop_automation", _sp.list_foreground_controls(max_items=80, include_text=True).get("controls", []))
        except Exception:
            pass
    return build_da_response(result, verified, post_state, action, control_mode, is_mutating, int((time.perf_counter() - start_time) * 1000), out=out)
