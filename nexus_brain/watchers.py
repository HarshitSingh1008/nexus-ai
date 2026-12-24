"""Pure-Python async event watchers. These primitives make no LLM/API calls."""

from __future__ import annotations

import asyncio
import re
import time
from pathlib import Path
from typing import Optional

import psutil


def _cancelled(cancel_event: Optional[asyncio.Event]) -> bool:
    return bool(cancel_event and cancel_event.is_set())


async def _pause(pause_event: Optional[asyncio.Event], cancel_event: Optional[asyncio.Event]) -> bool:
    while pause_event and pause_event.is_set():
        if _cancelled(cancel_event):
            return True
        await asyncio.sleep(0.05)
    return _cancelled(cancel_event)


async def watch_file_marker(
    path, marker, poll_s: float = 2.0, timeout_s: Optional[float] = None,
    cancel_event: Optional[asyncio.Event] = None, pause_event: Optional[asyncio.Event] = None
) -> str:
    started = time.monotonic()
    target = Path(path)
    pattern = re.compile(str(marker), re.DOTALL)
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_file_marker timed out")
        if target.exists():
            try:
                text = await asyncio.to_thread(target.read_text, encoding="utf-8", errors="replace")
                if pattern.search(text):
                    return text[-12000:]
            except Exception:
                pass
        await asyncio.sleep(max(0.05, poll_s))


async def watch_file_stable(
    path, stable_s: float = 3.0, poll_s: float = 0.5, timeout_s: Optional[float] = None,
    cancel_event: Optional[asyncio.Event] = None, pause_event: Optional[asyncio.Event] = None
) -> bool:
    started = time.monotonic()
    target = Path(path)
    stable_since = None
    last = None
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_file_stable timed out")
        try:
            stat = target.stat()
            sample = (stat.st_size, stat.st_mtime)
            if sample == last:
                if stable_since is not None and time.monotonic() - stable_since >= stable_s:
                    return True
            else:
                last = sample
                stable_since = time.monotonic()
        except (FileNotFoundError, OSError):
            last = None
            stable_since = None
        await asyncio.sleep(max(0.05, poll_s))


async def watch_process_exit(
    pid: Optional[int] = None, process_name: Optional[str] = None, poll_s: float = 1.0,
    timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None
) -> bool:
    if pid is None and process_name is None:
        raise ValueError("pid or process_name is required")
    started = time.monotonic()
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_process_exit timed out")
        alive = psutil.pid_exists(pid) if pid is not None else any(
            p.info["name"] and process_name.lower() in p.info["name"].lower()
            for p in psutil.process_iter(["name"])
        )
        if not alive:
            return True
        await asyncio.sleep(max(0.05, poll_s))


async def watch_port_ready(
    host: str = "127.0.0.1", port: int = 8000, poll_s: float = 0.5,
    timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None
) -> bool:
    started = time.monotonic()
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_port_ready timed out")
        try:
            reader, writer = await asyncio.open_connection(host, port)
            writer.close()
            await writer.wait_closed()
            return True
        except Exception:
            await asyncio.sleep(max(0.05, poll_s))


async def watch_uia_condition(
    target_name, present: bool = True, app: str = "", poll_s: float = 0.5,
    timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None
) -> bool:
    started = time.monotonic()
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_uia_condition timed out")
        try:
            from nexus_tools.uia_worker import uia_find_control
            found = bool(uia_find_control(target_name, app=app, max_items=60))
        except Exception:
            found = False
        if found == present:
            return True
        await asyncio.sleep(max(0.05, poll_s))


async def watch_dom_condition(
    selector, state: str = "visible", poll_s: float = 0.5, timeout_s: Optional[float] = None,
    cancel_event: Optional[asyncio.Event] = None, pause_event: Optional[asyncio.Event] = None
) -> bool:
    started = time.monotonic()
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_dom_condition timed out")
        try:
            from nexus_tools.tools.t05_browser_ghost import _SESSION
            page = getattr(_SESSION, "_page", None)
            if page is not None:
                result = await asyncio.to_thread(page.query_selector, selector)
                if result is not None and state in ("visible", "attached"):
                    return True
        except Exception:
            pass
        await asyncio.sleep(max(0.05, poll_s))


