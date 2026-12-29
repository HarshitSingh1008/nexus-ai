"""Set-of-Mark, grounding, and privacy-masking helpers extracted from screen_probe."""

from __future__ import annotations

import logging
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class MarkCache:
    """Thread-safe cache for Set-of-Mark data."""

    mark_map: Dict[int, Dict[str, Any]] = field(default_factory=dict)
    timestamp: float = 0.0
    foreground_hwnd: int = 0
    uia_controls: List[Dict[str, Any]] = field(default_factory=list)
    ocr_boxes: List[Dict[str, Any]] = field(default_factory=list)
    _lock: threading.RLock = field(default_factory=threading.RLock)


_MARK_CACHE = MarkCache()
_ACTIVE_LIVE_SESSION = None


def set_active_live_session(session) -> None:
    """Register active GeminiLiveSession for annotated frame push."""
    global _ACTIVE_LIVE_SESSION
    _ACTIVE_LIVE_SESSION = session


def apply_privacy_masks(image, *, excluded_apps=None, target_hwnd=None, target_app_masking=True):
    """Black out excluded applications and, optionally, pixels outside the target app."""
    if image is None:
        return image
    try:
        import numpy as np
        from PIL import Image, ImageDraw

        pil_image = image if isinstance(image, Image.Image) else Image.fromarray(np.asarray(image))
        result = pil_image.copy().convert("RGB")
        draw = ImageDraw.Draw(result)
        if excluded_apps is None:
            try:
                from nexus_config.runtime_spec import load_runtime_spec

                spec = load_runtime_spec()
                excluded_apps = spec.privacy.excluded_apps
                target_app_masking = spec.privacy.target_app_masking
            except Exception:
                excluded_apps = ["1password", "bitwarden", "keepass", "keepassxc", "authy"]
        excluded = {
            str(name).strip().lower()
            for name in (excluded_apps or ["1password", "bitwarden", "keepass", "keepassxc", "authy"])
        }

        if sys.platform == "win32":
            try:
                import ctypes
                import psutil

                user32 = ctypes.WinDLL("user32", use_last_error=True)

                def enum_handler(hwnd, _):
                    try:
                        if not user32.IsWindowVisible(hwnd):
                            return True
                        pid = ctypes.c_ulong()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        proc = psutil.Process(pid.value)
                        name = (proc.name() or "").lower()
                        rect = ctypes.wintypes.RECT()
                        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                            if any(token in name for token in excluded):
                                draw.rectangle((rect.left, rect.top, rect.right, rect.bottom), fill="black")
                    except Exception:
                        pass
                    return True

                enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(enum_handler)
                user32.EnumWindows(enum_proc, None)
            except Exception:
                pass

        if target_hwnd is not None and target_app_masking:
            try:
                import ctypes

                rect = ctypes.wintypes.RECT()
                if ctypes.WinDLL("user32", use_last_error=True).GetWindowRect(int(target_hwnd), ctypes.byref(rect)):
                    draw.rectangle((0, 0, result.width, result.height), fill="black")
                    original = pil_image.copy().convert("RGB")
                    x0, y0 = max(0, rect.left), max(0, rect.top)
                    x1, y1 = min(result.width, rect.right), min(result.height, rect.bottom)
                    result.paste(original.crop((x0, y0, x1, y1)), (x0, y0))
            except Exception:
                pass

        return result if isinstance(image, Image.Image) else np.asarray(result)
    except Exception:
        return image


def _compute_iou(box1: Tuple[int, int, int, int], box2: Tuple[int, int, int, int]) -> float:
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2
    xi1, yi1 = max(x1, x2), max(y1, y2)
    xi2, yi2 = min(x1 + w1, x2 + w2), min(y1 + h1, y2 + h2)
    if xi2 <= xi1 or yi2 <= yi1:
        return 0.0
    inter = (xi2 - xi1) * (yi2 - yi1)
    union = w1 * h1 + w2 * h2 - inter
    return inter / union if union > 0 else 0.0


