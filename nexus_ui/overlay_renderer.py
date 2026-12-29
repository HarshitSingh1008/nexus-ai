"""Pure-Pillow premultiplied BGRA renderer for the unified Skydive overlay."""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _parse_hex_rgba(color: str, alpha: int = 240) -> Tuple[int, int, int, int]:
    c = str(color or "#E11D48").strip().lstrip("#")
    if len(c) == 6:
        try:
            return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha
        except Exception:
            pass
    return 225, 29, 72, alpha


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


def _draw_dashed_line(draw: ImageDraw.ImageDraw, p1: Tuple[int, int], p2: Tuple[int, int], fill: Tuple[int, int, int, int]) -> None:
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist < 4:
        return
    steps = max(2, int(dist / 12))
    for i in range(0, steps, 2):
        t0, t1 = i / steps, min(1.0, (i + 1) / steps)
        draw.line([(int(p1[0] + dx * t0), int(p1[1] + dy * t0)), (int(p1[0] + dx * t1), int(p1[1] + dy * t1))], fill=fill, width=2)


def _wrap_subtitle_lines(draw: ImageDraw.ImageDraw, text: str, font: Any, max_width: int) -> List[str]:
    words = str(text or "").split()
    lines: List[str] = []
    current = ""
    while words and len(lines) < 6:
        word = words.pop(0)
        candidate = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current and len(lines) < 6:
        lines.append(current)
    if words and lines:
        line = lines[-1]
        while line and draw.textbbox((0, 0), line + "...", font=font)[2] > max_width:
            line = line[:-1]
        lines[-1] = line.rstrip() + "..."
    return lines


def draw_cursor_on(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    *,
    ring_progress: float = 0.0,
    status: str = "ok",
    label: str = "",
    opacity: float = 1.0,
    scale: float = 1.0,
    accent_color: str = "#E11D48",
    scroll_dir: str = "",
    drag_start: Optional[Tuple[int, int]] = None,
    target_rect: Optional[Tuple[int, int, int, int]] = None,
) -> None:
    """Draw the Skydive-exact vector pointer, high-contrast rim, ripple, and micro-pill."""
    op = max(0.0, min(1.0, float(opacity)))
    if op <= 0.01:
        return
    acc = _parse_hex_rgba(accent_color, int(245 * op))
    acc_soft = _parse_hex_rgba(accent_color, int(110 * op))

    if drag_start is not None:
        _draw_dashed_line(draw, drag_start, (cx, cy), acc_soft)

    if target_rect is not None:
        rx0, ry0, rx1, ry1 = target_rect
        blen = 8
        for px, py, sx, sy in ((rx0, ry0, 1, 1), (rx1, ry0, -1, 1), (rx0, ry1, 1, -1), (rx1, ry1, -1, -1)):
            draw.line([(px, py), (px + blen * sx, py)], fill=acc, width=2)
            draw.line([(px, py), (px, py + blen * sy)], fill=acc, width=2)

    if ring_progress > 0.0:
        fade = max(0.0, 1.0 - ring_progress)
        alpha = int(225 * fade * op)
        rad = int(6 + ring_progress * 26)
        if status in ("miss", "stale", "uipi"):
            col = (255, 72, 72, alpha) if status == "miss" else (245, 158, 11, alpha)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=2)
            draw.line([(cx - 8, cy - 8), (cx + 8, cy + 8)], fill=col, width=2)
            draw.line([(cx - 8, cy + 8), (cx + 8, cy - 8)], fill=col, width=2)
        else:
            rcol = (acc[0], acc[1], acc[2], alpha)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=rcol, width=2)

    # Soft ambient drop-shadow + crisp vector pointer with 1.5px white rim
    s = max(0.75, min(1.15, float(scale)))
    pts = [
        (cx, cy),
        (cx + int(round(3 * s)), cy + int(round(21 * s))),
        (cx + int(round(8 * s)), cy + int(round(15 * s))),
        (cx + int(round(16 * s)), cy + int(round(15 * s))),
    ]
    shadow_pts = [(px + 2, py + 2) for px, py in pts]
    draw.polygon(shadow_pts, fill=(0, 0, 0, int(90 * op)))
    draw.polygon(pts, fill=acc, outline=(255, 255, 255, int(250 * op)), width=2)

    if scroll_dir in ("up", "down"):
        glyph = "▲" if scroll_dir == "up" else "▼"
        draw.text((cx + 18, cy - 4), glyph, fill=(255, 255, 255, int(240 * op)), font=_font(12))

    tag = (label or ("MISS" if status == "miss" else ("STALE" if status == "stale" else ("UIPI" if status == "uipi" else "")))).strip()[:22]
    if tag:
        font = _font(11)
        bx, by = cx + 14, cy + 18
        tb = draw.textbbox((0, 0), tag, font=font)
        pw, ph = (tb[2] - tb[0]) + 12, (tb[3] - tb[1]) + 6
        is_warn = status in ("miss", "stale", "uipi", "review") or "paused" in tag.lower()
        pill_bg = (120, 24, 38, int(230 * op)) if is_warn else (12, 14, 18, int(230 * op))
        pill_bdr = (251, 191, 36, int(240 * op)) if status == "review" else (acc if not is_warn else (248, 113, 113, int(240 * op)))
        draw.rounded_rectangle([bx, by, bx + pw, by + ph], radius=6, fill=pill_bg, outline=pill_bdr, width=1)
        draw.text((bx + 6, by + 2), tag, fill=(244, 244, 245, int(250 * op)), font=font)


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
    scale: float = 1.0,
    accent_color: str = "#E11D48",
    scroll_dir: str = "",
) -> bytes:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_cursor_on(
        draw, hx, hy, ring_progress=ring_progress, status=status, label=label,
        opacity=opacity, scale=scale, accent_color=accent_color, scroll_dir=scroll_dir,
    )
    return _to_premultiplied_bgra(img)