async def watch_screen_region_settle(
    region=None, stable_s: float = 2.0, diff_threshold: float = 1.5, poll_s: float = 0.4,
    timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None
) -> bool:
    """Wait until the mean screen-region pixel difference stays below threshold."""
    started = time.monotonic()
    stable_since = None
    previous = None
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_screen_region_settle timed out")
        try:
            def capture():
                import mss
                from PIL import Image
                with mss.mss() as sct:
                    monitor = sct.monitors[1] if region is None else {
                        "left": region[0], "top": region[1],
                        "width": region[2], "height": region[3],
                    }
                    shot = sct.grab(monitor)
                    return Image.frombytes("RGB", shot.size, shot.rgb).resize((64, 36))
            image = await asyncio.to_thread(capture)
            if previous is not None:
                diff = sum(abs(a - b) for pa, pb in zip(previous.getdata(), image.getdata(), strict=False) for a, b in zip(pa, pb, strict=False))
                diff /= max(1, 64 * 36 * 3)
                if diff < diff_threshold:
                    if stable_since is not None and time.monotonic() - stable_since >= stable_s:
                        return True
                else:
                    stable_since = None
            else:
                stable_since = None
            previous = image
            if stable_since is None:
                stable_since = time.monotonic()
        except Exception:
            stable_since = None
            previous = None
        await asyncio.sleep(max(0.05, poll_s))


async def watch_screen_stable(
    region=None,
    stable_s: float = 3.0,
    diff_threshold: float = 0.015,
    poll_s: float = 0.5,
    timeout_s: Optional[float] = None,
    cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None,
    grab_fn=None,
) -> bool:
    """Read-only watcher: resolves True when normalized screen diff stays below diff_threshold for stable_s."""
    from PIL import ImageGrab

    started = time.monotonic()
    stable_since: Optional[float] = None
    previous = None
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_screen_stable timed out")

        def _capture():
            if grab_fn is not None:
                img = grab_fn(region)
            else:
                bbox = tuple(region) if region and len(region) == 4 else None
                img = ImageGrab.grab(bbox=bbox)
            return img.convert("RGB").resize((64, 36))

        try:
            image = await asyncio.to_thread(_capture)
            if previous is not None:
                diff = sum(
                    abs(a - b)
                    for pa, pb in zip(previous.getdata(), image.getdata(), strict=False)
                    for a, b in zip(pa, pb, strict=False)
                ) / max(1, 64 * 36 * 3 * 255.0)
                if diff <= diff_threshold:
                    if stable_since is None:
                        stable_since = time.monotonic()
                    if time.monotonic() - stable_since >= stable_s:
                        return True
                else:
                    stable_since = None
            previous = image
        except Exception:
            stable_since = None
            previous = None
        await asyncio.sleep(max(0.05, poll_s))


async def watch_screen_text(
    pattern: str,
    region=None,
    poll_s: float = 1.0,
    invert: bool = False,
    timeout_s: Optional[float] = None,
    cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None,
    ocr_fn=None,
) -> str:
    """Read-only watcher: resolves when regex *pattern* appears (or disappears if invert=True) via OCR."""
    started = time.monotonic()
    regex = re.compile(str(pattern), re.I | re.DOTALL)
    while True:
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        if timeout_s is not None and time.monotonic() - started >= timeout_s:
            raise TimeoutError("watch_screen_text timed out")
        text = ""
        try:
            if ocr_fn is not None:
                text = str(await asyncio.to_thread(ocr_fn, region) or "")
            else:
                from nexus_tools.screen_probe import ocr_screen_image

                if region and len(region) == 4:
                    import tempfile
                    from PIL import ImageGrab

                    shot = await asyncio.to_thread(ImageGrab.grab, tuple(region))
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                        tmp_path = tmp.name
                    try:
                        shot.save(tmp_path, format="PNG")
                        res = await asyncio.to_thread(ocr_screen_image, tmp_path)
                    finally:
                        Path(tmp_path).unlink(missing_ok=True)
                else:
                    res = await asyncio.to_thread(ocr_screen_image)
                text = str((res or {}).get("text") or "")
        except Exception:
            text = ""

        matched = bool(regex.search(text))
        if (not matched) if invert else matched:
            return text[-4000:]
        await asyncio.sleep(max(0.05, poll_s))


def _sample_shorts_red_progress(region=None) -> Optional[float]:
    """Sample bottom progress-bar strip for active YouTube red pixels (R>180, G<65, B<65)."""
    try:
        from PIL import ImageGrab

        if region and len(region) == 4:
            left, top, right, bottom = [int(v) for v in region]
        else:
            from nexus_tools.screen_probe import get_foreground_window

            fg = get_foreground_window() or {}
            r = fg.get("rect") or {}
            if not all(k in r for k in ("left", "top", "right", "bottom")):
                return None
            left, top, right, bottom = int(r["left"]), int(r["top"]), int(r["right"]), int(r["bottom"])
        if right - left < 120 or bottom - top < 120:
            return None
        strip_top = max(top, bottom - 12)
        img = ImageGrab.grab(bbox=(left, strip_top, right, bottom)).convert("RGB")
        w, h = img.size
        px = img.load()
        red_cols = 0
        for x in range(w):
            if any(px[x, y][0] > 180 and px[x, y][1] < 65 and px[x, y][2] < 65 for y in range(h)):
                red_cols += 1
        return max(0.0, min(1.0, red_cols / max(1, w)))
    except Exception:
        return None


