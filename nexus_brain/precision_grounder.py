"""Dual-brain RegionFocus 2-stage coarse-to-fine precision visual grounder."""

from __future__ import annotations

import base64
import io
import json
import logging
import os
import re
import urllib.request
from typing import Any, Callable, Dict, Optional

from PIL import Image, ImageDraw, ImageFont, ImageGrab

logger = logging.getLogger("nexus.precision_grounder")


def _get_api_key() -> Optional[str]:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    try:
        from nexus_config.settings import get_settings

        s = get_settings()
        return getattr(s, "GEMINI_API_KEY", None) or getattr(s, "GOOGLE_API_KEY", None)
    except Exception:
        return None


def _draw_reference_grid(img: Image.Image, *, step: int = 200, scale_max: int = 1000) -> Image.Image:
    out = img.copy().convert("RGB")
    draw = ImageDraw.Draw(out)
    w, h = out.size
    try:
        font = ImageFont.truetype("segoeui.ttf", 11)
    except Exception:
        font = ImageFont.load_default()
    for val in range(step, scale_max, step):
        gx = int(round((val / scale_max) * w))
        gy = int(round((val / scale_max) * h))
        draw.line([(gx, 0), (gx, h)], fill=(0, 229, 255), width=1)
        draw.line([(0, gy), (w, gy)], fill=(0, 229, 255), width=1)
        draw.text((gx + 2, 2), str(val), fill=(255, 255, 0), font=font)
        draw.text((2, gy + 2), str(val), fill=(255, 255, 0), font=font)
    return out


def _draw_crop_ticks(crop: Image.Image, tick_step: int = 50) -> Image.Image:
    out = crop.copy().convert("RGB")
    draw = ImageDraw.Draw(out)
    w, h = out.size
    try:
        font = ImageFont.truetype("segoeui.ttf", 10)
    except Exception:
        font = ImageFont.load_default()
    for x in range(tick_step, w, tick_step):
        draw.line([(x, 0), (x, 8)], fill=(0, 229, 255), width=1)
        draw.text((x + 2, 2), str(x), fill=(255, 255, 0), font=font)
    for y in range(tick_step, h, tick_step):
        draw.line([(0, y), (8, y)], fill=(0, 229, 255), width=1)
        draw.text((2, y + 2), str(y), fill=(255, 255, 0), font=font)
    return out


def _parse_xy_json(raw: str) -> Optional[Dict[str, float]]:
    m = re.search(r"\{[^{}]*\}", str(raw or ""), re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return {
            "x": float(obj["x"]),
            "y": float(obj["y"]),
            "confidence": float(obj.get("confidence", 0.85)),
        }
    except Exception:
        return None


def _default_vlm_call(image: Image.Image, prompt: str) -> str:
    local_url = os.environ.get("NEXUS_LOCAL_GROUNDER_URL", "").strip()
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    img_bytes = buf.getvalue()

    if local_url:
        b64 = base64.b64encode(img_bytes).decode("ascii")
        payload = json.dumps({
            "model": os.environ.get("NEXUS_GROUNDER_MODEL", "MAI-UI-2B"),
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
            ]}],
            "temperature": 0.0,
            "max_tokens": 128,
        }).encode("utf-8")
        req = urllib.request.Request(local_url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return str(data["choices"][0]["message"]["content"])

    from google.genai import types
    from nexus_brain.api_key_pool import get_api_key_pool

    pool = get_api_key_pool()
    if pool.slot_count() == 0 and not _get_api_key():
        raise RuntimeError("GEMINI_API_KEY is not configured for precision_grounder")
    from nexus_config.model_registry import get_model_registry

    reg = get_model_registry()
    models = [
        os.environ.get("NEXUS_GROUNDER_MODEL", "").strip() or reg.get_model("gemini", "planner", "gemini-helium"),
        reg.get_model("gemini", "fast", "gemini-3.5-flash-lite"),
    ]
    last_err: Optional[Exception] = None
    for model in dict.fromkeys(models):
        try:
            cfg_kwargs: Dict[str, Any] = {"temperature": 0.0, "max_output_tokens": 128}
            if hasattr(types, "ThinkingConfig") and "lite" not in model:
                cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_level="minimal")
            _slot, resp = pool.run_with_key_failover(
                lambda _s, c, m=model, ck=cfg_kwargs: c.models.generate_content(
                    model=m,
                    contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
                    config=types.GenerateContentConfig(**ck),
                ),
                model=model,
            )
            if getattr(resp, "text", None):
                return str(resp.text)
        except Exception as exc:
            last_err = exc
            continue
    raise last_err or RuntimeError("Precision grounder VLM call failed")


def _grab_full_screen() -> Image.Image:
    try:
        from nexus_brain.dxgi_capture import get_frame_buffer
        import time

        latest = get_frame_buffer().get_latest_frame()
        if latest is not None and (time.monotonic() - latest[2]) < 0.25:
            img = latest[0].copy().convert("RGB")
        else:
            img = ImageGrab.grab().convert("RGB")
    except Exception:
        img = ImageGrab.grab().convert("RGB")
    try:
        from nexus_tools.screen_probe import apply_privacy_masks

        img = apply_privacy_masks(img)
    except Exception:
        pass
    return img


