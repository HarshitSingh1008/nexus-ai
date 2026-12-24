"""
NEXUS AI v4.0 — Tool 32: Screen Probe (Windows UI Automation)
Inspects the active window and interactive controls without screenshots.
Upgrade #4: Set-of-Mark, grounding, Live video push.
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
    max_elements: int = 40,
    target: str = "",
    hint_x: int | None = None,
    hint_y: int | None = None,
) -> str:
    """
    See the screen: inspect active window, UI controls with click coordinates, or Windows OCR text.

    Args:
        action: "see" / "snapshot" (full screen view: active window + UI controls w/ coords + OCR text),
                "foreground" (active window title/process),
                "controls" (interactive UIA elements with cx/cy coordinates),
                "ocr" (local Windows OCR text + optional word boxes),
                "find_text" (locate visible text on screen and return cx/cy click coordinates),
                "privacy_check" (evaluate Vision Privacy Gate before cloud image egress),
                "set_of_mark" (build Set-of-Mark: numbered interactive elements for grounding).
        max_items: Maximum number of UI controls to return (default 60).
        image_path: Optional image path for "ocr" / "find_text" (captures desktop screen if omitted).
        with_words: Include per-word bounding boxes for "ocr" / "see".
        query: Text to search on screen for "find_text" action.
        include_text: Include readable UIA Text elements in "controls" action.
        target_provider: Destination inference engine ("ollama" local by default; enforces Vision Privacy Gate for cloud).
        max_elements: Maximum elements for "set_of_mark" (default 40).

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
            build_set_of_mark,
            push_som_to_live_session,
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
        if act in ("ocr", "read_text"):
            from nexus_tools.security_guard import tag_untrusted_payload

            res = None
            if act == "read_text" or (not image_path and not with_words):
                try:
                    from nexus_tools.browser_cdp import cdp_read_text

                    res = cdp_read_text(query=query)
                except Exception:
                    res = None
            if res is None:
                res = ocr_screen_image(image_path=image_path, with_words=with_words)
            ok = "error" not in res
            payload = {"success": ok, "result": res if ok else None, "error": res.get("error")}
            if ok and isinstance(res, dict):
                payload = tag_untrusted_payload(payload, str(res.get("text") or ""), f"screen_probe:{act}")
            return json.dumps(payload)
        if act in ("find_text", "query", "search", "find"):
            if (query or "").strip():
                res = find_text_on_screen(query=query, image_path=image_path)
                ok = "error" not in res
                return json.dumps({"success": ok, "result": res if ok else None, "error": res.get("error")})
            res = see_screen(
                max_items=max_items,
                include_ocr=True,
                with_words=with_words,
                include_text=True,
                target_provider=target_provider,
            )
            ok = not res.get("blocked")
            return json.dumps({"success": ok, "result": res, "error": res.get("error")})
        if act == "set_of_mark":
            res = build_set_of_mark(max_elements=max_elements)
            if "error" in res:
                return json.dumps({"success": False, "result": None, "error": res["error"]})
            
            # Push annotated JPEG to active Live session if available
            elements = res.get("elements", [])
            push_som_to_live_session(elements)
            compact_marks = [
                {"mark_id": e["id"], "role": e.get("control_type", ""), "name": e.get("name", "")}
                for e in elements
            ]
            return json.dumps({
                "success": True,
                "result": {
                    "elements": compact_marks,
                    "count": res.get("count", 0),
                    "timestamp": res.get("timestamp"),
                    "foreground_hwnd": res.get("foreground_hwnd"),
                },
                "error": None,
            })
        if act == "zoom_ground":
            from nexus_brain.precision_grounder import zoom_ground

            res = zoom_ground(target=target or query, hint_x=hint_x, hint_y=hint_y)
            return json.dumps({"success": bool(res.get("success")), "result": res, "error": res.get("error")})
        return json.dumps({"success": False, "result": None, "error": f"Unknown action '{action}'"})
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