def _probe_media_progress(region=None) -> Optional[float]:
    """Read media progress [0.0..1.0] via Tier 1 CDP <video> telemetry or Tier 2 UIA/red-bar fallback."""
    try:
        from nexus_tools.browser_cdp import cdp_get_video_telemetry

        tel = cdp_get_video_telemetry()
        if isinstance(tel, dict) and tel.get("found"):
            if tel.get("paused") and not tel.get("ended"):
                return None
            dur = float(tel.get("duration") or 0.0)
            if dur <= 0.0:
                return None
            if tel.get("ended"):
                return 1.0
            return max(0.0, min(1.0, float(tel.get("currentTime") or 0.0) / dur))
    except Exception:
        pass
    try:
        from nexus_tools.screen_probe import list_foreground_controls

        ctrls = list_foreground_controls(max_items=40, include_text=True).get("controls", [])
        for c in ctrls:
            role = str(c.get("type") or "").lower()
            if role in ("slider", "progressbar"):
                val = str(c.get("value") or c.get("name") or "")
                m = re.search(r"(\d+):(\d{2})\s*/\s*(\d+):(\d{2})", val)
                if m:
                    cur = int(m.group(1)) * 60 + int(m.group(2))
                    tot = int(m.group(3)) * 60 + int(m.group(4))
                    if tot > 0:
                        return max(0.0, min(1.0, cur / tot))
                pct = re.search(r"(\d+(?:\.\d+)?)\s*%", val)
                if pct:
                    return max(0.0, min(1.0, float(pct.group(1)) / 100.0))
    except Exception:
        pass
    return _sample_shorts_red_progress(region=region)


async def watch_and_advance_media(
    app: str = "",
    max_items: int = 20,
    poll_s: float = 0.4,
    cooldown_s: float = 3.0,
    min_elapsed_s: float = 3.0,
    timeout_s: Optional[float] = None,
    region=None,
    cancel_event: Optional[asyncio.Event] = None,
    pause_event: Optional[asyncio.Event] = None,
    progress_fn=None,
    advance_fn=None,
    fg_check_fn=None,
) -> int:
    """Watch media playback progress and advance only at end-of-video (>=97% or loop wrap)."""
    started = time.monotonic()
    last_advance_at = started - cooldown_s  # first item must still wait >=min_elapsed_s unless progress already advanced
    first_seen_at = started
    prev_max_progress = 0.0
    advances = 0

    def _default_fg_ok() -> bool:
        try:
            from nexus_tools.screen_probe import get_foreground_window

            proc = str((get_foreground_window() or {}).get("process") or "").lower()
            if app:
                return app.lower().removesuffix(".exe") in proc
            return any(b in proc for b in ("chrome", "msedge", "firefox", "brave"))
        except Exception:
            return True

    def _default_advance() -> None:
        try:
            from nexus_tools.browser_cdp import cdp_advance_video

            if cdp_advance_video():
                return
        except Exception:
            pass
        from nexus_tools.win_driver.keyboard import press_key

        press_key("down")

    while advances < max(1, int(max_items)):
        if await _pause(pause_event, cancel_event):
            raise asyncio.CancelledError
        try:
            from nexus_tools.win_driver.errors import is_input_cancelled

            if is_input_cancelled():
                break
        except Exception:
            pass
        if timeout_s is not None and (time.monotonic() - started) >= timeout_s:
            break

        fg_ok = bool(fg_check_fn()) if fg_check_fn is not None else await asyncio.to_thread(_default_fg_ok)
        if not fg_ok:
            await asyncio.sleep(max(0.1, poll_s))
            continue

        prog = await asyncio.to_thread(progress_fn, region) if progress_fn is not None else await asyncio.to_thread(_probe_media_progress, region)
        now = time.monotonic()
        if prog is not None:
            prog = max(0.0, min(1.0, float(prog)))
            since_last = now - last_advance_at
            since_start = now - first_seen_at
            is_end = prog >= 0.97
            is_loop_wrap = prev_max_progress >= 0.80 and prog <= 0.15
            if prog > prev_max_progress:
                prev_max_progress = prog
            if (is_end or is_loop_wrap) and since_last >= max(min_elapsed_s, cooldown_s) and since_start >= min_elapsed_s and prev_max_progress >= 0.75:
                if advance_fn is not None:
                    await asyncio.to_thread(advance_fn)
                else:
                    await asyncio.to_thread(_default_advance)
                advances += 1
                prev_max_progress = 0.0
                last_advance_at = time.monotonic()
        await asyncio.sleep(max(0.05, poll_s))
    return advances

