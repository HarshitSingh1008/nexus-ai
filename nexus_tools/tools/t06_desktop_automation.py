"""
NEXUS AI v4.0 — Tool 06: Desktop automation via PyAutoGUI & UIA.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Controls mouse and keyboard for desktop GUI automation: click, type,
screenshot, drag, scroll, and locate images on screen.
Supports cursor-free UIA automation (background mode) and grounded actions.
"""

import json
import logging
import time
from typing import Optional, List, Dict, Any

logger = logging.getLogger("nexus.tool.desktop_automation")

# ─── Constants ────────────────────────────────────────────────────────────────
UI_AUTOMATION_LOCK: Any = None  # Will be set to asyncio.Lock() at runtime

# Grounding constants
GROUNDING_MAX_DISTANCE_PX = 32
GROUNDING_MAX_AGE_SECONDS = 30.0


def _get_desktop_control_mode() -> str:
    """Get the current desktop control mode from runtime spec."""
    try:
        from nexus_config.runtime_spec import load_runtime_spec
        spec = load_runtime_spec()
        return spec.agents.desktop_control_mode
    except Exception:
        return "background"  # Default


def _verify_foreground_window(expected_hwnd: Optional[int] = None, expected_title: Optional[str] = None) -> Dict[str, Any]:
    """Verify foreground window matches expected state."""
    from nexus_tools.screen_probe import get_foreground_window
    fg = get_foreground_window()
    if "error" in fg:
        return {"verified": False, "error": fg["error"]}
    
    verified = True
    details = {}
    if expected_hwnd and fg.get("hwnd") != expected_hwnd:
        verified = False
        details["hwnd_mismatch"] = {"expected": expected_hwnd, "actual": fg.get("hwnd")}
    if expected_title and expected_title.lower() not in (fg.get("title", "").lower()):
        verified = False
        details["title_mismatch"] = {"expected": expected_title, "actual": fg.get("title")}
    
    return {"verified": verified, "foreground": fg, "details": details}


def _verify_uia_focus_or_value(target_name: str, app: str = "", expected_value: Optional[str] = None) -> Dict[str, Any]:
    """Verify UIA focus or value changed after action."""
    from nexus_tools.screen_probe import uia_find_control
    ctrl = uia_find_control(target_name, app=app, max_items=60)
    if not ctrl:
        return {"verified": False, "error": "Control not found after action"}
    
    verified = True
    details = {}
    # Check if control has focus (simplified - check if it's the focused element)
    # For value verification
    if expected_value is not None:
        actual_value = ctrl.get("value", "")
        if expected_value not in actual_value:
            verified = False
            details["value_mismatch"] = {"expected": expected_value, "actual": actual_value}
    
    return {"verified": verified, "control": ctrl, "details": details}


