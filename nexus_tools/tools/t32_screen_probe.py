"""
NEXUS AI v4.0 — Tool 32: Screen Probe (Windows UI Automation)
Inspects the active window and interactive controls without screenshots.
"""

import json


def screen_probe(
    action: str = "foreground",
    max_items: int = 60,
    image_path: str = "",
    with_words: bool = False,
) -> str:
    """
    Inspect the active foreground window, interactive UI controls, or run local Windows OCR.

    Args:
        action: "foreground" (window title/process), "controls" (interactive UIA elements),
                or "ocr" (local zero-cost Windows OCR text + optional word boxes).
        max_items: Maximum number of UI controls to return (default 60).
        image_path: Optional image path for "ocr" (captures desktop screen if omitted).
        with_words: Include per-word bounding boxes for "ocr".

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_tools.screen_probe import (
            get_foreground_window,
            list_foreground_controls,
            ocr_screen_image,
        )

        act = (action or "foreground").strip().lower()
        if act == "foreground":
            res = get_foreground_window()
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "controls":
            res = list_foreground_controls(max_items=max_items)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "ocr":
            res = ocr_screen_image(image_path=image_path, with_words=with_words)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