def render_fullscreen_overlay_bgra(
    width: int,
    height: int,
    *,
    cursor_pos: Optional[Tuple[int, int]] = None,
    cursor_status: str = "ok",
    cursor_label: str = "",
    ring_progress: float = 0.0,
    cursor_opacity: float = 1.0,
    cursor_scale: float = 1.0,
    cursor_accent: str = "#E11D48",
    scroll_dir: str = "",
    drag_start: Optional[Tuple[int, int]] = None,
    annotations: Optional[List[Dict[str, Any]]] = None,
    hovered_ann_idx: Optional[int] = None,
    active_border: bool = False,
    border_color: str = "#E11D48",
    caption: Optional[Dict[str, Any]] = None,
    subtitle: Optional[Dict[str, Any]] = None,
    style: Optional[Dict[str, Any]] = None,
    banner: Optional[Dict[str, Any]] = None,
    rolling_captions: Optional[Dict[str, Dict[str, Any]]] = None,
    safety_card: Optional[Any] = None,
) -> bytes:
    """Render unified full-screen Skydive overlay (2px perimeter glow + glass annotations + anchored review + cursor)."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    st = style or {}

    # 1. Semantic 2px perimeter edge glow (completely off when idle)
    if active_border:
        glow = _parse_hex_rgba(border_color or st.get("border_color", "#E11D48"), 75)
        edge = _parse_hex_rgba(border_color or st.get("border_color", "#E11D48"), 215)
        draw.rectangle([1, 1, width - 2, height - 2], outline=glow, width=4)
        draw.rectangle([0, 0, width - 1, height - 1], outline=edge, width=2)

    # 2. Translucent glass annotations + hover-revealed '×' dismiss button
    ann_font = _font(13)
    for idx, ann in enumerate(annotations or []):
        sh = str(ann.get("shape") or "circle").lower()
        x, y = int(ann.get("x", 0)), int(ann.get("y", 0))
        x2, y2 = ann.get("x2"), ann.get("y2")
        rad = max(8, int(ann.get("radius") or 32))
        col = _parse_hex_rgba(str(ann.get("color") or "#10B981"), 235)
        glow_col = _parse_hex_rgba(str(ann.get("color") or "#10B981"), 80)
        lbl = str(ann.get("label") or "").strip()

        if sh == "circle":
            draw.ellipse([x - rad - 2, y - rad - 2, x + rad + 2, y + rad + 2], outline=glow_col, width=5)
            draw.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=2)
            ax, ay = x - rad, y - rad
        elif sh == "box":
            bx2 = int(x2) if x2 is not None else (x + rad * 2)
            by2 = int(y2) if y2 is not None else (y + rad)
            draw.rectangle([min(x, bx2), min(y, by2), max(x, bx2), max(y, by2)], outline=col, width=2)
            ax, ay = min(x, bx2), min(y, by2)
        else:
            tx = int(x2) if x2 is not None else (x + 60)
            ty = int(y2) if y2 is not None else (y - 40)
            draw.line([(x, y), (tx, ty)], fill=col, width=3)
            ang = math.atan2(ty - y, tx - x)
            head = [(tx, ty), (int(tx - 12 * math.cos(ang - 0.45)), int(ty - 12 * math.sin(ang - 0.45))), (int(tx - 12 * math.cos(ang + 0.45)), int(ty - 12 * math.sin(ang + 0.45)))]
            draw.polygon(head, fill=col)
            ax, ay = x - 12, y - 12

        if hovered_ann_idx == idx:
            draw.ellipse([ax - 9, ay - 9, ax + 9, ay + 9], fill=(17, 17, 20, 240), outline=(255, 255, 255, 220), width=1)
            draw.line([(ax - 4, ay - 4), (ax + 4, ay + 4)], fill=(244, 244, 245, 250), width=2)
            draw.line([(ax - 4, ay + 4), (ax + 4, ay - 4)], fill=(244, 244, 245, 250), width=2)

        if lbl:
            tb = draw.textbbox((0, 0), lbl, font=ann_font)
            pw, ph = (tb[2] - tb[0]) + 16, (tb[3] - tb[1]) + 8
            lx = max(6, min(width - pw - 6, x - pw // 2))
            ly = max(6, y - rad - ph - 6) if sh == "circle" else max(6, y - ph - 6)
            draw.rounded_rectangle([lx, ly, lx + pw, ly + ph], radius=8, fill=(9, 9, 11, 230), outline=col, width=1)
            draw.text((lx + 8, ly + 4), lbl, fill=(244, 244, 245, 250), font=ann_font)

    # 3. Floating thought pill / customizable caption
    if caption and caption.get("text"):
        txt = str(caption["text"])[:160]
        c_font = _font(int(st.get("font_size") or 13))
        tb = draw.textbbox((0, 0), txt, font=c_font)
        pw, ph = (tb[2] - tb[0]) + 22, (tb[3] - tb[1]) + 12
        cx0, cy0 = max(12, (width - pw) // 2), max(12, height - ph - 64)
        draw.rounded_rectangle([cx0, cy0, cx0 + pw, cy0 + ph], radius=10, fill=(9, 9, 11, 230), outline=(255, 255, 255, 45), width=1)
        draw.text((cx0 + 11, cy0 + 5), txt, fill=(244, 244, 245, 250), font=c_font)

    # 4. Live speech subtitle, kept clear of the bottom screen edge.
    if subtitle and subtitle.get("text") and width > 80 and height > 60:
        now = time.time()
        opacity = 1.0
        if subtitle.get("is_final"):
            expires_at = float(subtitle.get("expires_at") or now)
            opacity = max(0.0, min(1.0, (expires_at - now) / 1.5))
        if opacity > 0.01:
            edge = _parse_hex_rgba(str(st.get("border_color") or "#38BDF8"), int(230 * opacity))
            text_col = _parse_hex_rgba(str(st.get("text_color") or "#F4F4F5"), int(250 * opacity))
            fill = (7, 11, 20, int(232 * opacity))
            badge_font, subtitle_font = _font(10), _font(14)
            speaker = "YOU" if str(subtitle.get("speaker") or "").lower() == "user" else "NEXUS // VOICE"
            badge = str(subtitle.get("action_badge") or speaker)[:20].upper()
            badge_width = draw.textbbox((0, 0), badge, font=badge_font)[2]
            max_pill_width = min(900, width - 48)
            max_text_width = max(48, max_pill_width - badge_width - 52)
            lines = _wrap_subtitle_lines(draw, str(subtitle["text"]), subtitle_font, max_text_width)
            if lines:
                text_width = max(draw.textbbox((0, 0), line, font=subtitle_font)[2] for line in lines)
                pill_width = min(max_pill_width, text_width + badge_width + 48)
                pill_height = 18 + 18 * len(lines)
                left, top = (width - pill_width) // 2, height - pill_height - 58
                draw.rounded_rectangle(
                    [left, top, left + pill_width, top + pill_height],
                    radius=10,
                    fill=fill,
                    outline=edge,
                    width=1,
                )
                badge_x, text_x = left + 12, left + badge_width + 26
                draw.text((badge_x, top + 8), badge, fill=edge, font=badge_font)
                for index, line in enumerate(lines):
                    draw.text((text_x, top + 4 + index * 18), line, fill=text_col, font=subtitle_font)

    # 4b. Rolling dual-speaker captions (YOU + NEXUS) + micro action badge, clear of corner orb
    if rolling_captions and width > 120 and height > 80:
        entries = [rolling_captions[k] for k in ("user", "nexus") if k in rolling_captions and rolling_captions[k].get("text")]
        if entries:
            badge_font, cap_font = _font(10), _font(13)
            max_pill_w = min(900, max(280, width - 300))
            rendered_rows = []
            for ent in entries:
                spk_tag = "YOU" if ent.get("speaker") == "user" else "NEXUS"
                b_txt = str(ent.get("badge") or "").strip().upper()[:20]
                prefix = f"[{b_txt}] {spk_tag}: " if b_txt else f"{spk_tag}: "
                lines = _wrap_subtitle_lines(draw, prefix + str(ent["text"]), cap_font, max_pill_w - 28)[:3]
                rendered_rows.extend((spk_tag, line) for line in lines)
            if rendered_rows:
                text_w = max(draw.textbbox((0, 0), ln, font=cap_font)[2] for _, ln in rendered_rows)
                pill_w = min(max_pill_w, text_w + 28)
                pill_h = 16 + 18 * len(rendered_rows)
                left = max(16, min(width - pill_w - 280, (width - pill_w) // 2))
                top = height - pill_h - 58
                edge = _parse_hex_rgba(str(st.get("border_color") or "#38BDF8"), 225)
                draw.rounded_rectangle([left, top, left + pill_w, top + pill_h], radius=10, fill=(7, 11, 20, 232), outline=edge, width=1)
                for idx, (spk_tag, ln) in enumerate(rendered_rows):
                    col = (148, 163, 184, 250) if spk_tag == "YOU" else (244, 244, 245, 250)
                    draw.text((left + 14, top + 6 + idx * 18), ln, fill=col, font=cap_font)

    # 5. Action-anchored safety/review card beside (x, y), clamped inside screen bounds
    if banner and banner.get("label"):
        rem = max(0.0, float(banner.get("remaining_s", 0.0)))
        msg = f"{banner['label']} ({rem:.1f}s) · [Approve (Enter)] / [Steer] / [Abort (Esc)]"
        b_font = _font(12)
        tb = draw.textbbox((0, 0), msg, font=b_font)
        pw, ph = max(320, (tb[2] - tb[0]) + 28), (tb[3] - tb[1]) + 20
        anchor = banner.get("anchor_pos")
        if isinstance(anchor, (tuple, list)) and len(anchor) == 2:
            bx0 = max(12, min(width - pw - 12, int(anchor[0]) + 24))
            by0 = max(12, min(height - ph - 12, int(anchor[1]) - ph // 2))
        else:
            bx0, by0 = max(12, (width - pw) // 2), 24
        draw.rounded_rectangle([bx0, by0, bx0 + pw, by0 + ph], radius=10, fill=(17, 17, 20, 242), outline=(245, 158, 11, 240), width=2)
        draw.text((bx0 + 14, by0 + 6), msg, fill=(254, 243, 199, 255), font=b_font)
        frac = max(0.0, min(1.0, float(banner.get("fraction", 1.0))))
        draw.rectangle([bx0 + 10, by0 + ph - 5, bx0 + 10 + int((pw - 20) * frac), by0 + ph - 2], fill=(245, 158, 11, 245))

    # 5b. Action-anchored SafetyDiffCard (crimson-amber, clamped inside work area)
    if safety_card is not None and width > 160 and height > 120:
        from nexus_ui.safety_card import compute_safety_card_rect

        anchor = getattr(safety_card, "anchor_xy", None) or (cursor_pos if cursor_pos else (width // 2, height // 2))
        lines = [f"{getattr(safety_card, 'risk_level', 'HIGH')} RISK · {getattr(safety_card, 'action', 'ACTION')}", str(getattr(safety_card, "target", ""))[:72]]
        lines.extend(str(x)[:72] for x in (getattr(safety_card, "preview_lines", None) or [])[:2])
        lines.append(str(getattr(safety_card, "controls_text", "ENTER · APPROVE   |   ESC×2 · ABORT")))
        c_font = _font(12)
        cw = min(460, max(320, max(draw.textbbox((0, 0), ln, font=c_font)[2] for ln in lines) + 28))
        ch = 20 + 18 * len(lines)
        sx0, sy0, sw, sh = compute_safety_card_rect(int(anchor[0]), int(anchor[1]), cw, ch, width, height)
        draw.rounded_rectangle([sx0, sy0, sx0 + sw, sy0 + sh], radius=10, fill=(17, 12, 16, 244), outline=(225, 29, 72, 240), width=2)
        for idx, ln in enumerate(lines):
            col = (251, 191, 36, 255) if idx == 0 else ((225, 29, 72, 255) if idx == len(lines) - 1 else (244, 244, 245, 250))
            draw.text((sx0 + 14, sy0 + 8 + idx * 18), ln, fill=col, font=c_font)

    # 6. Cursor on top
    if cursor_pos is not None and cursor_opacity > 0.01:
        draw_cursor_on(
            draw, cursor_pos[0], cursor_pos[1], ring_progress=ring_progress, status=cursor_status,
            label=cursor_label, opacity=cursor_opacity, scale=cursor_scale, accent_color=cursor_accent,
            scroll_dir=scroll_dir, drag_start=drag_start,
        )

    return _to_premultiplied_bgra(img)