def _sort_controls_row_major(controls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort controls top-to-bottom in 40px vertical bands, then left-to-right."""
    return sorted(controls, key=lambda c: (int(c.get("cy", 0)) // 40, int(c.get("cx", 0))))


def build_set_of_mark(max_elements: int = 40) -> Dict[str, Any]:
    """Build a Set-of-Mark (SoM) for the current foreground window (CDP first for Chromium)."""
    if sys.platform != "win32":
        return {"error": "Set-of-Mark is Windows-only", "elements": [], "count": 0}
    try:
        from nexus_tools.browser_cdp import cdp_set_of_mark

        cdp_som = cdp_set_of_mark(max_elements=max_elements)
        if cdp_som is not None:
            with _MARK_CACHE._lock:
                _MARK_CACHE.mark_map = {e["id"]: e for e in cdp_som["elements"]}
                _MARK_CACHE.timestamp = cdp_som["timestamp"]
                _MARK_CACHE.foreground_hwnd = cdp_som["foreground_hwnd"]
                _MARK_CACHE.uia_controls = cdp_som["elements"]
                _MARK_CACHE.ocr_boxes = []
            return cdp_som
    except Exception:
        pass
    from nexus_tools.screen_probe import ocr_screen_image
    from nexus_tools.uia_worker import uia_get_foreground_window, uia_list_controls

    max_elements = max(1, min(int(max_elements), 60))
    interactive_types = {
        "button", "menuitem", "tabitem", "hyperlink", "edit", "combobox",
        "checkbox", "radiobutton", "listitem", "document", "text",
    }
    t0 = time.perf_counter()
    with _MARK_CACHE._lock:
        uia_controls = uia_list_controls(hwnd=None, max_items=max_elements, include_text=False).get("controls", [])
        interactive_controls = [
            ctrl for ctrl in uia_controls
            if all(k in ctrl for k in ("cx", "cy", "width", "height"))
            and ctrl.get("width", 0) > 0
            and ctrl.get("height", 0) > 0
            and str(ctrl.get("type", "")).lower() in interactive_types
        ]
        hyperlink_names = {
            str(c.get("name", "")).strip().lower()
            for c in interactive_controls
            if str(c.get("type", "")).lower() == "hyperlink" and str(c.get("name", "")).strip()
        }
        if hyperlink_names:
            interactive_controls = [
                c for c in interactive_controls
                if not (
                    str(c.get("type", "")).lower() == "listitem"
                    and str(c.get("name", "")).strip().lower() in hyperlink_names
                )
            ]
        # Sort top-to-bottom in 40px vertical bands, then left-to-right for sequential shelf/grid IDs
        interactive_controls = _sort_controls_row_major(interactive_controls)
        hwnd = uia_get_foreground_window().get("hwnd", 0)
        ocr_boxes = []
        if len(interactive_controls) < 5 and (time.perf_counter() - t0) < 1.2:
            try:
                from PIL import ImageGrab
                from nexus_tools.win_driver.hybrid_som import build_hybrid_marks
                from nexus_tools.win_driver.zoom_grounder import crop_to_active_window, get_active_window_rect
                w_rect = get_active_window_rect()
                cropped, ox, oy = crop_to_active_window(ImageGrab.grab().convert("RGB"), window_rect=w_rect)
                hyb = build_hybrid_marks(
                    [],
                    cropped,
                    window_rect=(ox, oy, ox + cropped.width, oy + cropped.height),
                    include_icons=True,
                    max_marks=max_elements,
                )
                for m in hyb.get("marks", []):
                    ocr_boxes.append({
                        "x": m["x"], "y": m["y"], "w": m["w"], "h": m["h"],
                        "cx": m["cx"], "cy": m["cy"], "text": m.get("name", ""), "source": m.get("source", "winrt_ocr"),
                    })
            except Exception:
                try:
                    ocr = ocr_screen_image(with_words=True)
                    if "error" not in ocr:
                        for w in ocr.get("words", [])[: max_elements * 2]:
                            if all(k in w for k in ("x", "y", "w", "h")):
                                ocr_boxes.append({
                                    "x": w["x"], "y": w["y"], "w": w["w"], "h": w["h"],
                                    "cx": w["x"] + w["w"] // 2, "cy": w["y"] + w["h"] // 2,
                                    "text": w.get("text", ""), "source": "ocr",
                                })
                except Exception:
                    pass

        uia_boxes = [
            (c["x"], c["y"], c["width"], c["height"])
            for c in interactive_controls
            if all(k in c for k in ("x", "y", "width", "height"))
        ]
        filtered_ocr = [
            box for box in ocr_boxes
            if max((_compute_iou((box["x"], box["y"], box["w"], box["h"]), ub) for ub in uia_boxes), default=0.0) <= 0.10
        ]

        elements: List[Dict[str, Any]] = []
        mark_id = 1
        for ctrl in interactive_controls[:max_elements]:
            elements.append({
                "id": mark_id, "name": ctrl.get("name", ""), "control_type": ctrl.get("type", ""),
                "automation_id": ctrl.get("automationId", ""), "cx": ctrl.get("cx"), "cy": ctrl.get("cy"),
                "rect": {"x": ctrl.get("x"), "y": ctrl.get("y"), "width": ctrl.get("width"), "height": ctrl.get("height")},
                "source": "uia",
            })
            mark_id += 1
        for ocr_box in filtered_ocr:
            if mark_id > max_elements:
                break
            elements.append({
                "id": mark_id, "name": ocr_box.get("text", "")[:80], "control_type": "text",
                "automation_id": "", "cx": ocr_box.get("cx"), "cy": ocr_box.get("cy"),
                "rect": {"x": ocr_box.get("x"), "y": ocr_box.get("y"), "width": ocr_box.get("w"), "height": ocr_box.get("h")},
                "source": "ocr",
            })
            mark_id += 1

        _MARK_CACHE.mark_map = {e["id"]: e for e in elements}
        _MARK_CACHE.timestamp = time.time()
        _MARK_CACHE.foreground_hwnd = hwnd
        _MARK_CACHE.uia_controls = interactive_controls
        _MARK_CACHE.ocr_boxes = filtered_ocr
        return {"elements": elements, "count": len(elements), "timestamp": _MARK_CACHE.timestamp, "foreground_hwnd": hwnd}


def get_mark_cache() -> Dict[str, Any]:
    with _MARK_CACHE._lock:
        return {
            "mark_map": dict(_MARK_CACHE.mark_map),
            "timestamp": _MARK_CACHE.timestamp,
            "foreground_hwnd": _MARK_CACHE.foreground_hwnd,
            "uia_controls": list(_MARK_CACHE.uia_controls),
            "ocr_boxes": list(_MARK_CACHE.ocr_boxes),
        }


def find_mark_by_id(mark_id: int) -> Optional[Dict[str, Any]]:
    with _MARK_CACHE._lock:
        return _MARK_CACHE.mark_map.get(mark_id)


def update_mark_cache_from_controls(controls: List[Dict[str, Any]], hwnd: int = 0) -> List[Dict[str, Any]]:
    """Refresh _MARK_CACHE from a compact UIA controls list (returns the new mark elements)."""
    sorted_controls = _sort_controls_row_major(
        [c for c in controls if "cx" in c and "cy" in c]
    )
    elements: List[Dict[str, Any]] = []
    with _MARK_CACHE._lock:
        for idx, ctrl in enumerate(sorted_controls, start=1):
            elements.append({
                "id": idx,
                "name": ctrl.get("name", ""),
                "control_type": ctrl.get("type", ""),
                "automation_id": ctrl.get("automationId", ""),
                "cx": ctrl.get("cx"),
                "cy": ctrl.get("cy"),
                "rect": {
                    "x": ctrl.get("x"),
                    "y": ctrl.get("y"),
                    "width": ctrl.get("width"),
                    "height": ctrl.get("height"),
                },
                "source": "uia",
            })
        _MARK_CACHE.mark_map = {e["id"]: e for e in elements}
        _MARK_CACHE.timestamp = time.time()
        if hwnd:
            _MARK_CACHE.foreground_hwnd = hwnd
        _MARK_CACHE.uia_controls = list(sorted_controls)
    return elements


def is_mark_fresh(max_age_seconds: float = 30.0) -> bool:
    from nexus_tools.uia_worker import uia_get_foreground_window

    with _MARK_CACHE._lock:
        if not _MARK_CACHE.mark_map or time.time() - _MARK_CACHE.timestamp > max_age_seconds:
            return False
        return uia_get_foreground_window().get("hwnd") == _MARK_CACHE.foreground_hwnd


def draw_set_of_mark_badges(elements: List[Dict[str, Any]], max_width: int = 1280) -> Optional[bytes]:
    try:
        import io
        from PIL import Image, ImageDraw, ImageFont, ImageGrab

        img = apply_privacy_masks(ImageGrab.grab())
        if img.width > max_width:
            ratio = max_width / img.width
            img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)
            scale_x = scale_y = ratio
        else:
            scale_x = scale_y = 1.0
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except Exception:
            font = ImageFont.load_default()
        for elem in elements:
            cx, cy = elem.get("cx"), elem.get("cy")
            if cx is None or cy is None:
                continue
            sx, sy = int(cx * scale_x), int(cy * scale_y)
            badge_text = str(elem.get("id", 0))
            bbox = draw.textbbox((0, 0), badge_text, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            radius = max(tw, th) // 2 + 6
            cy_badge = sy - 30
            draw.ellipse([sx - radius, cy_badge - radius, sx + radius, cy_badge + radius], fill=(0, 0, 0, 200), outline=(255, 255, 255), width=2)
            draw.text((sx - tw // 2, cy_badge - th // 2), badge_text, fill=(255, 255, 255), font=font)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=72)
        return buf.getvalue()
    except Exception as e:
        logging.getLogger("nexus.screen_probe").error("Failed to draw Set-of-Mark badges: %s", e)
        return None


def push_som_to_live_session(elements: List[Dict[str, Any]]) -> bool:
    if _ACTIVE_LIVE_SESSION is None:
        return False
    try:
        if not _ACTIVE_LIVE_SESSION._vision_watch_enabled or getattr(_ACTIVE_LIVE_SESSION, "_private_mode", False) or not _ACTIVE_LIVE_SESSION._session:
            return False
    except Exception:
        return False
    jpeg_data = draw_set_of_mark_badges(elements)
    if not jpeg_data:
        return False
    try:
        push_helper = getattr(_ACTIVE_LIVE_SESSION, "push_video_frame_threadsafe", None)
        if callable(push_helper):
            push_helper(jpeg_data)
            return True
        loop = getattr(_ACTIVE_LIVE_SESSION, "_loop", None)
        if loop is not None:
            import asyncio
            from google.genai import types

            asyncio.run_coroutine_threadsafe(
                _ACTIVE_LIVE_SESSION._session.send_realtime_input(video=types.Blob(data=jpeg_data, mime_type="image/jpeg")),
                loop,
            )
            return True
        return False
    except Exception as e:
        logging.getLogger("nexus.screen_probe").error("Failed to push SoM to Live session: %s", e)
        return False


def find_grounded_target(x: int, y: int, max_distance: int = 32, max_age_seconds: float = 30.0) -> Optional[Dict[str, Any]]:
    if not is_mark_fresh(max_age_seconds):
        return None
    cache = get_mark_cache()
    dist_sq = max_distance * max_distance
    for elem in cache["mark_map"].values():
        cx, cy = elem.get("cx"), elem.get("cy")
        if cx is not None and cy is not None and (cx - x) ** 2 + (cy - y) ** 2 <= dist_sq:
            return elem
    for ctrl in cache["uia_controls"]:
        cx, cy = ctrl.get("cx"), ctrl.get("cy")
        if cx is not None and cy is not None and (cx - x) ** 2 + (cy - y) ** 2 <= dist_sq:
            return {"id": 0, "name": ctrl.get("name", ""), "control_type": ctrl.get("type", ""), "automation_id": ctrl.get("automationId", ""), "cx": cx, "cy": cy, "source": "uia_cached"}
    for ocr in cache["ocr_boxes"]:
        cx, cy = ocr.get("cx"), ocr.get("cy")
        if cx is not None and cy is not None and (cx - x) ** 2 + (cy - y) ** 2 <= dist_sq:
            return {"id": 0, "name": ocr.get("text", "")[:80], "control_type": "text", "automation_id": "", "cx": cx, "cy": cy, "source": "ocr_cached"}
    return None


def take_screenshot(region: Optional[List[int]] = None, return_base64: bool = False) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    import base64
    import io
    import pyautogui
    from nexus_config.settings import APP_ROOT
    from nexus_tools.screen_probe import ocr_screen_image

    shot = pyautogui.screenshot(region=tuple(region)) if region else pyautogui.screenshot()
    temp_dir = APP_ROOT / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    out_path = temp_dir / f"screenshot_{int(time.time() * 1000)}.png"
    shot.save(str(out_path), format="PNG")
    ocr_text = ""
    try:
        ocr_text = (ocr_screen_image(image_path=str(out_path)).get("text") or "")[:3000]
    except Exception:
        pass
    payload: Dict[str, Any] = {"path": str(out_path), "width": shot.width, "height": shot.height, "ocr_text": ocr_text}
    if return_base64:
        buf = io.BytesIO()
        shot.save(buf, format="PNG")
        payload["base64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
    return payload, {"path": str(out_path), "width": shot.width, "height": shot.height}


def locate_on_screen(image_path: str, confidence: float = 0.8) -> Optional[Dict[str, int]]:
    import pyautogui

    try:
        loc = pyautogui.locateOnScreen(image_path, confidence=confidence)
        if not loc:
            return None
        return {
            "x": loc.left, "y": loc.top, "width": loc.width, "height": loc.height,
            "center_x": loc.left + loc.width // 2, "center_y": loc.top + loc.height // 2,
        }
    except pyautogui.ImageNotFoundException:
        return None
