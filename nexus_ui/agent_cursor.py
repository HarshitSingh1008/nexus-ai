"""Skydive-style separate non-blocking, capture-excluded Win32 agent cursor."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import logging
import os
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("nexus.agent_cursor")

_WS_POPUP = 0x80000000
_WS_EX_LAYERED = 0x00080000
_WS_EX_TRANSPARENT = 0x00000020
_WS_EX_TOPMOST = 0x00000008
_WS_EX_NOACTIVATE = 0x08000000
_WS_EX_TOOLWINDOW = 0x00000080
_WDA_EXCLUDEFROMCAPTURE = 0x00000011
_ULW_ALPHA = 0x00000002
_AC_SRC_OVER = 0x00
_AC_SRC_ALPHA = 0x01
_SW_SHOWNOACTIVATE = 4
_SW_HIDE = 0

_CANVAS_W = 180
_CANVAS_H = 140
_HOTSPOT_X = 44
_HOTSPOT_Y = 44


class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class _SIZE(ctypes.Structure):
    _fields_ = [("cx", wt.LONG), ("cy", wt.LONG)]


class _POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


def _is_enabled_in_config() -> bool:
    if os.environ.get("NEXUS_AGENT_CURSOR", "").strip() in ("0", "false", "False", "no"):
        return False
    if sys.platform != "win32":
        return False
    try:
        cfg_path = Path(os.path.expanduser("~")) / ".nexus_ai" / "overlay_config.json"
        if cfg_path.exists():
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if data.get("agent_cursor_enabled") is False:
                return False
    except Exception:
        pass
    return True


def _render_cursor_bgra(
    *,
    ring_progress: float = 0.0,
    status: str = "ok",
    label: str = "",
    opacity: float = 1.0,
) -> bytes:
    """Render anti-aliased electric-cyan NEXUS cursor + impact ring/reticle as premultiplied BGRA."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (_CANVAS_W, _CANVAS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = _HOTSPOT_X, _HOTSPOT_Y

    # Impact ring / error reticle
    if ring_progress > 0.0:
        fade = max(0.0, 1.0 - ring_progress)
        alpha = int(220 * fade * opacity)
        rad = int(8 + ring_progress * 28)
        if status in ("miss", "stale", "uipi"):
            col = (255, 72, 72, alpha) if status == "miss" else (255, 176, 32, alpha)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=3)
            s = 10
            draw.line([(cx - s, cy - s), (cx + s, cy + s)], fill=col, width=3)
            draw.line([(cx - s, cy + s), (cx + s, cy - s)], fill=col, width=3)
        else:
            col = (0, 229, 255, alpha) if status == "ok" else (64, 255, 160, alpha)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=col, width=3)
            draw.line([(cx - 10, cy), (cx + 10, cy)], fill=col, width=2)
            draw.line([(cx, cy - 10), (cx, cy + 10)], fill=col, width=2)

    # Electric-cyan arrow pointer
    a_fill = int(245 * opacity)
    arrow = [(cx, cy), (cx + 4, cy + 22), (cx + 10, cy + 16), (cx + 18, cy + 16)]
    draw.polygon(arrow, fill=(0, 229, 255, a_fill), outline=(10, 25, 45, a_fill))

    # Pill badge ("NEXUS" or status tag)
    tag = label or ("MISS" if status == "miss" else ("STALE" if status == "stale" else ("UIPI" if status == "uipi" else "NEXUS")))
    tag = tag[:16]
    try:
        font = ImageFont.truetype("segoeui.ttf", 11)
    except Exception:
        font = ImageFont.load_default()
    bx, by = cx + 14, cy + 18
    tb = draw.textbbox((0, 0), tag, font=font)
    pw, ph = (tb[2] - tb[0]) + 12, (tb[3] - tb[1]) + 6
    pill_bg = (180, 32, 48, int(230 * opacity)) if status in ("miss", "stale", "uipi") else (8, 28, 48, int(225 * opacity))
    pill_border = (255, 110, 110, a_fill) if status in ("miss", "stale", "uipi") else (0, 229, 255, a_fill)
    draw.rounded_rectangle([bx, by, bx + pw, by + ph], radius=6, fill=pill_bg, outline=pill_border, width=1)
    draw.text((bx + 6, by + 2), tag, fill=(240, 250, 255, a_fill), font=font)

    # Premultiply RGBA -> BGRA for Windows UpdateLayeredWindow (bottom-up DIB when biHeight < 0 is top-down)
    r, g, b, a = img.split()
    import numpy as np

    arr = np.dstack([
        (np.asarray(b, dtype=np.uint16) * np.asarray(a, dtype=np.uint16) // 255).astype(np.uint8),
        (np.asarray(g, dtype=np.uint16) * np.asarray(a, dtype=np.uint16) // 255).astype(np.uint8),
        (np.asarray(r, dtype=np.uint16) * np.asarray(a, dtype=np.uint16) // 255).astype(np.uint8),
        np.asarray(a, dtype=np.uint8),
    ])
    return arr.tobytes()


class AgentCursor:
    """Separate non-blocking Win32 layered cursor for Nexus actions."""

    def __init__(self) -> None:
        self.last_click_px: Optional[Tuple[int, int]] = None
        self._last_pos: Tuple[int, int] = (200, 200)
        self._cmd_q: "queue.Queue[Optional[Dict[str, Any]]]" = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._running = False
        self._hwnd: int = 0

    def _ensure_thread(self) -> bool:
        if not _is_enabled_in_config():
            return False
        with self._lock:
            if self._running and self._thread and self._thread.is_alive():
                return True
            self._running = True
            self._thread = threading.Thread(target=self._ui_loop, name="nexus-agent-cursor", daemon=True)
            self._thread.start()
            return True

    def show_move(self, x: int, y: int) -> None:
        if not self._ensure_thread():
            return
        self._cmd_q.put({"cmd": "move", "x": int(x), "y": int(y)})

    def show_click(self, x: int, y: int, status: str = "ok", label: str = "") -> None:
        self.last_click_px = (int(x), int(y))
        if not self._ensure_thread():
            return
        self._cmd_q.put({"cmd": "click", "x": int(x), "y": int(y), "status": status, "label": label})

    def show_drag(self, x1: int, y1: int, x2: int, y2: int) -> None:
        self.last_click_px = (int(x2), int(y2))
        if not self._ensure_thread():
            return
        self._cmd_q.put({"cmd": "drag", "x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2)})

    def hide(self) -> None:
        if self._running:
            self._cmd_q.put({"cmd": "hide"})

    def shutdown(self) -> None:
        self._running = False
        hwnd = self._hwnd
        if hwnd and sys.platform == "win32":
            try:
                u32 = ctypes.WinDLL("user32", use_last_error=True)
                u32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
                u32.PostMessageW.restype = wt.BOOL
                u32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE on UI thread
            except Exception:
                pass
        self._cmd_q.put(None)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None

    def _ui_loop(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class _WNDCLASSEXW(ctypes.Structure):
            _fields_ = [
                ("cbSize", wt.UINT),
                ("style", wt.UINT),
                ("lpfnWndProc", ctypes.c_void_p),
                ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int),
                ("hInstance", wt.HANDLE),
                ("hIcon", wt.HANDLE),
                ("hCursor", wt.HANDLE),
                ("hbrBackground", wt.HANDLE),
                ("lpszMenuName", wt.LPCWSTR),
                ("lpszClassName", wt.LPCWSTR),
                ("hIconSm", wt.HANDLE),
            ]

        wndproc_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wt.HANDLE
        user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.RegisterClassExW.argtypes = [ctypes.POINTER(_WNDCLASSEXW)]
        user32.RegisterClassExW.restype = wt.ATOM
        user32.CreateWindowExW.argtypes = [
            wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wt.HWND, wt.HANDLE, wt.HANDLE, ctypes.c_void_p,
        ]
        user32.CreateWindowExW.restype = wt.HWND
        user32.SetWindowDisplayAffinity.argtypes = [wt.HWND, wt.DWORD]
        user32.SetWindowDisplayAffinity.restype = wt.BOOL
        user32.GetDC.argtypes = [wt.HWND]
        user32.GetDC.restype = wt.HDC
        user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
        user32.ReleaseDC.restype = ctypes.c_int
        user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
        user32.ShowWindow.restype = wt.BOOL
        user32.DestroyWindow.argtypes = [wt.HWND]
        user32.DestroyWindow.restype = wt.BOOL
        user32.UpdateLayeredWindow.argtypes = [
            wt.HWND, wt.HDC, ctypes.POINTER(_POINT), ctypes.POINTER(_SIZE),
            wt.HDC, ctypes.POINTER(_POINT), wt.COLORREF, ctypes.POINTER(_BLENDFUNCTION), wt.DWORD,
        ]
        user32.UpdateLayeredWindow.restype = wt.BOOL
        user32.PeekMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT]
        user32.PeekMessageW.restype = wt.BOOL
        user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
        user32.GetMessageW.restype = wt.BOOL
        user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.PostMessageW.restype = wt.BOOL
        user32.IsWindow.argtypes = [wt.HWND]
        user32.IsWindow.restype = wt.BOOL
        user32.UnregisterClassW.argtypes = [wt.LPCWSTR, wt.HANDLE]
        user32.UnregisterClassW.restype = wt.BOOL
        user32.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
        user32.TranslateMessage.restype = wt.BOOL
        user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
        user32.DispatchMessageW.restype = ctypes.c_ssize_t
        gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
        gdi32.CreateCompatibleDC.restype = wt.HDC
        gdi32.DeleteDC.argtypes = [wt.HDC]
        gdi32.DeleteDC.restype = wt.BOOL
        gdi32.CreateDIBSection.argtypes = [
            wt.HDC, ctypes.POINTER(_BITMAPINFO), wt.UINT,
            ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD,
        ]
        gdi32.CreateDIBSection.restype = wt.HBITMAP
        gdi32.SelectObject.argtypes = [wt.HDC, wt.HANDLE]
        gdi32.SelectObject.restype = wt.HANDLE
        gdi32.DeleteObject.argtypes = [wt.HANDLE]
        gdi32.DeleteObject.restype = wt.BOOL

        @wndproc_type
        def _wnd_proc(hwnd, msg, wp, lp):
            return user32.DefWindowProcW(hwnd, msg, wp, lp)

        self._wnd_proc_ref = _wnd_proc
        hinst = kernel32.GetModuleHandleW(None)
        cls_name = f"NexusAgentCursor_{os.getpid()}_{id(self)}"
        wc = _WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(_WNDCLASSEXW)
        wc.lpfnWndProc = ctypes.cast(_wnd_proc, ctypes.c_void_p).value
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        user32.RegisterClassExW(ctypes.byref(wc))

        ex_style = _WS_EX_LAYERED | _WS_EX_TRANSPARENT | _WS_EX_TOPMOST | _WS_EX_NOACTIVATE | _WS_EX_TOOLWINDOW
        hwnd = user32.CreateWindowExW(ex_style, cls_name, "NexusAgentCursor", _WS_POPUP, 0, 0, _CANVAS_W, _CANVAS_H, None, None, hinst, None)
        if not hwnd:
            self._running = False
            return
        self._hwnd = hwnd
        try:
            user32.SetWindowDisplayAffinity(hwnd, _WDA_EXCLUDEFROMCAPTURE)
        except Exception:
            pass

        hdc_screen = user32.GetDC(0)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = _CANVAS_W
        bmi.bmiHeader.biHeight = -_CANVAS_H
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0  # BI_RGB
        bits_ptr = ctypes.c_void_p()
        hbmp = gdi32.CreateDIBSection(hdc_mem, ctypes.byref(bmi), 0, ctypes.byref(bits_ptr), None, 0)
        old_bmp = gdi32.SelectObject(hdc_mem, hbmp)

        def _paint(x: int, y: int, ring_progress: float = 0.0, status: str = "ok", label: str = "") -> None:
            if not hwnd or not user32.IsWindow(hwnd):
                return
            raw = _render_cursor_bgra(ring_progress=ring_progress, status=status, label=label)
            self._last_raw_buf = raw
            ctypes.memmove(bits_ptr, raw, len(raw))
            pt_dst = _POINT(int(x) - _HOTSPOT_X, int(y) - _HOTSPOT_Y)
            pt_src = _POINT(0, 0)
            sz = _SIZE(_CANVAS_W, _CANVAS_H)
            blend = _BLENDFUNCTION(_AC_SRC_OVER, 0, 255, _AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(hwnd, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz), hdc_mem, ctypes.byref(pt_src), 0, ctypes.byref(blend), _ULW_ALPHA)
            user32.ShowWindow(hwnd, _SW_SHOWNOACTIVATE)

        last_active_at = 0.0
        visible = False
        msg = wt.MSG()
        try:
            while self._running:
                while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
                try:
                    item = self._cmd_q.get(timeout=0.05)
                except queue.Empty:
                    if visible and (time.monotonic() - last_active_at) > 4.0:
                        user32.ShowWindow(hwnd, _SW_HIDE)
                        visible = False
                    continue
                if item is None:
                    break
                cmd = item.get("cmd")
                if cmd == "hide":
                    user32.ShowWindow(hwnd, _SW_HIDE)
                    visible = False
                    continue
                if cmd == "move":
                    tx, ty = item["x"], item["y"]
                    sx, sy = self._last_pos
                    for step in range(1, 7):
                        ix = int(sx + (tx - sx) * (step / 6.0))
                        iy = int(sy + (ty - sy) * (step / 6.0))
                        _paint(ix, iy)
                        time.sleep(0.018)
                    self._last_pos = (tx, ty)
                    visible = True
                    last_active_at = time.monotonic()
                elif cmd == "click":
                    tx, ty = item["x"], item["y"]
                    st = str(item.get("status") or "ok")
                    lbl = str(item.get("label") or "")
                    sx, sy = self._last_pos
                    for step in range(1, 6):
                        ix = int(sx + (tx - sx) * (step / 5.0))
                        iy = int(sy + (ty - sy) * (step / 5.0))
                        _paint(ix, iy, status=st, label=lbl)
                        time.sleep(0.016)
                    self._last_pos = (tx, ty)
                    frames = 8 if st == "ok" else 10
                    dur = 0.35 if st == "ok" else 0.55
                    for f in range(1, frames + 1):
                        _paint(tx, ty, ring_progress=f / frames, status=st, label=lbl)
                        time.sleep(dur / frames)
                    _paint(tx, ty, ring_progress=0.0, status="ok", label="")
                    visible = True
                    last_active_at = time.monotonic()
                elif cmd == "drag":
                    x1, y1, x2, y2 = item["x1"], item["y1"], item["x2"], item["y2"]
                    for step in range(1, 9):
                        ix = int(x1 + (x2 - x1) * (step / 8.0))
                        iy = int(y1 + (y2 - y1) * (step / 8.0))
                        _paint(ix, iy)
                        time.sleep(0.02)
                    self._last_pos = (x2, y2)
                    visible = True
                    last_active_at = time.monotonic()
        finally:
            try:
                if old_bmp:
                    gdi32.SelectObject(hdc_mem, old_bmp)
                if hbmp:
                    gdi32.DeleteObject(hbmp)
                if hdc_mem:
                    gdi32.DeleteDC(hdc_mem)
                if hdc_screen:
                    user32.ReleaseDC(0, hdc_screen)
                if hwnd and user32.IsWindow(hwnd):
                    user32.DestroyWindow(hwnd)
                user32.UnregisterClassW(cls_name, hinst)
            except Exception:
                pass
            self._hwnd = 0
            self._running = False


AgentCursorOverlay = AgentCursor


_AGENT_CURSOR: Optional[AgentCursor] = None
_CURSOR_LOCK = threading.Lock()


def get_agent_cursor() -> AgentCursor:
    """Return the singleton Skydive-style separate AgentCursor."""
    global _AGENT_CURSOR
    with _CURSOR_LOCK:
        if _AGENT_CURSOR is None:
            _AGENT_CURSOR = AgentCursor()
        return _AGENT_CURSOR
