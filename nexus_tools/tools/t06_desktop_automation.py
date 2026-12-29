"""NEXUS AI v4.0 — Tool 06: Desktop automation thin dispatcher via win_driver & UIA."""

from __future__ import annotations

import json
import logging
import sys
import time
from typing import Any, Dict, List, Optional

from nexus_tools import screen_probe as _sp
from nexus_tools.automation_guard import guard_arm, guard_check_abort, guard_check_yield, guard_disarm  # noqa: F401
from nexus_tools.win_driver import UIPIBlockedError, clipboard_copy, clipboard_read, clipboard_write, hold_key, press_key, release_key, resolve_screen_coords, win32_move
from nexus_tools.win_driver.errors import UserTakeoverError, check_target_uipi_elevated
from nexus_tools.win_driver.action_verifier import capture_action_snapshot, compute_action_diff, wait_for_editable_focus
from nexus_tools.win_driver.creative_actions import cursor_hint as _cursor_hint, handle_annotate, handle_batch_action, handle_draw_path, handle_key_hold, handle_physical_click, handle_set_overlay_style
from nexus_tools.win_driver.uia_actions import _verify_foreground_window, build_da_response, check_browser_hotkey_safety, dispatch_window_action, ensure_target_window_focus, handle_click_control, handle_click_element, handle_click_mark, handle_dry_run, handle_elements, handle_paste_action, handle_scroll_action, handle_type_action, handle_type_element
from nexus_tools.win_driver.vision import locate_on_screen, take_screenshot

__all__ = ["desktop_automation", "_verify_foreground_window"]

logger = logging.getLogger("nexus.tool.desktop_automation")
GROUNDING_MAX_DISTANCE_PX = 32
GROUNDING_MAX_AGE_SECONDS = 30.0

_ACTION_ALIASES = {
    "mouse_move": "move", "mouse_drag": "drag", "drag_drop": "drag",
    "focus_window": "focus", "close_window": "close", "minimize_window": "minimize",
    "maximize_window": "maximize", "restore_window": "restore",
    "resize_window": "resize", "type_into_element": "type_element", "press": "key_press",
    "click_at": "click", "left_click": "click", "tap": "click",
    "double_click_at": "double_click", "right_click_at": "right_click",
    "type_text": "type", "write": "type", "send_keys": "hotkey", "press_key": "key_press",
}
_WINDOW_ACTIONS = {
    "list": "list", "list_windows": "list", "focus": "focus", "minimize": "minimize",
    "maximize": "maximize", "restore": "restore", "move_window": "move", "resize": "resize",
    "snap_left": "snap_left", "snap_right": "snap_right", "close": "close",
    "exists": "exists", "window_exists": "exists",
}
_UIA_DIFF_ACTIONS = {"click_element", "click_mark", "click_control", "type_element"}
_MUTATING_ACTIONS = {
    "click", "double_click", "right_click", "click_element", "click_mark",
    "click_control", "type", "type_element", "paste", "hotkey", "drag",
    "scroll", "keypress", "key_press", "hold", "release", "draw_path", "key_hold", "batch",
}


def _get_desktop_control_mode() -> str:
    try:
        from nexus_config.runtime_spec import load_runtime_spec
        return load_runtime_spec().agents.desktop_control_mode
    except Exception:
        return "drive"

def _normalize_key_name(k: str) -> str:
    s = str(k or "").strip().lower()
    return {
        "return": "enter", "escape": "esc", "pgdn": "pagedown", "page_down": "pagedown",
        "pgup": "pageup", "page_up": "pageup", "spacebar": "space",
    }.get(s, s)

def _err(msg: str, **extra: Any) -> str:
    return json.dumps({"success": False, "result": None, "error": msg, "verified": False, "post_state": {}, **extra})


