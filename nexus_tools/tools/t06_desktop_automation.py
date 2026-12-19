"""NEXUS AI v4.0 — Tool 06: Desktop automation thin dispatcher via win_driver & UIA."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import logging
import sys
import time
from typing import Any, Dict, List, Optional

from nexus_tools import screen_probe as _sp
from nexus_tools.automation_guard import (
    get_cursor_pos,
    guard_arm,
    guard_begin_action,
    guard_check_abort,
    guard_check_yield,
    guard_disarm,
    guard_end_action,
)
from nexus_tools.win_driver import (
    UIPIBlockedError,
    clipboard_copy,
    clipboard_paste,
    clipboard_read,
    clipboard_write,
    hold_key,
    press_key,
    release_key,
    win32_move,
    win32_scroll,
)
from nexus_tools.win_driver.uia_actions import (
    _verify_foreground_window,
    handle_click_control,
    handle_click_element,
    handle_click_mark,
    handle_dry_run,
    handle_elements,
    handle_type_element,
)
from nexus_tools.win_driver.vision import locate_on_screen, take_screenshot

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
    "scroll", "keypress", "key_press", "hold", "release",
}


def _get_desktop_control_mode() -> str:
    try:
        from nexus_config.runtime_spec import load_runtime_spec

        return load_runtime_spec().agents.desktop_control_mode
    except Exception:
        return "drive"


def _err(msg: str, **extra: Any) -> str:
    return json.dumps({"success": False, "result": None, "error": msg, "verified": False, "post_state": {}, **extra})


def _handle_click(action: str, x: Optional[int], y: Optional[int], button: str, clicks: int, control_mode: str, allow_ungrounded: Optional[bool]) -> Dict[str, Any]:
    strict_grounding = (allow_ungrounded is False) or (control_mode != "drive" and allow_ungrounded is not True)
    if x is not None and y is not None and strict_grounding:
        if not _sp.find_grounded_target(x, y, GROUNDING_MAX_DISTANCE_PX, GROUNDING_MAX_AGE_SECONDS):
            return {"success": False, "result": None, "verified": False, "post_state": {}, "error": f"Ungrounded click at ({x}, {y}) rejected. Call screen_probe(action='set_of_mark') to ground, or use click_control/click_mark, or set allow_ungrounded=true.", "hint": "Use click_mark(mark_id) or click_control(target) for grounded actions."}
    if control_mode != "drive":
        return {"success": False, "result": None, "verified": False, "post_state": {}, "error": f"Physical {action} requires 'drive' mode."}
    if x is not None and y is not None:
        cx, cy = int(x), int(y)
        orig_x, orig_y = get_cursor_pos() or (cx, cy)
        label = f"{action.replace('_', ' ').title()} at ({cx}, {cy})"
    else:
        pt = ctypes.wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        cx, cy = pt.x, pt.y
        orig_x, orig_y = cx, cy
        label = f"{action.replace('_', ' ').title()} at current position ({cx}, {cy})"
    guard_begin_action(orig_x, orig_y)
    try:
        _sp.win32_click_at(cx, cy, double=(action == "double_click" or clicks > 1), right=(action == "right_click" or button == "right"), restore_cursor=True)
        if guard_check_yield(orig_x, orig_y):
            return {"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}}
    finally:
        guard_end_action()
    fg_verify = _verify_foreground_window()
    return {"success": True, "result": label, "verified": bool(fg_verify.get("verified")), "post_state": fg_verify}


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
    x2: Optional[int] = None, y2: Optional[int] = None, duration_ms: int = 300,
) -> str:
    """Control mouse, keyboard, clipboard, windows, and UIA controls on Windows."""
    start_time = time.perf_counter()
    action = (action or "").strip().lower()
    if action == "scroll_down":
        action, scroll_amount = "scroll", -abs(int(scroll_amount or 5))
    elif action == "scroll_up":
        action, scroll_amount = "scroll", abs(int(scroll_amount or 5))
    else:
        action = _ACTION_ALIASES.get(action, action)

    if action in _WINDOW_ACTIONS or (action == "move" and window_title):
        from nexus_tools.tools.t10_window_manager import window_manager

        wm_action = _WINDOW_ACTIONS.get(action, "move")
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
            result: Any = None
            verified = False
            post_state: Dict[str, Any] = {}

            if action in ("type", "paste", "hotkey", "key_press", "keypress", "copy") and (app or window_title):
                target_label = str(app or window_title)
                target_hwnd = None
                if app:
                    target_hwnd = _sp.find_window_by_app(str(app))
                if not target_hwnd and window_title:
                    from nexus_tools.tools.t10_window_manager import _find_window

                    win_obj = _find_window(str(window_title))
                    target_hwnd = getattr(win_obj, "_hWnd", None) if win_obj is not None else None
                    if not target_hwnd:
                        target_hwnd = _sp.find_window_by_app(str(window_title))
                if not target_hwnd:
                    return _err(f"Could not focus target app '{target_label}' before {action}")
                focused_ok = _sp.focus_window_handle(int(target_hwnd))
                time.sleep(0.12)
                fg_now = _verify_foreground_window()
                fg_hwnd = fg_now.get("hwnd")
                if not focused_ok and fg_hwnd != int(target_hwnd):
                    return _err(f"Could not focus target app '{target_label}' before {action}")
                if fg_hwnd is not None and int(fg_hwnd) != int(target_hwnd):
                    return _err(f"Could not focus target app '{target_label}' before {action}")

            if action == "elements":
                result, verified, post_state = handle_elements(app)
            elif action in ("click_element", "click_mark", "click_control", "type_element", "click", "double_click", "right_click"):
                if action == "click_element":
                    out = handle_click_element(target, text, app, control_mode, clicks, button)
                elif action == "click_mark":
                    out = handle_click_mark(mark_id, control_mode, clicks, button, app=app, text=text)
                elif action == "click_control":
                    out = handle_click_control(target, app, control_mode, clicks, button)
                elif action == "type_element":
                    out = handle_type_element(target, text, app, control_mode)
                else:
                    out = _handle_click(action, x, y, button, clicks, control_mode, allow_ungrounded)
                if not out.get("success"):
                    return json.dumps(out)
                result, verified, post_state = out["result"], bool(out.get("verified")), out.get("post_state", {})
            elif action == "type":
                if not text:
                    return _err("Text required for type action")
                if any(c in text for c in ("\n", "\r", "\t")) or any(ord(c) > 127 for c in text) or len(text) > 60:
                    clipboard_paste(text, restore_previous=True, snapshot_undo=True)
                    result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
                else:
                    try:
                        _sp.win32_type_unicode(str(text))
                    except UIPIBlockedError as uipi_err:
                        return _err(str(uipi_err), uipi_blocked=True, input_dropped=True)
                    except Exception:
                        pyautogui.write(text, interval=min(interval, 0.02))
                    result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
                verified, post_state = True, {
                    "chars_typed": len(text),
                    "foreground_title": str(_verify_foreground_window().get("title") or ""),
                }
            elif action == "paste":
                if text is None:
                    return _err("Text required for paste action")
                post_state = clipboard_paste(text, restore_previous=False, snapshot_undo=True)
                post_state["foreground_title"] = str(_verify_foreground_window().get("title") or "")
                result, verified = f"Pasted {len(text)} chars via clipboard", True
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
                if not text:
                    return _err("Key combination required for hotkey (e.g., 'ctrl+c')")
                keys = [str(k).strip().lower() for k in text if str(k).strip()] if isinstance(text, (list, tuple)) else [k.strip().lower() for k in str(text).split("+") if k.strip()]
                if sys.platform == "win32":
                    try:
                        _sp.win32_hotkey(keys)
                    except UIPIBlockedError as uipi_err:
                        return _err(str(uipi_err), uipi_blocked=True, input_dropped=True)
                    except Exception:
                        pyautogui.hotkey(*keys)
                else:
                    pyautogui.hotkey(*keys)
                result, verified, post_state = f"Pressed: {'+'.join(keys)}", True, {"keys": keys}
            elif action in ("key_press", "keypress"):
                key = (text or target or "").strip().lower()
                if not key:
                    return _err("Key name required for key_press")
                press_key(key)
                result, verified, post_state = f"Pressed key: {key}", True, {"key": key}
            elif action in ("hold", "release"):
                if not text:
                    return _err(f"Key name required for {action} action")
                (hold_key if action == "hold" else release_key)(text)
                result, verified, post_state = f"{'Holding' if action == 'hold' else 'Released'} key: {text}", True, {"key": text, "state": "down" if action == "hold" else "up"}
            elif action == "move":
                if x is None or y is None:
                    return _err("x and y required for move action")
                if control_mode != "drive":
                    return _err("Mouse move requires 'drive' mode")
                win32_move(x, y, duration=duration)
                result, verified, post_state = f"Moved to ({x}, {y})", True, {"x": x, "y": y}
            elif action == "drag":
                if control_mode != "drive":
                    return _err("Drag requires 'drive' mode")
                sx = start_x if start_x is not None else x1
                sy = start_y if start_y is not None else y1
                ex = end_x if end_x is not None else x2
                ey = end_y if end_y is not None else y2
                if sx is not None and sy is not None and ex is not None and ey is not None:
                    try:
                        _sp.win32_drag(int(sx), int(sy), int(ex), int(ey), button=button, duration_ms=duration_ms or int(float(duration or 0.3) * 1000))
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
                amt = win32_scroll(scroll_amount, x=x, y=y)
                result = f"Scrolled {amt} at ({x}, {y})" if (x is not None and y is not None) else f"Scrolled {amt}"
                verified, post_state = True, {"scroll_amount": amt, "x": x, "y": y}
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
            return json.dumps({"success": True, "result": result, "error": None, "verified": verified, "post_state": post_state, "duration_ms": int((time.perf_counter() - start_time) * 1000), "control_mode": control_mode})
        finally:
            if is_mutating:
                guard_disarm()
    except ImportError:
        return _err("PyAutoGUI not installed. Install with: pip install pyautogui")
    except Exception as e:
        logger.error("desktop_automation error: %s", e, exc_info=True)
        return _err(f"{type(e).__name__}: {e}")