def desktop_automation(
    action: str,
    x: Optional[int] = None,
    y: Optional[int] = None,
    text: Optional[str] = None,
    button: str = "left",
    clicks: int = 1,
    interval: float = 0.02,
    duration: float = 0.2,
    image_path: Optional[str] = None,
    confidence: float = 0.8,
    scroll_amount: int = -1,
    region: Optional[List[int]] = None,
    return_base64: bool = False,
    app: Optional[str] = None,
    target: Optional[str] = None,
    mode: Optional[str] = None,           # Override: "dry_run" | "background" | "drive"
    mark_id: Optional[int] = None,        # For click_mark action
    allow_ungrounded: Optional[bool] = None,  # None = auto in drive mode; False = strict grounding
    window_title: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    shapes: Optional[List[Dict[str, Any]]] = None,
    preset: Optional[str] = None,
    start_x: Optional[int] = None,
    start_y: Optional[int] = None,
    end_x: Optional[int] = None,
    end_y: Optional[int] = None,
    x1: Optional[int] = None,
    y1: Optional[int] = None,
    x2: Optional[int] = None,
    y2: Optional[int] = None,
    duration_ms: int = 300,
) -> str:
    """
    Control mouse and keyboard for desktop GUI automation and Windows UIA controls.
    
    Use this tool when: The user needs to click on screen elements (by coordinates or visible name),
    type or paste text, inspect desktop app UI elements, wait for an app/AI response,
    take screenshots with OCR, drag items, scroll, or press hotkeys.
    
    Control Modes (via config or per-call `mode` param):
      - dry_run: Resolve target/coords, emit ui_pointer highlight, return planned action, NO mutation.
      - background: Strictly cursor-free COM UIA (InvokePattern/ValuePattern/SelectionItemPattern) + keyboard.
      - drive (default): Allows full Win32 mouse/drag/keyboard/UIA execution.
    
    Grounding Lock:
      Raw (x,y) click/double_click/right_click reject ungrounded coords only when allow_ungrounded=False
      or in non-drive mode without a cached UIA/SoM/OCR box.
    
    Args:
        action: One of: "click", "double_click", "right_click", "click_element",
                "type", "type_element", "elements", "paste", "copy", "clipboard_read",
                "clipboard_write", "key_press", "hotkey", "move", "mouse_move",
                "drag", "mouse_drag", "drag_drop", "scroll", "screenshot", "locate",
                "position", "keypress", "hold", "release", "wait", "click_mark",
                "click_control", "list_windows", "focus", "minimize", "maximize",
                "restore", "resize", "snap_left", "snap_right", "close", "exists".
        x: X coordinate for mouse actions.
        y: Y coordinate for mouse actions.
        text: Text to type/paste, visible element name (for click_element), key name, or hotkey combo.
        app: Optional app name (e.g. 'Calculator', 'Edge', 'File Explorer') for UIA actions.
        target: Visible field/element name for click_element or type_element.
        button: Mouse button: "left", "right", "middle".
        clicks: Number of clicks (for "click" action).
        interval: Seconds between keystrokes/clicks.
        duration: Seconds for mouse movement animation or "wait" action duration (0.1-30s).
        image_path: Path to image file for "locate" action.
        confidence: Confidence threshold for image recognition (0.0-1.0).
        scroll_amount: Number of scroll clicks (negative = down, positive = up).
        region: [x, y, width, height] for region-specific operations.
        return_base64: Include raw base64 PNG in "screenshot" result (default False; uses OCR + file path).
        mode: Override control mode for this call ("dry_run", "background", "drive").
        mark_id: Set-of-Mark element ID for click_mark action.
        allow_ungrounded: Allow raw coordinate clicks without grounding (default False).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result data.
          - error (str or null): Error message if failed.
          - verified (bool): Post-action verification result (for mutating actions).
          - post_state (dict): Verified state after action (for mutating actions).
          - dry_run (bool): True if dry_run mode was used.
          - planned (dict): Planned action details (dry_run mode only).
    
    Examples:
        >>> desktop_automation("click", x=500, y=300)
        >>> desktop_automation("type", text="Hello, world!")
        >>> desktop_automation("paste", text="Multi-line\nanswer")
        >>> desktop_automation("screenshot")
        >>> desktop_automation("hotkey", text="ctrl+c")
        >>> desktop_automation("wait", duration=5.0)
        >>> desktop_automation("click_mark", mark_id=3)
        >>> desktop_automation("click_control", target="Submit", app="Calculator")
    """
    start_time = time.perf_counter()

    # Normalize action before window_actions check
    action = (action or "").strip().lower()
    _action_aliases = {
        "mouse_move": "move",
        "mouse_drag": "drag",
        "drag_drop": "drag",
        "focus_window": "focus",
        "close_window": "close",
        "minimize_window": "minimize",
        "maximize_window": "maximize",
        "restore_window": "restore",
        "move_window": "move",
        "resize_window": "resize",
        "type_into_element": "type_element",
        "press": "key_press",
    }
    if action == "scroll_down":
        action = "scroll"
        scroll_amount = -abs(int(scroll_amount or 5))
    elif action == "scroll_up":
        action = "scroll"
        scroll_amount = abs(int(scroll_amount or 5))
    action = _action_aliases.get(action, action)

    window_actions = {
        "list": "list",
        "focus": "focus",
        "minimize": "minimize",
        "maximize": "maximize",
        "restore": "restore",
        "move": "move",
        "resize": "resize",
        "close": "close",
        "exists": "exists",
        "list_windows": "list",
        "snap_left": "snap_left",
        "snap_right": "snap_right",
        "window_exists": "exists",
    }
    resolved_title = window_title or target or app or text
    is_window_move = action == "move" and bool(resolved_title)
    if (action in window_actions and action != "move") or is_window_move:
        try:
            from nexus_tools.tools.t10_window_manager import window_manager
            return window_manager(
                window_actions[action],
                window_title=resolved_title,
                x=x,
                y=y,
                width=width,
                height=height,
            )
        except Exception as exc:
            return json.dumps({"success": False, "result": None, "error": str(exc)})

    # Resolve control mode
    control_mode = (mode or _get_desktop_control_mode() or "drive").lower()
    if control_mode not in ("dry_run", "background", "drive"):
        control_mode = "drive"
    if mode is None and control_mode == "background" and action in ("drag", "move", "click", "double_click", "right_click"):
        control_mode = "drive"
    
    try:
        import sys
        import pyautogui
        from nexus_tools.screen_probe import (
            UIPIBlockedError,
            win32_click_at,
            win32_drag,
            win32_hotkey,
            win32_type_unicode,
        )
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
        
        result = None
        verified = False
        post_state = {}
        dry_run = (control_mode == "dry_run")
        planned = None
        
        # Import automation guard
        from nexus_tools.automation_guard import (
            guard_arm, guard_disarm, guard_begin_action, guard_end_action,
            guard_check_abort, guard_check_yield
        )

        if guard_check_abort():
            return json.dumps({
                "success": False,
                "aborted": True,
                "verified": False,
                "post_state": {},
                "error": "Automation halted by Double-Escape kill switch",
            })
        
        # Arm guard for mutating actions
        is_mutating = action in ("click", "double_click", "right_click", "click_element", "click_mark", 
                                "click_control", "type", "type_element", "paste", "hotkey", "drag", 
                                "scroll", "keypress", "hold", "release")
        if is_mutating and not dry_run:
            guard_arm()

        observation_differ = None
        ui_before = None
        if is_mutating and not dry_run:
            try:
                from nexus_tools.observation_diff import ObservationDiffer
                from nexus_tools.screen_probe import list_foreground_controls
                observation_differ = ObservationDiffer()
                ui_before = list_foreground_controls(max_items=80, include_text=True).get("controls", [])
                observation_differ.diff("desktop_automation", ui_before)
            except Exception:
                observation_differ = None
        
        try:
            # ─── Dry-run mode: resolve and highlight only ─────────────────────────
            if dry_run:
                if action in ("click", "double_click", "right_click"):
                    if x is not None and y is not None:
                        # Emit ui_pointer highlight via HUD
                        from nexus_overlay.core_integration import get_overlay_integration
                        integration = get_overlay_integration()
                        if hasattr(integration, "_ws_server") and integration._ws_server:
                            integration._ws_server.send_ui_pointer(x, y, label=f"dry_run:{action}", duration_ms=3000)
                        planned = {"action": action, "x": x, "y": y, "button": button, "clicks": clicks}
                        result = f"Dry-run: would {action} at ({x}, {y})"
                    else:
                        return json.dumps({"success": False, "result": None, "error": "x and y required for dry-run click", "dry_run": True})
                
                elif action in ("click_element", "click_mark", "click_control"):
                    # Resolve target
                    if action == "click_mark":
                        if mark_id is None:
                            return json.dumps({"success": False, "result": None, "error": "mark_id required for click_mark", "dry_run": True})
                        from nexus_tools.screen_probe import find_mark_by_id
                        ctrl = find_mark_by_id(mark_id)
                    elif action == "click_control":
                        if not target:
                            return json.dumps({"success": False, "result": None, "error": "target required for click_control", "dry_run": True})
                        from nexus_tools.screen_probe import uia_find_control
                        ctrl = uia_find_control(target, app=app or "", max_items=60)
                    else:  # click_element
                        from nexus_tools.screen_probe import find_control_by_name
                        elem_name = (target or text or "").strip()
                        if not elem_name:
                            return json.dumps({"success": False, "result": None, "error": "target or text element name required", "dry_run": True})
                        ctrl = find_control_by_name(elem_name, app=app or "")
                    
                    if ctrl and "cx" in ctrl and "cy" in ctrl:
                        from nexus_overlay.core_integration import get_overlay_integration
                        integration = get_overlay_integration()
                        if hasattr(integration, "_ws_server") and integration._ws_server:
                            integration._ws_server.send_ui_pointer(ctrl["cx"], ctrl["cy"], label=f"dry_run:{action}:{ctrl.get('name','')}", duration_ms=3000)
                        planned = {"action": action, "mark_id": mark_id, "target": target, "app": app, "resolved": {"cx": ctrl["cx"], "cy": ctrl["cy"], "name": ctrl.get("name")}}
                        result = f"Dry-run: would click '{ctrl.get('name', target)}' at ({ctrl['cx']}, {ctrl['cy']})"
                    else:
                        return json.dumps({"success": False, "result": None, "error": f"Could not resolve target for {action}", "dry_run": True})
                
                elif action in ("type", "type_element", "paste"):
                    planned = {"action": action, "text_length": len(text or ""), "target": target, "app": app}
                    result = f"Dry-run: would {action} {len(text or '')} chars"
                
                else:
                    planned = {"action": action}
                    result = f"Dry-run: would execute {action}"
                
                return json.dumps({
                    "success": True, "result": result, "error": None,
                    "dry_run": True, "planned": planned,
                    "verified": False, "post_state": {}
                })
            
            # ─── Background/Drive mode: actual execution ──────────────────────────
            
            if action == "elements":
                from nexus_tools.screen_probe import find_window_by_app, focus_window_handle, list_foreground_controls
                if app:
                    hwnd = find_window_by_app(app)
                    if hwnd:
                        focus_window_handle(hwnd)
                ctrls = list_foreground_controls(max_items=80, include_text=True)
                result = ctrls.get("controls", [])
                verified = True
                post_state = {"controls_count": len(result)}
            
            elif action == "click_element":
                from nexus_tools.screen_probe import find_control_by_name
                elem_name = (target or text or "").strip()
                if not elem_name:
                    return json.dumps({"success": False, "result": None, "error": "target or text element name required"})
                ctrl = find_control_by_name(elem_name, app=app or "")
                if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                    return json.dumps({
                        "success": False, "result": None,
                        "error": f"Control '{elem_name}' not found in {app or 'active window'}. Try desktop_automation('elements') or screen_probe('see').",
                    })
                cx, cy = ctrl["cx"], ctrl["cy"]
                
                if control_mode == "drive":
                    from nexus_tools.automation_guard import get_cursor_pos
                    orig_x, orig_y = get_cursor_pos() or (cx, cy)
                    guard_begin_action(orig_x, orig_y)
                    try:
                        win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                        if guard_check_yield(orig_x, orig_y):
                            return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                    finally:
                        guard_end_action()
                else:
                    # Background mode: use UIA InvokePattern via uia_invoke_control
                    from nexus_tools.screen_probe import uia_invoke_control
                    uia_result = uia_invoke_control(elem_name, app=app or "")
                    if not uia_result.get("success"):
                        return json.dumps({
                            "success": False,
                            "verified": False,
                            "post_state": {},
                            "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                        })
                
                result = f"Clicked UI element '{ctrl.get('name', elem_name)}' at ({cx}, {cy})"
                fg_verify = _verify_foreground_window()
                uia_verify = _verify_uia_focus_or_value(elem_name, app=app or "")
                verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
                post_state = {**fg_verify, **uia_verify}
            
            elif action == "click_mark":
                if mark_id is None:
                    return json.dumps({"success": False, "result": None, "error": "mark_id required for click_mark"})
                from nexus_tools.screen_probe import find_mark_by_id
                ctrl = find_mark_by_id(mark_id)
                if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                    return json.dumps({"success": False, "result": None, "error": f"Mark #{mark_id} not found or invalid. Call screen_probe(action='set_of_mark') first."})
                cx, cy = ctrl["cx"], ctrl["cy"]
                
                if control_mode == "drive":
                    from nexus_tools.automation_guard import get_cursor_pos
                    orig_x, orig_y = get_cursor_pos() or (cx, cy)
                    guard_begin_action(orig_x, orig_y)
                    try:
                        win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                        if guard_check_yield(orig_x, orig_y):
                            return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                    finally:
                        guard_end_action()
                else:
                    # Background mode: try UIA invoke first
                    from nexus_tools.screen_probe import uia_invoke_control
                    uia_result = uia_invoke_control(ctrl.get("name", ""), app=app or "")
                    if not uia_result.get("success"):
                        return json.dumps({
                            "success": False,
                            "verified": False,
                            "post_state": {},
                            "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                        })
                    if text:
                        from nexus_tools.screen_probe import uia_set_value
                        set_result = uia_set_value(ctrl.get("name", ""), str(text), app=app or "")
                        if not set_result.get("success"):
                            return json.dumps({
                                "success": False,
                                "verified": False,
                                "post_state": {},
                                "error": "Could not type text after focusing/invoking click mark",
                            })
                
                result = f"Clicked mark #{mark_id} '{ctrl.get('name', '')}' at ({cx}, {cy})"
                fg_verify = _verify_foreground_window()
                uia_verify = _verify_uia_focus_or_value(ctrl.get("name", ""), app=app or "")
                verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
                post_state = {**fg_verify, **uia_verify}
            
            elif action == "click_control":
                if not target:
                    return json.dumps({"success": False, "result": None, "error": "target required for click_control"})
                from nexus_tools.screen_probe import uia_find_control, uia_invoke_control
                ctrl = uia_find_control(target, app=app or "", max_items=60)
                if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                    return json.dumps({"success": False, "result": None, "error": f"Control '{target}' not found in {app or 'active window'}. Call screen_probe(action='set_of_mark') first."})
                cx, cy = ctrl["cx"], ctrl["cy"]
                
                if control_mode == "drive":
                    from nexus_tools.automation_guard import get_cursor_pos
                    orig_x, orig_y = get_cursor_pos() or (cx, cy)
                    guard_begin_action(orig_x, orig_y)
                    try:
                        win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                        if guard_check_yield(orig_x, orig_y):
                            return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                    finally:
                        guard_end_action()
                else:
                    uia_result = uia_invoke_control(target, app=app or "")
                    if not uia_result.get("success"):
                        return json.dumps({
                            "success": False,
                            "verified": False,
                            "post_state": {},
                            "error": "Background cursor-free UIA invoke failed; this action requires mode='drive'",
                        })
                
                result = f"Clicked control '{target}' at ({cx}, {cy})"
                fg_verify = _verify_foreground_window()
                uia_verify = _verify_uia_focus_or_value(target, app=app or "")
                verified = bool(fg_verify.get("verified") and uia_verify.get("verified"))
                post_state = {**fg_verify, **uia_verify}
            
            elif action in ("click", "double_click", "right_click"):
                # Grounding lock: enforced when allow_ungrounded is explicitly False,
                # or in non-drive mode unless allow_ungrounded is True.
                strict_grounding = (allow_ungrounded is False) or (
                    control_mode != "drive" and allow_ungrounded is not True
                )
                if x is not None and y is not None and strict_grounding:
                    from nexus_tools.screen_probe import find_grounded_target
                    grounded = find_grounded_target(x, y, GROUNDING_MAX_DISTANCE_PX, GROUNDING_MAX_AGE_SECONDS)
                    if not grounded:
                        return json.dumps({
                            "success": False, "result": None, "verified": False, "post_state": {},
                            "error": f"Ungrounded click at ({x}, {y}) rejected. Call screen_probe(action='set_of_mark') to ground, or use click_control/click_mark, or set allow_ungrounded=true.",
                            "hint": "Use click_mark(mark_id) or click_control(target) for grounded actions."
                        })
                
                if control_mode == "drive":
                    if x is not None and y is not None:
                        from nexus_tools.automation_guard import get_cursor_pos
                        orig_x, orig_y = get_cursor_pos() or (x, y)
                        guard_begin_action(orig_x, orig_y)
                        try:
                            if action == "click":
                                win32_click_at(x, y, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                            elif action == "double_click":
                                win32_click_at(x, y, double=True, right=False, restore_cursor=True)
                            else:
                                win32_click_at(x, y, double=False, right=True, restore_cursor=True)
                            if guard_check_yield(orig_x, orig_y):
                                return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                        finally:
                            guard_end_action()
                        result = f"{action.replace('_', ' ').title()} at ({x}, {y})"
                    else:
                        # Current position
                        import ctypes
                        pt = ctypes.wintypes.POINT()
                        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
                        cx, cy = pt.x, pt.y
                        guard_begin_action(cx, cy)
                        try:
                            if action == "click":
                                win32_click_at(cx, cy, double=(clicks > 1), right=(button == "right"), restore_cursor=True)
                            elif action == "double_click":
                                win32_click_at(cx, cy, double=True, right=False, restore_cursor=True)
                            else:
                                win32_click_at(cx, cy, double=False, right=True, restore_cursor=True)
                            if guard_check_yield(cx, cy):
                                return json.dumps({"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}})
                        finally:
                            guard_end_action()
                        result = f"{action.replace('_', ' ').title()} at current position ({cx}, {cy})"
                else:
                    # Background mode: reject physical clicks
                    return json.dumps({
                        "success": False, "result": None, "verified": False, "post_state": {},
                        "error": f"Physical {action} requires 'drive' mode. Use click_control/click_mark for cursor-free UIA, or set mode='drive'."
                    })
                
                fg_verify = _verify_foreground_window()
                verified = bool(fg_verify.get("verified"))
                post_state = fg_verify
            
            elif action == "type_element":
                from nexus_tools.screen_probe import (
                    find_control_by_name,
                    is_sensitive_element,
                    uia_set_value,
                )
                if text is None:
                    return json.dumps({"success": False, "result": None, "error": "text required for type_element"})
                field_name = (target or "").strip()
                if field_name:
                    import re as _re
                    if _re.search(r"pass(word|code)|\bpin\b|otp|cvv|card number", field_name, _re.I):
                        return json.dumps({"success": False, "result": None, "error": "Refused: cannot type into password/PIN/OTP/card fields."})
                    ctrl = find_control_by_name(field_name, app=app or "")
                    if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                        return json.dumps({"success": False, "result": None, "error": f"Field '{field_name}' not found"})
                    if is_sensitive_element(ctrl):
                        return json.dumps({"success": False, "result": None, "error": "Refused: target UIA element is marked sensitive/password."})
                    
                    # Background mode: try UIA ValuePattern first
                    if control_mode == "background":
                        uia_result = uia_set_value(field_name, str(text), app=app or "")
                        if uia_result.get("success"):
                            result = f"Set value via UIA on '{field_name}'"
                            post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
                            verified = bool(post_state.get("verified"))
                        else:
                            return json.dumps({
                                "success": False,
                                "verified": False,
                                "post_state": {},
                                "error": "Background cursor-free UIA set_value failed; this action requires mode='drive'",
                            })
                    else:
                        # Drive mode: click + type
                        win32_click_at(ctrl["cx"], ctrl["cy"])
                        win32_type_unicode(str(text))
                        result = f"Typed {len(str(text))} chars into '{field_name}'"
                        post_state = _verify_uia_focus_or_value(field_name, app=app or "", expected_value=str(text))
                        verified = bool(post_state.get("verified"))
                else:
                    win32_type_unicode(str(text))
                    result = f"Typed {len(str(text))} chars into focused field"
                    verified = True
                    post_state = {}
            
            elif action == "type":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Text required for type action"})
                # Use clipboard paste for multiline, unicode, or longer text
                needs_paste = any(c in text for c in ("\n", "\r", "\t")) or any(ord(c) > 127 for c in text) or len(text) > 60
                if needs_paste:
                    try:
                        import ctypes
                        import sys
                        import pyperclip

                        prev_clip = None
                        has_text_clip = False
                        try:
                            if sys.platform == "win32":
                                has_text_clip = bool(ctypes.windll.user32.IsClipboardFormatAvailable(13))
                            else:
                                has_text_clip = True
                            if has_text_clip:
                                prev_clip = pyperclip.paste()
                        except Exception:
                            prev_clip = None
                            has_text_clip = False
                        # Snapshot clipboard for undo
                        from nexus_brain.action_policy import journal_snapshot_clipboard
                        if prev_clip:
                            journal_snapshot_clipboard(prev_clip)
                        pyperclip.copy(text)
                        time.sleep(0.05)
                        pyautogui.hotkey("ctrl", "v")
                        time.sleep(0.18)
                        if has_text_clip and prev_clip is not None:
                            try:
                                pyperclip.copy(prev_clip)
                            except Exception:
                                pass
                        result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
                    except Exception:
                        pyautogui.write(text, interval=min(interval, 0.02))
                        result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
                else:
                    try:
                        win32_type_unicode(str(text))
                    except UIPIBlockedError as uipi_err:
                        return json.dumps({
                            "success": False,
                            "result": None,
                            "error": str(uipi_err),
                            "uipi_blocked": True,
                            "input_dropped": True,
                            "verified": False,
                            "post_state": {},
                        })
                    except Exception:
                        pyautogui.write(text, interval=min(interval, 0.02))
                    result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
                verified = True
                post_state = {"chars_typed": len(text)}
            
            elif action == "paste":
                if text is None:
                    return json.dumps({"success": False, "result": None, "error": "Text required for paste action"})
                import pyperclip
                # Snapshot clipboard for undo
                from nexus_brain.action_policy import journal_snapshot_clipboard
                try:
                    prev_clip = pyperclip.paste()
                    if prev_clip:
                        journal_snapshot_clipboard(prev_clip)
                except Exception:
                    pass
                pyperclip.copy(text)
                time.sleep(0.05)
                pyautogui.hotkey("ctrl", "v")
                result = f"Pasted {len(text)} chars via clipboard"
                verified = True
                post_state = {"chars_pasted": len(text)}
            
            elif action == "wait":
                secs = max(0.1, min(float(duration or 2.0), 30.0))
                time.sleep(secs)
                result = f"Waited {secs:.1f}s"
                verified = True
                post_state = {}
            
            elif action == "hotkey":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key combination required for hotkey (e.g., 'ctrl+c')" })
                if isinstance(text, (list, tuple)):
                    keys = [str(k).strip().lower() for k in text if str(k).strip()]
                else:
                    keys = [k.strip().lower() for k in str(text).split("+") if k.strip()]
                if sys.platform == "win32":
                    try:
                        win32_hotkey(keys)
                    except UIPIBlockedError as uipi_err:
                        return json.dumps({"success": False, "result": None, "error": str(uipi_err), "uipi_blocked": True, "input_dropped": True})
                    except Exception:
                        pyautogui.hotkey(*keys)
                else:
                    pyautogui.hotkey(*keys)
                result = f"Pressed: {'+'.join(keys)}"
                verified = True
                post_state = {"keys": keys}

            elif action == "key_press":
                key = (text or target or "").strip().lower()
                if not key:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for key_press"})
                pyautogui.press(key)
                result = f"Pressed key: {key}"
                verified = True
                post_state = {"key": key}

            elif action == "copy":
                import ctypes
                import sys
                import pyperclip
                pyautogui.hotkey("ctrl", "c")
                time.sleep(0.15)
                copied_text = ""
                try:
                    if sys.platform != "win32" or ctypes.windll.user32.IsClipboardFormatAvailable(13):
                        copied_text = pyperclip.paste() or ""
                except Exception:
                    copied_text = ""
                result = copied_text
                verified = True
                post_state = {"copied_chars": len(copied_text)}

            elif action == "clipboard_read":
                import ctypes
                import sys
                import pyperclip
                clip_text = ""
                try:
                    if sys.platform != "win32" or ctypes.windll.user32.IsClipboardFormatAvailable(13):
                        clip_text = pyperclip.paste() or ""
                except Exception:
                    clip_text = ""
                result = clip_text
                verified = True
                post_state = {"chars": len(clip_text)}

            elif action == "clipboard_write":
                import pyperclip
                if text is None:
                    return json.dumps({"success": False, "result": None, "error": "Text required for clipboard_write"})
                pyperclip.copy(str(text))
                result = f"Wrote {len(str(text))} chars to clipboard"
                verified = True
                post_state = {"chars": len(str(text))}
            
            elif action == "move":
                if x is None or y is None:
                    return json.dumps({"success": False, "result": None, "error": "x and y required for move action"})
                if control_mode == "drive":
                    pyautogui.moveTo(x, y, duration=duration)
                    result = f"Moved to ({x}, {y})"
                else:
                    # Background mode: no cursor movement
                    return json.dumps({"success": False, "result": None, "error": "Mouse move requires 'drive' mode"})
                verified = True
                post_state = {"x": x, "y": y}
            
            elif action == "drag":
                sx = start_x if start_x is not None else x1
                sy = start_y if start_y is not None else y1
                ex = end_x if end_x is not None else x2
                ey = end_y if end_y is not None else y2
                if control_mode != "drive":
                    return json.dumps({"success": False, "result": None, "error": "Drag requires 'drive' mode"})
                if sx is not None and sy is not None and ex is not None and ey is not None:
                    try:
                        win32_drag(
                            int(sx), int(sy), int(ex), int(ey),
                            button=button,
                            duration_ms=duration_ms or int(float(duration or 0.3) * 1000),
                        )
                    except UIPIBlockedError as uipi_err:
                        return json.dumps({"success": False, "result": None, "error": str(uipi_err), "uipi_blocked": True, "input_dropped": True})
                    except Exception:
                        pyautogui.moveTo(int(sx), int(sy), duration=0.05)
                        pyautogui.dragTo(int(ex), int(ey), duration=max(0.15, float(duration or 0.3)), button=button)
                    result = f"Dragged from ({sx}, {sy}) to ({ex}, {ey})"
                    verified = True
                    post_state = {"start_x": sx, "start_y": sy, "end_x": ex, "end_y": ey}
                elif x is not None and y is not None:
                    pyautogui.drag(x, y, duration=duration, button=button)
                    result = f"Dragged by ({x}, {y})"
                    verified = True
                    post_state = {"dx": x, "dy": y}
                else:
                    return json.dumps({"success": False, "result": None, "error": "start_x/start_y/end_x/end_y (or x/y) required for drag action"})
            
            elif action == "scroll":
                if x is not None and y is not None:
                    pyautogui.moveTo(int(x), int(y), duration=0.05)
                amt = int(scroll_amount or -3)
                if sys.platform == "win32" and 0 < abs(amt) <= 20:
                    amt = amt * 120
                pyautogui.scroll(amt)
                result = f"Scrolled {amt} at ({x}, {y})" if (x is not None and y is not None) else f"Scrolled {amt}"
                verified = True
                post_state = {"scroll_amount": amt, "x": x, "y": y}
            
            elif action == "screenshot":
                if region:
                    screenshot = pyautogui.screenshot(region=tuple(region))
                else:
                    screenshot = pyautogui.screenshot()
                from nexus_config.settings import APP_ROOT
                temp_dir = APP_ROOT / "temp"
                temp_dir.mkdir(parents=True, exist_ok=True)
                out_path = temp_dir / f"screenshot_{int(time.time() * 1000)}.png"
                screenshot.save(str(out_path), format="PNG")
                ocr_text = ""
                try:
                    from nexus_tools.screen_probe import ocr_screen_image
                    ocr_res = ocr_screen_image(image_path=str(out_path))
                    ocr_text = (ocr_res.get("text") or "")[:3000]
                except Exception:
                    pass
                payload: Dict[str, Any] = {
                    "path": str(out_path),
                    "width": screenshot.width,
                    "height": screenshot.height,
                    "ocr_text": ocr_text,
                }
                if return_base64:
                    import base64
                    import io
                    buf = io.BytesIO()
                    screenshot.save(buf, format="PNG")
                    payload["base64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
                result = payload
                verified = True
                post_state = {"path": str(out_path), "width": screenshot.width, "height": screenshot.height}
            
            elif action == "locate":
                if not image_path:
                    return json.dumps({"success": False, "result": None, "error": "image_path required for locate action"})
                try:
                    location = pyautogui.locateOnScreen(image_path, confidence=confidence)
                    if location:
                        result = {
                            "x": location.left, "y": location.top,
                            "width": location.width, "height": location.height,
                            "center_x": location.left + location.width // 2,
                            "center_y": location.top + location.height // 2,
                        }
                    else:
                        result = None
                except pyautogui.ImageNotFoundException:
                    result = None
                verified = True
                post_state = {"found": result is not None}
            
            elif action == "position":
                pos = pyautogui.position()
                result = {"x": pos.x, "y": pos.y}
                verified = True
                post_state = {"x": pos.x, "y": pos.y}
            
            elif action == "keypress":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for keypress action"})
                pyautogui.press(text)
                result = f"Pressed key: {text}"
                verified = True
                post_state = {"key": text}
            
            elif action == "hold":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for hold action"})
                pyautogui.keyDown(text)
                result = f"Holding key: {text}"
                verified = True
                post_state = {"key": text, "state": "down"}
            
            elif action == "release":
                if not text:
                    return json.dumps({"success": False, "result": None, "error": "Key name required for release action"})
                pyautogui.keyUp(text)
                result = f"Released key: {text}"
                verified = True
                post_state = {"key": text, "state": "up"}

            elif action == "canvas_annotate":
                from nexus_ui.canvas_overlay import get_canvas_overlay
                res = get_canvas_overlay().annotate(shapes or [])
                return json.dumps({
                    "success": bool(res.get("success")),
                    "result": res,
                    "error": res.get("error"),
                    "verified": True,
                    "post_state": res,
                })

            elif action == "canvas_mode":
                from nexus_ui.canvas_overlay import get_canvas_overlay
                canvas_m = (mode or target or "click_through").strip().lower()
                res = get_canvas_overlay().set_mode(canvas_m, preset=preset)  # type: ignore[arg-type]
                return json.dumps({
                    "success": bool(res.get("success")),
                    "result": res,
                    "error": res.get("error"),
                    "verified": bool(res.get("success")),
                    "post_state": res,
                })

            elif action == "canvas_clear":
                from nexus_ui.canvas_overlay import get_canvas_overlay
                res = get_canvas_overlay().clear()
                return json.dumps({
                    "success": bool(res.get("success")),
                    "result": res,
                    "error": res.get("error"),
                    "verified": True,
                    "post_state": res,
                })

            else:
                return json.dumps({
                    "success": False, "result": None, "verified": False, "post_state": {},
                    "error": f"Unknown action: '{action}'. Valid: click, double_click, right_click, click_element, click_mark, click_control, type, type_element, elements, paste, hotkey, move, drag, scroll, screenshot, locate, position, keypress, hold, release, wait"
                })
            
            # Check for abort after action
            if is_mutating and guard_check_abort():
                guard_disarm()
                return json.dumps({
                    "success": False, "result": result, "error": "Halted by user double-Escape kill switch",
                    "aborted": True, "verified": verified, "post_state": post_state
                })
            
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            if observation_differ is not None:
                try:
                    from nexus_tools.screen_probe import list_foreground_controls
                    ui_after = list_foreground_controls(max_items=80, include_text=True).get("controls", [])
                    post_state["ui_diff"] = observation_differ.diff("desktop_automation", ui_after)
                except Exception:
                    pass
            
            return json.dumps({
                "success": True, "result": result, "error": None,
                "verified": verified, "post_state": post_state,
                "duration_ms": duration_ms,
                "control_mode": control_mode
            })
        
        finally:
            if is_mutating and not dry_run:
                guard_disarm()
    
    except ImportError:
        return json.dumps({
            "success": False, "result": None, "verified": False, "post_state": {},
            "error": "PyAutoGUI not installed. Install with: pip install pyautogui"
        })
    except Exception as e:
        logger.error(f"desktop_automation error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None, "verified": False, "post_state": {},
            "error": f"{type(e).__name__}: {e}"
        })