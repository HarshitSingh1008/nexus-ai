"""Borderless per-pixel alpha floating living corner companion widget (Win32 layered)."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import logging
import math
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

logger = logging.getLogger("nexus.ui.corner_companion")

_WS_POPUP = 0x80000000
_WS_EX_LAYERED, _WS_EX_TOPMOST, _WS_EX_NOACTIVATE, _WS_EX_TOOLWINDOW = 0x80000, 0x8, 0x8000000, 0x80
_WDA_EXCLUDEFROMCAPTURE, _ULW_ALPHA, _AC_SRC_OVER, _AC_SRC_ALPHA = 0x11, 0x2, 0x0, 0x1
_SW_SHOWNOACTIVATE, _SW_HIDE = 4, 0

_THEME_PALETTES: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = {
    "cyber_cobalt": ((59, 130, 246), (56, 189, 248)),
    "crimson_sovereign": ((244, 63, 94), (251, 113, 133)),
    "stealth_obsidian": ((228, 228, 231), (161, 161, 170)),
}


class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte), ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class _SIZE(ctypes.Structure):
    _fields_ = [("cx", wt.LONG), ("cy", wt.LONG)]


class _POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


def compute_companion_position(rc_work: Tuple[int, int, int, int], size_px: int = 72) -> Tuple[int, int]:
    """Anchor companion cleanly in bottom-right of rcWork directly above Windows system tray."""
    left, top, right, bottom = rc_work
    return int(max(left, right - size_px - 18)), int(max(top, bottom - size_px - 14))


@dataclass
class CompanionState:
    brain_state: str = "STANDBY"
    mic_rms: float = 0.0
    speaker_rms: float = 0.0
    theme: str = "cyber_cobalt"
    visible: bool = False
    phase: float = 0.0
    ripple_until: float = 0.0
    ring_angles: Tuple[float, float, float, float] = field(default_factory=lambda: (0.0, 0.0, 0.0, 0.0))

    def step(self, dt: float = 0.033, now: Optional[float] = None) -> None:
        t = time.monotonic() if now is None else float(now)
        st = self.brain_state.upper()
        self.phase += dt * (4.2 if st == "THINKING" else 2.2)
        a0, a1, a2, a3 = self.ring_angles
        if st == "LISTENING":
            spd = 90.0 + self.mic_rms * 140.0
            self.ring_angles = ((a0 + spd * dt) % 360, (a1 - spd * 1.3 * dt) % 360, (a2 + spd * 1.6 * dt) % 360, (a3 - spd * 0.9 * dt) % 360)
        elif st == "SPEAKING":
            spd = 75.0 + self.speaker_rms * 160.0
            self.ring_angles = ((a0 + spd * dt) % 360, (a1 - spd * 1.2 * dt) % 360, (a2 + spd * 1.5 * dt) % 360, (a3 - spd * 1.1 * dt) % 360)
        elif st == "THINKING":
            self.ring_angles = ((a0 + 145 * dt) % 360, (a1 - 180 * dt) % 360, (a2 + 210 * dt) % 360, (a3 - 120 * dt) % 360)
        else:
            self.ring_angles = ((a0 + 18 * dt) % 360, (a1 - 24 * dt) % 360, (a2 + 30 * dt) % 360, (a3 - 15 * dt) % 360)
        if t > self.ripple_until:
            self.ripple_until = 0.0


def render_companion_bgra(size: int, comp: CompanionState, *, now: Optional[float] = None) -> bytes:
    """Render 4 concentric segmented tech-rings + radial T-spokes + living core with per-pixel alpha."""
    ss = size * 2
    img = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = ss // 2
    st = comp.brain_state.upper()
    c1, c2 = _THEME_PALETTES.get(comp.theme, _THEME_PALETTES["cyber_cobalt"])
    if st == "LISTENING":
        c2 = (125, 211, 252)
    elif st == "THINKING":
        c2 = (251, 146, 60)

    rms = comp.mic_rms if st == "LISTENING" else (comp.speaker_rms if st == "SPEAKING" else 0.0)
    pulse = 1.0 + 0.08 * math.sin(comp.phase) + min(0.22, rms * 0.34)
    glow_alpha = int(min(250, 165 + (75 if st != "STANDBY" else 0) + rms * 85))

    ar = int(ss * 0.44 * min(1.08, pulse))
    draw.ellipse([cx - ar, cy - ar, cx + ar, cy + ar], fill=(c1[0], c1[1], c1[2], 38 if st != "STANDBY" else 24))
    if st == "LISTENING":
        lr = int(ss * (0.46 + min(0.03, rms * 0.05)))
        draw.ellipse([cx - lr, cy - lr, cx + lr, cy + lr], outline=(224, 242, 254, int(180 + rms * 70)), width=2)
    elif st == "SPEAKING" and rms > 0.04:
        sr = int(ss * (0.38 + min(0.09, rms * 0.14)))
        draw.ellipse([cx - sr, cy - sr, cx + sr, cy + sr], outline=(c2[0], c2[1], c2[2], int(140 + rms * 100)), width=3)

    ring_specs = [
        (0.43, 5, [(0, 72), (96, 178), (202, 274), (298, 344)], comp.ring_angles[0], c1),
        (0.35, 4, [(18, 108), (132, 228), (256, 336)], comp.ring_angles[1], c2),
        (0.27, 3, [(0, 92), (120, 212), (242, 326)], comp.ring_angles[2], c1),
        (0.19, 3, [(24, 140), (168, 286), (310, 355)], comp.ring_angles[3], c2),
    ]
    for r_frac, width_px, arcs, rot, col in ring_specs:
        r = max(4, int(ss * r_frac * (1.0 + rms * 0.06)))
        bbox = [cx - r, cy - r, cx + r, cy + r]
        rgba = (col[0], col[1], col[2], glow_alpha)
        for s_deg, e_deg in arcs:
            draw.arc(bbox, start=s_deg + rot, end=e_deg + rot, fill=rgba, width=width_px)

    for idx in range(4):
        ang = math.radians(comp.ring_angles[0] + idx * 90.0 + 36.0)
        p0 = (int(cx + math.cos(ang) * ss * 0.19), int(cy + math.sin(ang) * ss * 0.19))
        p1 = (int(cx + math.cos(ang) * ss * 0.43), int(cy + math.sin(ang) * ss * 0.43))
        draw.line([p0, p1], fill=(c2[0], c2[1], c2[2], int(glow_alpha * 0.85)), width=2)

    core_r = max(4, int(ss * 0.11 * pulse))
    draw.ellipse([cx - core_r - 3, cy - core_r - 3, cx + core_r + 3, cy + core_r + 3], fill=(c2[0], c2[1], c2[2], 95))
    draw.ellipse([cx - core_r, cy - core_r, cx + core_r, cy + core_r], fill=(c2[0], c2[1], c2[2], 240), outline=(255, 255, 255, 210), width=2)

    t = time.monotonic() if now is None else float(now)
    if comp.ripple_until > t:
        frac = 1.0 - max(0.0, (comp.ripple_until - t) / 0.35)
        rr = int(ss * (0.20 + frac * 0.27))
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 255, 255, int(220 * (1.0 - frac))), width=3)

    out = img.resize((size, size), Image.Resampling.LANCZOS)
    r, g, b, a = out.split()
    a16 = np.asarray(a, dtype=np.uint16)
    return np.dstack([
        (np.asarray(b, dtype=np.uint16) * a16 // 255).astype(np.uint8),
        (np.asarray(g, dtype=np.uint16) * a16 // 255).astype(np.uint8),
        (np.asarray(r, dtype=np.uint16) * a16 // 255).astype(np.uint8),
        np.asarray(a, dtype=np.uint8),
    ]).tobytes()


class CornerCompanion:
    """Floating borderless layered Win32 corner companion widget."""

    def __init__(
        self,
        *,
        size_px: int = 72,
        on_left_click: Optional[Callable[[], None]] = None,
        on_open_fullscreen: Optional[Callable[[], None]] = None,
        on_test_voice: Optional[Callable[[], None]] = None,
        on_close_app: Optional[Callable[[], None]] = None,
    ) -> None:
        self.size_px = max(48, int(size_px))
        self.state = CompanionState()
        self.on_left_click, self.on_open_fullscreen = on_left_click, on_open_fullscreen
        self.on_test_voice, self.on_close_app = on_test_voice, on_close_app
        self._lock, self._thread, self._ws_thread, self._running, self._hwnd, self._wnd_proc_ref = threading.Lock(), None, None, False, 0, None

    def show(self) -> None:
        with self._lock:
            self.state.visible = True
        self._ensure_thread()

    def hide(self) -> None:
        with self._lock:
            self.state.visible = False

    def apply_ws_payload(self, data: Dict[str, Any]) -> None:
        """Update companion state immediately from raw state, audio, or system_telemetry WS frames."""
        mtype = str(data.get("type") or "")
        if mtype == "state" and (data.get("value") or data.get("state")):
            raw = str(data.get("value") or data.get("state")).lower()
            mapped = "STANDBY" if raw == "idle" else raw.upper()
            self.update_telemetry(brain_state=mapped)
        elif mtype == "audio":
            lvl = max(0.0, min(1.0, float(data.get("level") or 0.0)))
            if data.get("source") == "mic":
                self.update_telemetry(mic_rms=lvl)
            else:
                self.update_telemetry(speaker_rms=lvl)
        elif mtype == "system_telemetry":
            rms = data.get("audio_rms") or {}
            self.update_telemetry(
                brain_state=str(data.get("brain_state") or "STANDBY"),
                mic_rms=float(rms.get("mic") or 0.0),
                speaker_rms=float(rms.get("speaker") or 0.0),
            )

    def update_telemetry(self, *, brain_state: Optional[str] = None, mic_rms: Optional[float] = None, speaker_rms: Optional[float] = None, theme: Optional[str] = None) -> None:
        with self._lock:
            if brain_state:
                self.state.brain_state = str(brain_state).upper()
            if mic_rms is not None:
                self.state.mic_rms = max(0.0, min(1.0, float(mic_rms)))
            if speaker_rms is not None:
                self.state.speaker_rms = max(0.0, min(1.0, float(speaker_rms)))
            if theme:
                self.state.theme = str(theme)

    def handle_left_click(self) -> None:
        with self._lock:
            self.state.ripple_until = time.monotonic() + 0.35
        if self.on_left_click:
            self.on_left_click()

    def handle_menu_action(self, cmd_id: int) -> None:
        if cmd_id == 1001 and self.on_open_fullscreen:
            self.on_open_fullscreen()
        elif cmd_id == 1002:
            self.handle_left_click()
        elif cmd_id == 1003 and self.on_test_voice:
            self.on_test_voice()
        elif cmd_id == 1004 and self.on_close_app:
            self.on_close_app()

    def shutdown(self) -> None:
        self._running = False
        for th in (self._thread, self._ws_thread):
            if th and th.is_alive():
                th.join(timeout=1.5)
        self._thread = None
        self._ws_thread = None

    def _ensure_thread(self) -> None:
        if sys.platform != "win32" or os.environ.get("NEXUS_HEADLESS_COMPANION") == "1":
            return
        with self._lock:
            if not (self._running and self._thread and self._thread.is_alive()):
                self._running = True
                self._thread = threading.Thread(target=self._ui_loop, name="nexus-corner-companion", daemon=True)
                self._thread.start()
            if not (self._ws_thread and self._ws_thread.is_alive()):
                self._ws_thread = threading.Thread(target=self._ws_listener_loop, name="nexus-companion-ws", daemon=True)
                self._ws_thread.start()

    def _ws_listener_loop(self) -> None:
        """Direct read-only WS listener so minimized WebView2 throttling never delays corner feedback."""
        while self._running:
            if not self.state.visible:
                time.sleep(0.2)
                continue
            try:
                import websockets.sync.client as ws_sync
                with ws_sync.connect("ws://127.0.0.1:8765/nexus/overlay", open_timeout=1.5, close_timeout=0.5) as conn:
                    while self._running and self.state.visible:
                        try:
                            raw = conn.recv(timeout=0.5)
                        except TimeoutError:
                            continue
                        if isinstance(raw, str):
                            self.apply_ws_payload(json.loads(raw))
            except Exception:
                time.sleep(0.8)

    def _ui_loop(self) -> None:
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        g32 = ctypes.WinDLL("gdi32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class _WNDCLASSEXW(ctypes.Structure):
            _fields_ = [
                ("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", ctypes.c_void_p),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HANDLE),
                ("hIcon", wt.HANDLE), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HANDLE),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HANDLE),
            ]

        wndproc_t = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        k32.GetModuleHandleW.argtypes, k32.GetModuleHandleW.restype = [wt.LPCWSTR], wt.HANDLE
        u32.DefWindowProcW.argtypes, u32.DefWindowProcW.restype = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM], ctypes.c_ssize_t
        u32.RegisterClassExW.argtypes, u32.RegisterClassExW.restype = [ctypes.POINTER(_WNDCLASSEXW)], wt.ATOM
        u32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.HANDLE, wt.HANDLE, ctypes.c_void_p]
        u32.CreateWindowExW.restype = wt.HWND
        u32.SetWindowDisplayAffinity.argtypes, u32.SetWindowDisplayAffinity.restype = [wt.HWND, wt.DWORD], wt.BOOL
        u32.SystemParametersInfoW.argtypes, u32.SystemParametersInfoW.restype = [wt.UINT, wt.UINT, ctypes.c_void_p, wt.UINT], wt.BOOL
        u32.GetDC.argtypes, u32.GetDC.restype = [wt.HWND], wt.HDC
        u32.ReleaseDC.argtypes, u32.ReleaseDC.restype = [wt.HWND, wt.HDC], ctypes.c_int
        u32.ShowWindow.argtypes, u32.ShowWindow.restype = [wt.HWND, ctypes.c_int], wt.BOOL
        u32.DestroyWindow.argtypes, u32.DestroyWindow.restype = [wt.HWND], wt.BOOL
        u32.UpdateLayeredWindow.argtypes = [wt.HWND, wt.HDC, ctypes.POINTER(_POINT), ctypes.POINTER(_SIZE), wt.HDC, ctypes.POINTER(_POINT), wt.COLORREF, ctypes.POINTER(_BLENDFUNCTION), wt.DWORD]
        u32.UpdateLayeredWindow.restype = wt.BOOL
        u32.PeekMessageW.argtypes, u32.PeekMessageW.restype = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT], wt.BOOL
        u32.TranslateMessage.argtypes, u32.TranslateMessage.restype = [ctypes.POINTER(wt.MSG)], wt.BOOL
        u32.DispatchMessageW.argtypes, u32.DispatchMessageW.restype = [ctypes.POINTER(wt.MSG)], ctypes.c_ssize_t
        u32.GetCursorPos.argtypes, u32.GetCursorPos.restype = [ctypes.POINTER(_POINT)], wt.BOOL
        u32.CreatePopupMenu.argtypes, u32.CreatePopupMenu.restype = [], wt.HMENU
        u32.AppendMenuW.argtypes, u32.AppendMenuW.restype = [wt.HMENU, wt.UINT, wt.UINT, wt.LPCWSTR], wt.BOOL
        u32.TrackPopupMenuEx.argtypes, u32.TrackPopupMenuEx.restype = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, wt.HWND, ctypes.c_void_p], ctypes.c_int
        u32.DestroyMenu.argtypes, u32.DestroyMenu.restype = [wt.HMENU], wt.BOOL
        u32.SetForegroundWindow.argtypes, u32.SetForegroundWindow.restype = [wt.HWND], wt.BOOL
        u32.UnregisterClassW.argtypes, u32.UnregisterClassW.restype = [wt.LPCWSTR, wt.HANDLE], wt.BOOL
        g32.CreateCompatibleDC.argtypes, g32.CreateCompatibleDC.restype = [wt.HDC], wt.HDC
        g32.DeleteDC.argtypes, g32.DeleteDC.restype = [wt.HDC], wt.BOOL
        g32.CreateDIBSection.argtypes, g32.CreateDIBSection.restype = [wt.HDC, ctypes.POINTER(_BITMAPINFO), wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD], wt.HBITMAP
        g32.SelectObject.argtypes, g32.SelectObject.restype = [wt.HDC, wt.HANDLE], wt.HANDLE
        g32.DeleteObject.argtypes, g32.DeleteObject.restype = [wt.HANDLE], wt.BOOL

        @wndproc_t
        def _wnd_proc(hwnd_cb, msg_cb, wp, lp):
            if msg_cb == 0x0202:
                threading.Thread(target=self.handle_left_click, daemon=True).start()
                return 0
            if msg_cb == 0x0205:
                menu = u32.CreatePopupMenu()
                if menu:
                    is_act = self.state.brain_state in ("LISTENING", "SPEAKING", "THINKING")
                    u32.AppendMenuW(menu, 0x0, 1001, "Open Fullscreen")
                    u32.AppendMenuW(menu, 0x0, 1002, "Stop Listening" if is_act else "Start Listening")
                    u32.AppendMenuW(menu, 0x0, 1003, "Test Voice")
                    u32.AppendMenuW(menu, 0x800, 0, None)
                    u32.AppendMenuW(menu, 0x0, 1004, "Close Nexus AI")
                    pt = _POINT()
                    u32.GetCursorPos(ctypes.byref(pt))
                    u32.SetForegroundWindow(hwnd_cb)
                    cmd = u32.TrackPopupMenuEx(menu, 0x120, pt.x, pt.y, hwnd_cb, None)
                    u32.DestroyMenu(menu)
                    if cmd:
                        threading.Thread(target=self.handle_menu_action, args=(int(cmd),), daemon=True).start()
                return 0
            if msg_cb == 0x0010:
                u32.DestroyWindow(hwnd_cb)
                return 0
            return u32.DefWindowProcW(hwnd_cb, msg_cb, wp, lp)

        self._wnd_proc_ref = _wnd_proc
        hinst = k32.GetModuleHandleW(None)
        cls_name = f"NexusCornerCompanion_{os.getpid()}_{id(self)}"
        wc = _WNDCLASSEXW(cbSize=ctypes.sizeof(_WNDCLASSEXW), lpfnWndProc=ctypes.cast(_wnd_proc, ctypes.c_void_p).value, hInstance=hinst, lpszClassName=cls_name)
        if not u32.RegisterClassExW(ctypes.byref(wc)):
            self._running = False
            return
        sz_px = self.size_px
        hwnd = u32.CreateWindowExW(_WS_EX_LAYERED | _WS_EX_TOPMOST | _WS_EX_NOACTIVATE | _WS_EX_TOOLWINDOW, cls_name, "NexusCompanion", _WS_POPUP, 0, 0, sz_px, sz_px, None, None, hinst, None)
        if not hwnd:
            u32.UnregisterClassW(cls_name, hinst)
            self._running = False
            return
        self._hwnd = hwnd
        try:
            u32.SetWindowDisplayAffinity(hwnd, _WDA_EXCLUDEFROMCAPTURE)
        except Exception:
            pass
        hdc_scr = u32.GetDC(None)
        hdc_mem = g32.CreateCompatibleDC(hdc_scr)
        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize, bmi.bmiHeader.biWidth, bmi.bmiHeader.biHeight, bmi.bmiHeader.biPlanes, bmi.bmiHeader.biBitCount = ctypes.sizeof(_BITMAPINFOHEADER), sz_px, -sz_px, 1, 32
        bits = ctypes.c_void_p()
        hbmp = g32.CreateDIBSection(hdc_mem, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        old_bmp = g32.SelectObject(hdc_mem, hbmp) if hbmp else None
        msg, rect, shown = wt.MSG(), wt.RECT(), False
        try:
            while self._running:
                while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    u32.TranslateMessage(ctypes.byref(msg))
                    u32.DispatchMessageW(ctypes.byref(msg))
                with self._lock:
                    vis = self.state.visible
                    raw = render_companion_bgra(sz_px, self.state) if vis else b""
                    if vis:
                        self.state.step(0.033)
                if vis and bits.value and raw:
                    u32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0)
                    px, py = compute_companion_position((rect.left, rect.top, rect.right, rect.bottom), sz_px)
                    ctypes.memmove(bits.value, raw, len(raw))
                    pt_dst, pt_src, sz = _POINT(px, py), _POINT(0, 0), _SIZE(sz_px, sz_px)
                    blend = _BLENDFUNCTION(_AC_SRC_OVER, 0, 255, _AC_SRC_ALPHA)
                    u32.UpdateLayeredWindow(hwnd, hdc_scr, ctypes.byref(pt_dst), ctypes.byref(sz), hdc_mem, ctypes.byref(pt_src), 0, ctypes.byref(blend), _ULW_ALPHA)
                    if not shown:
                        u32.ShowWindow(hwnd, _SW_SHOWNOACTIVATE)
                        shown = True
                elif shown:
                    u32.ShowWindow(hwnd, _SW_HIDE)
                    shown = False
                time.sleep(0.033 if vis else 0.1)
        finally:
            if old_bmp:
                g32.SelectObject(hdc_mem, old_bmp)
            if hbmp:
                g32.DeleteObject(hbmp)
            if hdc_mem:
                g32.DeleteDC(hdc_mem)
            if hdc_scr:
                u32.ReleaseDC(None, hdc_scr)
            if hwnd:
                u32.DestroyWindow(hwnd)
            u32.UnregisterClassW(cls_name, hinst)
            self._hwnd, self._running = 0, False


def send_ws_action(payload: Dict[str, Any], ws_url: str = "ws://127.0.0.1:8765/nexus/overlay") -> None:
    """Best-effort fire-and-forget WS message from corner companion to backend."""
    def _send() -> None:
        try:
            import websockets.sync.client as ws_sync
            with ws_sync.connect(ws_url, open_timeout=1.0, close_timeout=0.5) as conn:
                conn.send(json.dumps(payload))
        except Exception:
            pass
    threading.Thread(target=_send, daemon=True).start()
