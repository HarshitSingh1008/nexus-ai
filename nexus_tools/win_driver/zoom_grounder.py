"""NEXUS AI v6.2 — Active-Window Cropping & 2-Step Zoom-and-Crop CPU Grounder (<25ms)."""

from __future__ import annotations

import ctypes
import sys
from typing import Any, Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

_PRIVATE_U32: Any = None


def _get_user32() -> Any:
    global _PRIVATE_U32
    if _PRIVATE_U32 is None and sys.platform == "win32":
        import ctypes.wintypes as w

        u32 = ctypes.WinDLL("user32")
        try:
            u32.GetForegroundWindow.argtypes = []
            u32.GetForegroundWindow.restype = w.HWND
            u32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
            u32.GetWindowRect.restype = w.BOOL
        except Exception:
            pass
        _PRIVATE_U32 = u32
    return _PRIVATE_U32


def get_active_window_rect() -> Tuple[int, int, int, int]:
    """Return clamped (left, top, right, bottom) of the active foreground window."""
    vx, vy, vw, vh = 0, 0, 1920, 1080
    try:
        from nexus_tools.win_driver.errors import get_virtual_screen_bounds
        vx, vy, vw, vh = get_virtual_screen_bounds()
    except Exception:
        pass
    if sys.platform != "win32":
        return (vx, vy, vx + vw, vy + vh)
    try:
        import ctypes.wintypes as w

        u32 = _get_user32()
        hwnd = int(u32.GetForegroundWindow() or 0)
        rc = w.RECT()
        if hwnd and u32.GetWindowRect(hwnd, ctypes.byref(rc)):
            left = max(vx, int(rc.left))
            top = max(vy, int(rc.top))
            right = min(vx + vw, int(rc.right))
            bottom = min(vy + vh, int(rc.bottom))
            if right > left + 20 and bottom > top + 20:
                return (left, top, right, bottom)
    except Exception:
        pass
    return (vx, vy, vx + vw, vy + vh)


def crop_to_active_window(
    full_image: Image.Image,
    *,
    window_rect: Optional[Tuple[int, int, int, int]] = None,
) -> Tuple[Image.Image, int, int]:
    """Crop full screenshot to the active foreground window; returns (cropped_image, origin_x, origin_y)."""
    left, top, right, bottom = window_rect if window_rect is not None else get_active_window_rect()
    w, h = full_image.size
    x0 = max(0, min(w - 1, int(left)))
    y0 = max(0, min(h - 1, int(top)))
    x1 = max(x0 + 1, min(w, int(right)))
    y1 = max(y0 + 1, min(h, int(bottom)))
    return full_image.crop((x0, y0, x1, y1)), x0, y0


def build_zoom_patch(
    full_image: Image.Image,
    norm_box_1000: Tuple[float, float, float, float] | list[float],
    *,
    scale: int = 3,
    grid_divisions: int = 5,
    origin_x: int = 0,
    origin_y: int = 0,
) -> Tuple[Image.Image, Dict[str, Any]]:
    """Crop [y_min, x_min, y_max, x_max] in 0..1000 coords, upscale LANCZOS, and stamp 0..100 grid."""
    y_min, x_min, y_max, x_max = [max(0.0, min(1000.0, float(v))) for v in norm_box_1000]
    w, h = full_image.size
    px0 = max(0, int(round((x_min / 1000.0) * w)))
    py0 = max(0, int(round((y_min / 1000.0) * h)))
    px1 = min(w, max(px0 + 16, int(round((x_max / 1000.0) * w))))
    py1 = min(h, max(py0 + 16, int(round((y_max / 1000.0) * h))))

    crop = full_image.crop((px0, py0, px1, py1)).convert("RGB")
    cw, ch = crop.size
    sc = max(1, int(scale))
    zoomed = crop.resize((cw * sc, ch * sc), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(zoomed)
    try:
        font = ImageFont.truetype("segoeui.ttf", 11)
    except Exception:
        font = ImageFont.load_default()

    zw, zh = zoomed.size
    divs = max(2, int(grid_divisions))
    for i in range(1, divs):
        pct = int(round((i / divs) * 100))
        gx = int(round((pct / 100.0) * zw))
        gy = int(round((pct / 100.0) * zh))
        draw.line([(gx, 0), (gx, zh)], fill=(0, 229, 255), width=1)
        draw.line([(0, gy), (zw, gy)], fill=(0, 229, 255), width=1)
        draw.text((gx + 2, 2), str(pct), fill=(255, 255, 0), font=font)
        draw.text((2, gy + 2), str(pct), fill=(255, 255, 0), font=font)

    meta = {
        "origin_x": int(origin_x),
        "origin_y": int(origin_y),
        "crop_x0": px0,
        "crop_y0": py0,
        "crop_w": cw,
        "crop_h": ch,
        "scale": sc,
    }
    return zoomed, meta


def map_patch_point_to_screen(
    patch_x_norm: float,
    patch_y_norm: float,
    patch_meta: Dict[str, Any],
) -> Tuple[int, int]:
    """Map 0..100 coordinates inside a zoomed patch back to exact full-screen integer coordinates."""
    xn = max(0.0, min(100.0, float(patch_x_norm))) / 100.0
    yn = max(0.0, min(100.0, float(patch_y_norm))) / 100.0
    sx = int(round(patch_meta["origin_x"] + patch_meta["crop_x0"] + xn * patch_meta["crop_w"]))
    sy = int(round(patch_meta["origin_y"] + patch_meta["crop_y0"] + yn * patch_meta["crop_h"]))
    return sx, sy
