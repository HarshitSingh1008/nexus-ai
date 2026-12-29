"""NEXUS AI v4.0 — Tool 06: Desktop automation thin dispatcher via win_driver & UIA."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional

from nexus_tools import screen_probe as _sp
from nexus_tools.automation_guard import guard_arm, guard_check_abort, guard_check_yield, guard_disarm  # noqa: F401
from nexus_tools.win_driver.desktop_dispatch import (
    GROUNDING_MAX_AGE_SECONDS,  # noqa: F401
    GROUNDING_MAX_DISTANCE_PX,  # noqa: F401
    _err,
    _normalize_key_name,  # noqa: F401
    dispatch_desktop_action,
)
from nexus_tools.win_driver import press_key, resolve_screen_coords, win32_move  # noqa: F401
from nexus_tools.win_driver.errors import check_target_uipi_elevated
from nexus_tools.win_driver.uia_actions import _verify_foreground_window, check_browser_hotkey_safety, dispatch_window_action, handle_dry_run, handle_scroll_action  # noqa: F401

__all__ = ["desktop_automation", "_verify_foreground_window"]

logger = logging.getLogger("nexus.tool.desktop_automation")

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
            return dispatch_desktop_action(
                pyautogui=pyautogui, start_time=start_time, control_mode=control_mode,
                is_mutating=is_mutating, obs_differ=obs_differ, action=action, x=x, y=y, text=text,
                button=button, clicks=clicks, interval=interval, duration=duration,
                image_path=image_path, confidence=confidence, scroll_amount=scroll_amount,
                region=region, return_base64=return_base64, app=app, target=target, mode=mode,
                mark_id=mark_id, allow_ungrounded=allow_ungrounded, window_title=window_title,
                shapes=shapes, preset=preset, start_x=start_x, start_y=start_y, end_x=end_x,
                end_y=end_y, x1=x1, y1=y1, x2=x2, y2=y2, duration_ms=duration_ms,
                coord_space=coord_space, steps=steps, strokes=strokes, shape=shape, radius=radius,
                label=label, color=color, clip_to_rect=clip_to_rect, cursor_speed=cursor_speed,
                text_color=text_color, bg_color=bg_color, border_color=border_color,
                font_size=font_size, active_border=active_border, key=key, keys=keys, combo=combo,
                step_ms=step_ms, clear_first=clear_first,
            )
        finally:
            if is_mutating:
                guard_disarm()
    except ImportError:
        return _err("PyAutoGUI not installed. Install with: pip install pyautogui")
    except Exception as e:
        logger.error("desktop_automation error: %s", e, exc_info=True)
        return _err(f"{type(e).__name__}: {e}")
