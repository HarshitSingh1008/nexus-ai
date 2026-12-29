"""NEXUS AI v6.2 — Zero-GPU Native Windows WinRT OCR Engine."""

from __future__ import annotations

import asyncio
import concurrent.futures
import math
import sys
from typing import Any, Dict, List

from PIL import Image

_ENGINE_CACHE: Any = None


def _get_ocr_engine() -> Any:
    global _ENGINE_CACHE
    if _ENGINE_CACHE is not None:
        return _ENGINE_CACHE
    if sys.platform != "win32":
        return None
    try:
        from winrt.windows.globalization import Language
        from winrt.windows.media.ocr import OcrEngine

        eng = OcrEngine.try_create_from_user_profile_languages()
        if eng is None:
            eng = OcrEngine.try_create_from_language(Language("en-US"))
        _ENGINE_CACHE = eng
        return eng
    except Exception:
        return None


async def _recognize_async(image: Image.Image) -> List[Dict[str, Any]]:
    eng = _get_ocr_engine()
    if eng is None:
        return []
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import DataWriter

    rgba = image.convert("RGBA")
    w, h = rgba.size
    if w <= 0 or h <= 0:
        return []
    # Convert RGBA -> BGRA8 bytes
    r, g, b, a = rgba.split()
    bgra_bytes = Image.merge("RGBA", (b, g, r, a)).tobytes()

    writer = DataWriter()
    writer.write_bytes(bgra_bytes)
    ibuf = writer.detach_buffer()
    sbmp = SoftwareBitmap.create_copy_from_buffer(
        ibuf,
        BitmapPixelFormat.BGRA8,
        w,
        h,
        BitmapAlphaMode.PREMULTIPLIED,
    )
    res = await eng.recognize_async(sbmp)
    boxes: List[Dict[str, Any]] = []
    for line in getattr(res, "lines", None) or []:
        for word in getattr(line, "words", None) or []:
            txt = str(getattr(word, "text", "") or "").strip()
            rect = getattr(word, "bounding_rect", None)
            if not txt or rect is None:
                continue
            bx = int(math.floor(rect.x))
            by = int(math.floor(rect.y))
            bw = max(1, int(math.ceil(rect.width)))
            bh = max(1, int(math.ceil(rect.height)))
            boxes.append({
                "text": txt,
                "x": bx,
                "y": by,
                "w": bw,
                "h": bh,
                "cx": bx + bw // 2,
                "cy": by + bh // 2,
                "source": "winrt_ocr",
            })
    return boxes


def extract_ocr_boxes(
    image: Image.Image,
    offset_x: int = 0,
    offset_y: int = 0,
) -> List[Dict[str, Any]]:
    """Extract word bounding boxes via native Windows WinRT OCR shifted by (offset_x, offset_y)."""
    if sys.platform != "win32" or image is None:
        return []
    try:
        try:
            asyncio.get_running_loop()
            in_loop = True
        except RuntimeError:
            in_loop = False

        if in_loop:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                boxes = pool.submit(asyncio.run, _recognize_async(image)).result(timeout=5.0)
        else:
            boxes = asyncio.run(_recognize_async(image))

        if offset_x or offset_y:
            for b in boxes:
                b["x"] += int(offset_x)
                b["y"] += int(offset_y)
                b["cx"] += int(offset_x)
                b["cy"] += int(offset_y)
        return boxes
    except Exception:
        return []