def zoom_ground(
    target: str,
    *,
    hint_x: Optional[int] = None,
    hint_y: Optional[int] = None,
    crop_size: int = 420,
    screenshot: Optional[Image.Image] = None,
    vlm_fn: Optional[Callable[[Image.Image, str], str]] = None,
) -> Dict[str, Any]:
    """Two-stage RegionFocus precision visual grounder returning physical (x, y) and norm (0..999)."""
    goal = str(target or "").strip()
    if not goal:
        return {"success": False, "error": "target description required for zoom_ground"}

    img = screenshot.copy().convert("RGB") if screenshot is not None else _grab_full_screen()
    origin_x, origin_y = 0, 0
    if screenshot is None:
        try:
            from nexus_tools.win_driver.zoom_grounder import crop_to_active_window
            img, origin_x, origin_y = crop_to_active_window(img)
        except Exception:
            origin_x, origin_y = 0, 0
    w, h = img.size
    call_vlm = vlm_fn or _default_vlm_call

    # Stage 1: Coarse estimate in [0..1000]
    if hint_x is not None and hint_y is not None:
        est_x = int(round((max(0.0, min(999.0, float(hint_x))) / 999.0) * max(1, w - 1)))
        est_y = int(round((max(0.0, min(999.0, float(hint_y))) / 999.0) * max(1, h - 1)))
        conf1 = 0.9
    else:
        grid_img = _draw_reference_grid(img, step=200, scale_max=1000)
        if max(grid_img.size) > 1280:
            grid_img.thumbnail((1280, 1280))
        p1 = (
            f"Locate the exact UI target: '{goal}'. "
            "The image has a cyan reference grid labeled 0..1000 in X (left->right) and Y (top->bottom). "
            'Return ONLY valid JSON: {"x": <0..1000>, "y": <0..1000>, "confidence": <0..1>}.'
        )
        raw1 = call_vlm(grid_img, p1)
        parsed1 = _parse_xy_json(raw1)
        if not parsed1:
            return {"success": False, "error": f"Stage 1 grounder could not locate '{goal}'", "raw": raw1}
        est_x = int(round((max(0.0, min(1000.0, parsed1["x"])) / 1000.0) * max(1, w - 1)))
        est_y = int(round((max(0.0, min(1000.0, parsed1["y"])) / 1000.0) * max(1, h - 1)))
        conf1 = parsed1["confidence"]

    # Stage 2: Native-res zoom crop centered on coarse estimate
    half = max(100, int(crop_size) // 2)
    x0 = max(0, min(w - min(w, crop_size), est_x - half))
    y0 = max(0, min(h - min(h, crop_size), est_y - half))
    x1 = min(w, x0 + crop_size)
    y1 = min(h, y0 + crop_size)
    crop = img.crop((x0, y0, x1, y1))
    cw, ch = crop.size
    ticked = _draw_reference_grid(crop, step=200, scale_max=1000)
    p2 = (
        f"This is a zoomed-in crop ({cw}x{ch}px) of the region around '{goal}', with a cyan [0..1000] coordinate grid. "
        f"Locate the exact center of '{goal}' in normalized [0..1000] coordinates (0=left/top edge, 1000=right/bottom edge of THIS crop). "
        'Return ONLY valid JSON: {"x": <0..1000>, "y": <0..1000>, "confidence": <0..1>}.'
    )
    raw2 = call_vlm(ticked, p2)
    parsed2 = _parse_xy_json(raw2)
    if not parsed2:
        phys_x, phys_y = est_x, est_y
        conf = conf1
    else:
        cx = (max(0.0, min(1000.0, parsed2["x"])) / 1000.0) * max(1, cw - 1)
        cy = (max(0.0, min(1000.0, parsed2["y"])) / 1000.0) * max(1, ch - 1)
        phys_x = int(round(x0 + cx))
        phys_y = int(round(y0 + cy))
        conf = round((conf1 + parsed2["confidence"]) / 2.0, 3)

    vx, vy = 0, 0
    vw, vh = w, h
    try:
        from nexus_tools.win_driver.errors import get_virtual_screen_bounds

        vx, vy, vw, vh = get_virtual_screen_bounds()
    except Exception:
        pass
    screen_x = vx + origin_x + phys_x
    screen_y = vy + origin_y + phys_y
    norm_x = int(round(((screen_x - vx) / max(1, vw - 1)) * 999))
    norm_y = int(round(((screen_y - vy) / max(1, vh - 1)) * 999))
    return {
        "success": True,
        "x": screen_x,
        "y": screen_y,
        "norm_x": max(0, min(999, norm_x)),
        "norm_y": max(0, min(999, norm_y)),
        "coord_space": "pixels",
        "crop_box": [x0, y0, x1, y1],
        "confidence": conf,
    }
