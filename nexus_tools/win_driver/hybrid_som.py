"""NEXUS AI v6.2 — Hybrid 3-Layer Set-of-Marks (UIA -> WinRT OCR -> CPU Icon Contours)."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from nexus_tools.win_driver.winrt_ocr import extract_ocr_boxes


def _iou(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x1, y1 = max(ax, bx), max(ay, by)
    x2, y2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    inter = float((x2 - x1) * (y2 - y1))
    union = float(aw * ah + bw * bh - inter)
    return inter / union if union > 0 else 0.0


def _overlaps_existing(box: Dict[str, Any], existing: List[Dict[str, Any]]) -> bool:
    rect = (int(box["x"]), int(box["y"]), int(box["w"]), int(box["h"]))
    cx, cy = int(box["cx"]), int(box["cy"])
    for ex in existing:
        er = (int(ex["x"]), int(ex["y"]), int(ex["w"]), int(ex["h"]))
        if _iou(rect, er) >= 0.45:
            return True
        if math.hypot(cx - int(ex["cx"]), cy - int(ex["cy"])) <= 12.0:
            return True
    return False


def _detect_icon_contours(
    image: Image.Image,
    offset_x: int = 0,
    offset_y: int = 0,
    max_icons: int = 25,
) -> List[Dict[str, Any]]:
    try:
        import cv2  # type: ignore
    except ImportError:
        return []
    try:
        gray = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 60, 160)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cands: List[Dict[str, Any]] = []
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if 14 <= w <= 96 and 14 <= h <= 96:
                ar = w / float(h)
                if 0.4 <= ar <= 2.5:
                    cands.append({
                        "text": "",
                        "x": int(x + offset_x),
                        "y": int(y + offset_y),
                        "w": int(w),
                        "h": int(h),
                        "cx": int(x + offset_x + w // 2),
                        "cy": int(y + offset_y + h // 2),
                        "source": "icon_contour",
                    })
                    if len(cands) >= max_icons * 2:
                        break
        return cands[:max_icons]
    except Exception:
        return []


def _render_badges(image: Image.Image, marks: List[Dict[str, Any]], ox: int, oy: int) -> Image.Image:
    out = image.copy().convert("RGB")
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("segoeui.ttf", 11)
    except Exception:
        font = ImageFont.load_default()
    for m in marks:
        lx = max(0, min(out.width - 24, int(m["x"]) - ox))
        ly = max(0, min(out.height - 16, int(m["y"]) - oy))
        tag = str(m["mark_id"])
        bw = 10 + 7 * len(tag)
        draw.rectangle([lx, ly, lx + bw, ly + 15], fill=(225, 29, 72), outline=(255, 255, 255))
        draw.text((lx + 3, ly + 1), tag, fill=(255, 255, 255), font=font)
    return out


def build_hybrid_marks(
    uia_boxes: List[Dict[str, Any]],
    image: Image.Image,
    *,
    window_rect: Optional[Tuple[int, int, int, int]] = None,
    include_icons: bool = True,
    ocr_boxes: Optional[List[Dict[str, Any]]] = None,
    max_marks: int = 80,
) -> Dict[str, Any]:
    """Fuse UIA + WinRT OCR + optional CPU icon contours into deduplicated numbered marks (<= max_marks)."""
    ox = int(window_rect[0]) if window_rect else 0
    oy = int(window_rect[1]) if window_rect else 0
    cap = max(1, min(int(max_marks), 80))

    fused: List[Dict[str, Any]] = []
    for u in uia_boxes or []:
        if len(fused) >= cap:
            break
        x = int(u.get("x", 0))
        y = int(u.get("y", 0))
        w = max(1, int(u.get("w", u.get("width", 1))))
        h = max(1, int(u.get("h", u.get("height", 1))))
        fused.append({
            "name": str(u.get("name") or u.get("text") or ""),
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "cx": int(u.get("cx", x + w // 2)),
            "cy": int(u.get("cy", y + h // 2)),
            "source": str(u.get("source") or "uia"),
        })

    if len(fused) < cap:
        o_list = ocr_boxes if ocr_boxes is not None else extract_ocr_boxes(image, offset_x=ox, offset_y=oy)
        for ob in o_list:
            if len(fused) >= cap:
                break
            if not _overlaps_existing(ob, fused):
                fused.append({
                    "name": str(ob.get("text") or ""),
                    "x": int(ob["x"]),
                    "y": int(ob["y"]),
                    "w": int(ob["w"]),
                    "h": int(ob["h"]),
                    "cx": int(ob["cx"]),
                    "cy": int(ob["cy"]),
                    "source": str(ob.get("source") or "winrt_ocr"),
                })

    if include_icons and len(fused) < cap:
        for ic in _detect_icon_contours(image, offset_x=ox, offset_y=oy, max_icons=25):
            if len(fused) >= cap:
                break
            if not _overlaps_existing(ic, fused):
                fused.append({
                    "name": "",
                    "x": int(ic["x"]),
                    "y": int(ic["y"]),
                    "w": int(ic["w"]),
                    "h": int(ic["h"]),
                    "cx": int(ic["cx"]),
                    "cy": int(ic["cy"]),
                    "source": "icon_contour",
                })

    for idx, item in enumerate(fused, start=1):
        item["mark_id"] = idx

    annotated = _render_badges(image, fused, ox, oy)
    return {"marks": fused, "count": len(fused), "annotated_image": annotated}
