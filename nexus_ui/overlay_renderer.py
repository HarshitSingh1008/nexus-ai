"""Pure-Pillow premultiplied BGRA renderer for the unified Skydive overlay."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _parse_hex_rgba(color: str, alpha: int = 240) -> Tuple[int, int, int, int]:
    c = str(color or "#00E5FF").strip().lstrip("#")
    if len(c) == 6:
        try:
            return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha
        except Exception:
            pass
    return 0, 229, 255, alpha


def _font(size: int = 13) -> Any:
    try:
        return ImageFont.truetype("segoeui.ttf", max(9, int(size)))
    except Exception:
        return ImageFont.load_default()


def _to_premultiplied_bgra(img: Image.Image) -> bytes:
    r, g, b, a = img.split()
    a16 = np.asarray(a, dtype=np.uint16)
    arr = np.dstack([
        (np.asarray(b, dtype=np.uint16) * a16 // 255).astype(np.uint8),
        (np.asarray(g, dtype=np.uint16) * a16 // 255).astype(np.uint8),
        (np.asarray(r, dtype=np.uint16) * a16 // 255).astype(np.uint8),
        np.asarray(a, dtype=np.uint8),
    ])
    return arr.tobytes()


def draw_cursor_on(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    *,
    ring_progress: float = 0.0,
    status: str = "ok",
    label: str = "",
    opacity: float = 1.0,
) -> None:
    """Draw the electric-cyan NEXUS cursor, impact ring, and pill badge onto *draw*."""
    if ring_progress > 0.0:
        fade = max(0.0, 1.0 - ring_progress)
        alpha = int(220 * fade * opacity)
        rad = int(8 + ring_progress * 28)
        if status in ("miss", "stale", "uipi"):
            col = (255, 72, 72, alpha) if status == "miss" else (255, 176, 32, alpha)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=3)
            draw.line([(cx - 10, cy - 10), (cx + 10, cy + 10)], fill=col, width=3)
            draw.line([(cx - 10, cy + 10), (cx + 10, cy - 10)], fill=col, width=3)
        else:
            col = (0, 229, 255, alpha) if status == "ok" else (64, 255, 160, alpha)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=3)
            draw.line([(cx - 10, cy), (cx + 10, cy)], fill=col, width=2)
            draw.line([(cx, cy - 10), (cx, cy + 10)], fill=col, width=2)

    a_fill = int(245 * opacity)
    arrow = [(cx, cy), (cx + 4, cy + 22), (cx + 10, cy + 16), (cx + 18, cy + 16)]
    draw.polygon(arrow, fill=(0, 229, 255, a_fill), outline=(10, 25, 45, a_fill))

    tag = (label or ("MISS" if status == "miss" else ("STALE" if status == "stale" else ("UIPI" if status == "uipi" else "NEXUS"))))[:16]
    font = _font(11)
    bx, by = cx + 14, cy + 18
    tb = draw.textbbox((0, 0), tag, font=font)
    pw, ph = (tb[2] - tb[0]) + 12, (tb[3] - tb[1]) + 6
    pill_bg = (180, 32, 48, int(230 * opacity)) if status in ("miss", "stale", "uipi") else (8, 28, 48, int(225 * opacity))
    pill_border = (255, 110, 110, a_fill) if status in ("miss", "stale", "uipi") else (0, 229, 255, a_fill)
    draw.rounded_rectangle([bx, by, bx + pw, by + ph], radius=6, fill=pill_bg, outline=pill_border, width=1)
    draw.text((bx + 6, by + 2), tag, fill=(240, 250, 255, a_fill), font=font)


def render_cursor_bgra(
    width: int,
    height: int,
    hx: int,
    hy: int,
    *,
    ring_progress: float = 0.0,
    status: str = "ok",
    label: str = "",
    opacity: float = 1.0,
) -> bytes:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_cursor_on(draw, hx, hy, ring_progress=ring_progress, status=status, label=label, opacity=opacity)
    return _to_premultiplied_bgra(img)


def render_fullscreen_overlay_bgra(
    width: int,
    height: int,
    *,
    cursor_pos: Optional[Tuple[int, int]] = None,
    cursor_status: str = "ok",
    cursor_label: str = "",
    ring_progress: float = 0.0,
    annotations: Optional[List[Dict[str, Any]]] = None,
    active_border: bool = False,
    border_color: str = "#00E5FF",
    caption: Optional[Dict[str, Any]] = None,
    style: Optional[Dict[str, Any]] = None,
    banner: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Render unified full-screen Skydive overlay (border + Ink annotations + caption + banner + cursor)."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    st = style or {}

    # 1. Active screen-edge border glow
    if active_border:
        glow = _parse_hex_rgba(border_color or st.get("border_color", "#00E5FF"), 90)
        edge = _parse_hex_rgba(border_color or st.get("border_color", "#00E5FF"), 220)
        draw.rectangle([2, 2, width - 3, height - 3], outline=glow, width=6)
        draw.rectangle([0, 0, width - 1, height - 1], outline=edge, width=3)

    # 2. Ink / Tutor annotations (circle, box, arrow, callout)
    ann_font = _font(13)
    for ann in annotations or []:
        sh = str(ann.get("shape") or "circle").lower()
        x, y = int(ann.get("x", 0)), int(ann.get("y", 0))
        x2, y2 = ann.get("x2"), ann.get("y2")
        rad = max(8, int(ann.get("radius") or 32))
        col = _parse_hex_rgba(str(ann.get("color") or "#00E5FF"), 240)
        glow_col = _parse_hex_rgba(str(ann.get("color") or "#00E5FF"), 85)
        lbl = str(ann.get("label") or "").strip()

        if sh == "circle":
            draw.ellipse([x - rad - 2, y - rad - 2, x + rad + 2, y + rad + 2], outline=glow_col, width=6)
            draw.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=3)
        elif sh == "box":
            bx2 = int(x2) if x2 is not None else (x + rad * 2)
            by2 = int(y2) if y2 is not None else (y + rad)
            draw.rectangle([min(x, bx2), min(y, by2), max(x, bx2), max(y, by2)], outline=col, width=3)
        elif sh == "arrow":
            tx = int(x2) if x2 is not None else (x + 60)
            ty = int(y2) if y2 is not None else (y - 40)
            draw.line([(x, y), (tx, ty)], fill=col, width=4)
            ang = math.atan2(ty - y, tx - x)
            head = [
                (tx, ty),
                (int(tx - 14 * math.cos(ang - 0.45)), int(ty - 14 * math.sin(ang - 0.45))),
                (int(tx - 14 * math.cos(ang + 0.45)), int(ty - 14 * math.sin(ang + 0.45))),
            ]
            draw.polygon(head, fill=col)

        if lbl:
            tb = draw.textbbox((0, 0), lbl, font=ann_font)
            pw, ph = (tb[2] - tb[0]) + 16, (tb[3] - tb[1]) + 8
            lx = max(6, min(width - pw - 6, x - pw // 2))
            ly = max(6, y - rad - ph - 6) if sh == "circle" else max(6, y - ph - 6)
            draw.rounded_rectangle([lx, ly, lx + pw, ly + ph], radius=8, fill=(10, 20, 36, 230), outline=col, width=2)
            draw.text((lx + 8, ly + 4), lbl, fill=(245, 250, 255, 250), font=ann_font)

    # 3. Floating thought pill / customizable caption
    if caption and caption.get("text"):
        txt = str(caption["text"])[:160]
        f_sz = int(st.get("font_size") or 14)
        c_font = _font(f_sz)
        tb = draw.textbbox((0, 0), txt, font=c_font)
        pw, ph = (tb[2] - tb[0]) + 24, (tb[3] - tb[1]) + 14
        cx0 = max(12, (width - pw) // 2)
        cy0 = max(12, height - ph - 72)
        bg = _parse_hex_rgba(str(st.get("bg_color") or "#0A1828"), 225)
        bdr = _parse_hex_rgba(str(st.get("border_color") or "#00E5FF"), 235)
        fg = _parse_hex_rgba(str(st.get("text_color") or "#F0FAFF"), 250)
        draw.rounded_rectangle([cx0, cy0, cx0 + pw, cy0 + ph], radius=12, fill=bg, outline=bdr, width=2)
        draw.text((cx0 + 12, cy0 + 6), txt, fill=fg, font=c_font)

    # 4. 3-second pre-action review countdown banner
    if banner and banner.get("label"):
        rem = max(0.0, float(banner.get("remaining_s", 0.0)))
        msg = f"{banner['label']} in {rem:.1f}s — Press Escx2 or move mouse to cancel"
        b_font = _font(14)
        tb = draw.textbbox((0, 0), msg, font=b_font)
        pw, ph = max(360, (tb[2] - tb[0]) + 32), (tb[3] - tb[1]) + 22
        bx0 = max(12, (width - pw) // 2)
        by0 = 24
        draw.rounded_rectangle([bx0, by0, bx0 + pw, by0 + ph], radius=10, fill=(45, 16, 12, 238), outline=(255, 176, 32, 250), width=2)
        draw.text((bx0 + 16, by0 + 6), msg, fill=(255, 244, 220, 255), font=b_font)
        frac = max(0.0, min(1.0, float(banner.get("fraction", 1.0))))
        draw.rectangle([bx0 + 12, by0 + ph - 6, bx0 + 12 + int((pw - 24) * frac), by0 + ph - 3], fill=(255, 176, 32, 245))

    # 5. Cursor on top
    if cursor_pos is not None:
        draw_cursor_on(draw, cursor_pos[0], cursor_pos[1], ring_progress=ring_progress, status=cursor_status, label=cursor_label)

    return _to_premultiplied_bgra(img)
