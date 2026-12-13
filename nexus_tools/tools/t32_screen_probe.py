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
    query: str = "",
    include_text: bool = False,
    target_provider: str = "ollama",
) -> str:
    """
    See the screen: inspect active window, UI controls with click coordinates, or Windows OCR text.

    Args:
        action: "see" / "snapshot" (full screen view: active window + UI controls w/ coords + OCR text),
                "foreground" (active window title/process),
                "controls" (interactive UIA elements with cx/cy coordinates),
                "ocr" (local Windows OCR text + optional word boxes),
                "find_text" (locate visible text on screen and return cx/cy click coordinates),
                or "privacy_check" (evaluate Vision Privacy Gate before cloud image egress).
        max_items: Maximum number of UI controls to return (default 60).
        image_path: Optional image path for "ocr" / "find_text" (captures desktop screen if omitted).
        with_words: Include per-word bounding boxes for "ocr" / "see".
        query: Text to search on screen for "find_text" action.
        include_text: Include readable UIA Text elements in "controls" action.
        target_provider: Destination inference engine ("ollama" local by default; enforces Vision Privacy Gate for cloud).

    Returns:
        JSON string with keys: success, result, error.
    """
    try:
        from nexus_tools.screen_probe import (
            check_vision_egress,
            find_text_on_screen,
            get_foreground_window,
            list_foreground_controls,
            ocr_screen_image,
            see_screen,
        )

        act = (action or "foreground").strip().lower()
        if act == "privacy_check":
            gate = check_vision_egress(target_provider=target_provider, has_image_payload=True)
            return json.dumps({"success": gate["allowed"], "result": gate, "error": gate.get("reason")})
        if act in ("see", "snapshot", "screen"):
            res = see_screen(
                max_items=max_items,
                include_ocr=True,
                with_words=with_words,
                include_text=True,
                target_provider=target_provider,
            )
            ok = not res.get("blocked")
            return json.dumps({"success": ok, "result": res, "error": res.get("error")})
        if act == "foreground":
            res = get_foreground_window()
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "controls":
            res = list_foreground_controls(max_items=max_items, include_text=include_text)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "ocr":
            res = ocr_screen_image(image_path=image_path, with_words=with_words)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        if act == "find_text":
            res = find_text_on_screen(query=query, image_path=image_path)
            ok = "error" not in res
            return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