def desktop_automation(
    action: str, x: Optional[int] = None, y: Optional[int] = None, text: Optional[str] = None,
    button: str = "left", clicks: int = 1, interval: float = 0.02, duration: float = 0.2,
    image_path: Optional[str] = None, confidence: float = 0.8, scroll_amount: int = -1,
    region: Optional[List[int]] = None, return_base64: bool = False, app: Optional[str] = None,
    target: Optional[str] = None, mode: Optional[str] = None, mark_id: Optional[int] = None,
    allow_ungrounded: Optional[bool] = None, window_title: Optional[str] = None,
    width: Optional[int] = None, height: Optional[int] = None, shapes: Optional[List[Dict[str, Any]]] = None,
    preset: Optional[str] = None, start_x: Optional[int] = None, start_y: Optional[int] = None,
    end_x: Optional[int] = None, end_y: Optional[int] = None, x1: Optional[int] = None, y1: Optional[int] = None,
    x2: Optional[int] = None, y2: Optional[int] = None, duration_ms: int = 300, coord_space: str = "pixels",
    steps: Optional[List[Dict[str, Any]]] = None, strokes: Optional[List[List[List[int]]]] = None,
    shape: Optional[str] = None, radius: int = 32, label: Optional[str] = None, color: Optional[str] = None,
    clip_to_rect: Optional[List[int]] = None, cursor_speed: Optional[str] = None,
    text_color: Optional[str] = None, bg_color: Optional[str] = None, border_color: Optional[str] = None,
    font_size: Optional[int] = None, active_border: Optional[bool] = None, key: Optional[str] = None,
    keys: Optional[Any] = None, combo: Optional[Any] = None,
    step_ms: int = 5, clear_first: bool = False,
) -> str:
    """Control mouse, keyboard, clipboard, windows, and UIA controls on Windows.

    For action='annotate': pass shape ('circle'/'box'/'arrow'/'callout'/'clear'), target (visible element text/badge) or (x, y), color, and label.
    For action='type' or 'type_element': pass clear_first=True to replace existing text cleanly.
    """
    start_time = time.perf_counter()
    action = (action or "").strip().lower()
    if action == "scroll_down":
        action, scroll_amount = "scroll", -abs(int(scroll_amount if scroll_amount not in (None, -1, 0) else 6))
    elif action == "scroll_up":
        action, scroll_amount = "scroll", abs(int(scroll_amount if scroll_amount not in (None, -1, 0) else 6))
    else:
        action = _ACTION_ALIASES.get(action, action)

    if action in _WINDOW_ACTIONS or (action == "move" and window_title):
        wm_action = _WINDOW_ACTIONS.get(action, "move")
        return dispatch_window_action(wm_action, window_title, target, app, text, x, y, width, height)

    control_mode = (mode or _get_desktop_control_mode() or "drive").lower()
    if control_mode not in ("dry_run", "background", "drive"):
        control_mode = "drive"
    if mode is None and control_mode == "background" and action in ("drag", "move", "click", "double_click", "right_click"):
        control_mode = "drive"

    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0.1
        if guard_check_abort():
            return _err("Automation halted by Double-Escape kill switch", aborted=True)
        if control_mode == "dry_run":
            return json.dumps(handle_dry_run(action, x, y, text, button, clicks, app, target, mark_id))

        is_mutating = action in _MUTATING_ACTIONS
        if is_mutating:
            from nexus_tools.security_guard import check_anticheat_guard
            ac_err = check_anticheat_guard(app=app, window_title=window_title)
            if ac_err:
                return json.dumps(ac_err)
            if action in ("click", "double_click", "right_click", "drag", "type", "paste", "hotkey", "key_press", "keypress", "draw_path", "key_hold"):
                uipi_err = check_target_uipi_elevated()
                if uipi_err:
                    return json.dumps(uipi_err)
            guard_arm()
        obs_differ = None
        if action in _UIA_DIFF_ACTIONS:
            try:
                from nexus_tools.observation_diff import ObservationDiffer

                obs_differ = ObservationDiffer()
                obs_differ.diff("desktop_automation", _sp.list_foreground_controls(max_items=80, include_text=True).get("controls", []))
            except Exception:
                obs_differ = None

        try:
            result, verified, post_state = None, False, {}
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
                hk_text = keys if keys is not None else (combo if combo is not None else (key if key is not None else (text or target)))
                if not hk_text:
                    return _err("Key combination required for hotkey (pass text/key/keys/combo='ctrl+c')")
                raw_keys = list(hk_text) if isinstance(hk_text, (list, tuple)) else str(hk_text).split("+")
                norm_keys = [_normalize_key_name(k) for k in raw_keys if str(k).strip()]
                hk_err = check_browser_hotkey_safety("+".join(norm_keys))
                if hk_err:
                    return json.dumps(hk_err)
                if sys.platform == "win32":
                    try:
                        _sp.win32_hotkey(norm_keys)
                    except UIPIBlockedError as uipi_err:
                        return _err(str(uipi_err), uipi_blocked=True, input_dropped=True)
                    except Exception:
                        pyautogui.hotkey(*norm_keys)
                else:
                    pyautogui.hotkey(*norm_keys)
                result, verified, post_state = f"Pressed: {'+'.join(norm_keys)}", True, {"keys": norm_keys}
            elif action in ("key_press", "keypress"):
                kp_src = key if key is not None else (combo if combo is not None else (keys[0] if isinstance(keys, (list, tuple)) and keys else (keys or text or target)))
                kp = _normalize_key_name(str(kp_src or ""))
                if not kp:
                    return _err("Key name required for key_press")
                kp_err = check_browser_hotkey_safety(kp)
                if kp_err:
                    return json.dumps(kp_err)
                press_key(kp)
                result, verified, post_state = f"Pressed key: {kp}", True, {"key": kp}
            elif action in ("hold", "release"):
                if not text:
                    return _err(f"Key name required for {action} action")
                (hold_key if action == "hold" else release_key)(text)
                result, verified, post_state = f"{'Holding' if action == 'hold' else 'Released'} key: {text}", True, {"key": text, "state": "down" if action == "hold" else "up"}
            elif action == "move":
                if x is None or y is None or control_mode != "drive":
                    return _err("x, y and drive mode required for move action")
                mx, my = resolve_screen_coords(x, y, coord_space=coord_space)
                _cursor_hint("move", mx, my)
                win32_move(mx, my, duration=duration)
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
                _cursor_hint("scroll", *(resolve_screen_coords(x, y, coord_space=coord_space) if (x is not None and y is not None) else (0, 0)), direction=("up" if int(scroll_amount or 0) > 0 else "down"))
                out = handle_scroll_action(scroll_amount, x, y, coord_space=coord_space)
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
            return build_da_response(result, verified, post_state, action, control_mode, is_mutating, int((time.perf_counter() - start_time) * 1000), out=locals().get("out") if isinstance(locals().get("out"), dict) else None)
        finally:
            if is_mutating:
                guard_disarm()
    except ImportError:
        return _err("PyAutoGUI not installed. Install with: pip install pyautogui")
    except Exception as e:
        logger.error("desktop_automation error: %s", e, exc_info=True)
        return _err(f"{type(e).__name__}: {e}")
