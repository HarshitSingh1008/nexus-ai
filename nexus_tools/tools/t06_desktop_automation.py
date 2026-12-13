"""
NEXUS AI v4.0 — Tool 06: Desktop automation via PyAutoGUI.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Controls mouse and keyboard for desktop GUI automation: click, type,
screenshot, drag, scroll, and locate images on screen.
"""

import json
import logging
import time
from typing import Optional, List, Dict, Any
from langchain_core.tools import tool

logger = logging.getLogger("nexus.tool.desktop_automation")

# ─── Constants ────────────────────────────────────────────────────────────────
UI_AUTOMATION_LOCK: Any = None  # Will be set to asyncio.Lock() at runtime


@tool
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
) -> str:
    """
    Control mouse and keyboard for desktop GUI automation and Windows UIA controls.
    
    Use this tool when: The user needs to click on screen elements (by coordinates or visible name),
    type or paste text, inspect desktop app UI elements, wait for an app/AI response,
    take screenshots with OCR, drag items, scroll, or press hotkeys.
    
    Args:
        action: One of: "click", "double_click", "right_click", "click_element",
                "type", "type_element", "elements", "paste", "hotkey",
                "move", "drag", "scroll", "screenshot", "locate", "position",
                "keypress", "hold", "release", "wait"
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
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result data.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> desktop_automation("click", x=500, y=300)
        >>> desktop_automation("type", text="Hello, world!")
        >>> desktop_automation("paste", text="Multi-line\nanswer")
        >>> desktop_automation("screenshot")
        >>> desktop_automation("hotkey", text="ctrl+c")
        >>> desktop_automation("wait", duration=5.0)
    """
    time.perf_counter()
    
    try:
        import pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1
        
        result = None
        
        if action == "elements":
            from nexus_tools.screen_probe import find_window_by_app, focus_window_handle, list_foreground_controls

            if app:
                hwnd = find_window_by_app(app)
                if hwnd:
                    focus_window_handle(hwnd)
            ctrls = list_foreground_controls(max_items=80, include_text=True)
            result = ctrls.get("controls", [])

        elif action == "click_element":
            from nexus_tools.screen_probe import find_control_by_name, win32_click_at

            elem_name = (target or text or "").strip()
            if not elem_name:
                return json.dumps({"success": False, "result": None, "error": "target or text element name required"})
            ctrl = find_control_by_name(elem_name, app=app or "")
            if not ctrl or "cx" not in ctrl or "cy" not in ctrl:
                return json.dumps({
                    "success": False, "result": None,
                    "error": f"Control '{elem_name}' not found in {app or 'active window'}. Try desktop_automation('elements') or screen_probe('see').",
                })
            win32_click_at(ctrl["cx"], ctrl["cy"], double=(clicks > 1), right=(button == "right"))
            result = f"Clicked UI element '{ctrl.get('name', elem_name)}' at ({ctrl['cx']}, {ctrl['cy']})"

        elif action == "type_element":
            from nexus_tools.screen_probe import (
                find_control_by_name,
                is_sensitive_element,
                win32_click_at,
                win32_type_unicode,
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
                win32_click_at(ctrl["cx"], ctrl["cy"])
            win32_type_unicode(str(text))
            result = f"Typed {len(str(text))} chars into '{field_name or app or 'focused field'}'"

        elif action == "click":
            if x is not None and y is not None:
                pyautogui.click(x=x, y=y, button=button, clicks=clicks, interval=interval, duration=duration)
            else:
                pyautogui.click(button=button, clicks=clicks, interval=interval)
            result = f"Clicked {button} at ({x}, {y})" if x is not None else f"Clicked {button} at current position"
        
        elif action == "double_click":
            if x is not None and y is not None:
                pyautogui.doubleClick(x=x, y=y, interval=interval, duration=duration)
            else:
                pyautogui.doubleClick(interval=interval)
            result = f"Double-clicked at ({x}, {y})" if x is not None else "Double-clicked at current position"
        
        elif action == "right_click":
            if x is not None and y is not None:
                pyautogui.rightClick(x=x, y=y, duration=duration)
            else:
                pyautogui.rightClick()
            result = f"Right-clicked at ({x}, {y})" if x is not None else "Right-clicked at current position"
        
        elif action == "type":
            if not text:
                return json.dumps({"success": False, "result": None, "error": "Text required for type action"})
            # Use clipboard paste for multiline, unicode, or longer text so formatting is preserved and instant
            needs_paste = any(c in text for c in ("\n", "\r", "\t")) or any(ord(c) > 127 for c in text) or len(text) > 60
            if needs_paste:
                try:
                    import pyperclip
                    prev_clip = None
                    try:
                        prev_clip = pyperclip.paste()
                    except Exception:
                        pass
                    pyperclip.copy(text)
                    time.sleep(0.05)
                    pyautogui.hotkey("ctrl", "v")
                    time.sleep(0.05)
                    if prev_clip is not None:
                        try:
                            pyperclip.copy(prev_clip)
                        except Exception:
                            pass
                    result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
                except Exception:
                    pyautogui.write(text, interval=min(interval, 0.02))
                    result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
            else:
                pyautogui.write(text, interval=min(interval, 0.02))
                result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"

        elif action == "paste":
            if text is None:
                return json.dumps({"success": False, "result": None, "error": "Text required for paste action"})
            import pyperclip
            pyperclip.copy(text)
            time.sleep(0.05)
            pyautogui.hotkey("ctrl", "v")
            result = f"Pasted {len(text)} chars via clipboard"

        elif action == "wait":
            secs = max(0.1, min(float(duration or 2.0), 30.0))
            time.sleep(secs)
            result = f"Waited {secs:.1f}s"
        
        elif action == "hotkey":
            if not text:
                return json.dumps({"success": False, "result": None, "error": "Key combination required for hotkey (e.g., 'ctrl+c')"})
            keys = text.lower().split("+")
            pyautogui.hotkey(*keys)
            result = f"Pressed: {text}"
        
        elif action == "move":
            if x is None or y is None:
                return json.dumps({"success": False, "result": None, "error": "x and y required for move action"})
            pyautogui.moveTo(x, y, duration=duration)
            result = f"Moved to ({x}, {y})"
        
        elif action == "drag":
            if x is None or y is None:
                return json.dumps({"success": False, "result": None, "error": "x and y required for drag action"})
            pyautogui.drag(x, y, duration=duration, button=button)
            result = f"Dragged by ({x}, {y})"
        
        elif action == "scroll":
            pyautogui.scroll(scroll_amount)
            result = f"Scrolled {scroll_amount} clicks"
        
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
        
        elif action == "position":
            pos = pyautogui.position()
            result = {"x": pos.x, "y": pos.y}
        
        elif action == "keypress":
            if not text:
                return json.dumps({"success": False, "result": None, "error": "Key name required for keypress action"})
            pyautogui.press(text)
            result = f"Pressed key: {text}"
        
        elif action == "hold":
            if not text:
                return json.dumps({"success": False, "result": None, "error": "Key name required for hold action"})
            pyautogui.keyDown(text)
            result = f"Holding key: {text}"
        
        elif action == "release":
            if not text:
                return json.dumps({"success": False, "result": None, "error": "Key name required for release action"})
            pyautogui.keyUp(text)
            result = f"Released key: {text}"
        
        else:
            return json.dumps({
                "success": False, "result": None,
                "error": f"Unknown action: '{action}'. Valid: click, double_click, right_click, click_element, type, type_element, elements, paste, hotkey, move, drag, scroll, screenshot, locate, position, keypress, hold, release, wait"
            })
        
        return json.dumps({"success": True, "result": result, "error": None})
    
    except ImportError:
        return json.dumps({
            "success": False, "result": None,
            "error": "PyAutoGUI not installed. Install with: pip install pyautogui"
        })
    except Exception as e:
        logger.error(f"desktop_automation error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}"
        })