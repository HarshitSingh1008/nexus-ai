"""Unified single-window non-blocking, capture-excluded Win32 Skydive overlay."""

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
from typing import Any, Dict, List, Optional, Tuple

from nexus_ui.cursor_controller import CursorController, cubic_bezier_arc, hit_test_annotation_hover
from nexus_ui.overlay_renderer import render_cursor_bgra, render_fullscreen_overlay_bgra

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
_ACTIVE_WNDPROCS: Dict[int, Any] = {}
_CURSOR_SPEED_MS = {"slow": 320, "normal": 120, "fast": 55, "instant": 0}


class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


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


def _config_path() -> Path:
    return Path(os.path.expanduser("~")) / ".nexus_ai" / "overlay_config.json"


def _load_overlay_cfg() -> Dict[str, Any]:
    try:
        p = _config_path()
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _is_enabled_in_config() -> bool:
    if os.environ.get("NEXUS_AGENT_CURSOR", "").strip() in ("0", "false", "False", "no"):
        return False
    if sys.platform != "win32":
        return False
    if _load_overlay_cfg().get("agent_cursor_enabled") is False:
        return False
    return True


class AgentCursor:
    """Unified single-window Win32 layered Skydive overlay (cursor, Ink, border, captions, banner)."""

    def __init__(self) -> None:
        self.last_click_px: Optional[Tuple[int, int]] = None
        self._last_pos: Tuple[int, int] = (200, 200)
        self._cmd_q: "queue.Queue[Optional[Dict[str, Any]]]" = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()
        self._running = False
        self._hwnd: int = 0
        self._wnd_proc_ref: Any = None
        self._last_raw_buf: Optional[bytes] = None
        self._rolling_captions: Dict[str, Dict[str, Any]] = {}
        self._safety_card: Optional[Any] = None

        cfg = _load_overlay_cfg()
        self._ctrl = CursorController()
        self._ctrl.configure(
            pointer_mode=str(cfg.get("cursor_mode") or "agent_cursor"),
            speed_tier=str(cfg.get("cursor_speed") or "balanced"),
            accent_preset=str(cfg.get("cursor_accent") or "sovereign_crimson"),
        )
        self._cursor_speed: str = self._ctrl.speed_tier
        theme_border = {
            "cyber_cobalt": "#38BDF8",
            "crimson_sovereign": "#F43F5E",
            "stealth_obsidian": "#E4E4E7",
            "obsidian_crimson": "#F43F5E",
            "stealth_monochrome": "#E4E4E7",
        }.get(str(cfg.get("hud_theme") or "cyber_cobalt"), "#38BDF8")
        self._style: Dict[str, Any] = {
            "text_color": str(cfg.get("caption_text_color") or "#F4F4F5"),
            "bg_color": str(cfg.get("caption_bg_color") or "#09090B"),
            "border_color": theme_border,
            "font_size": int(cfg.get("caption_font_size") or 13),
        }
        self._annotations: List[Dict[str, Any]] = []
        self._border_enabled_by_config: bool = bool(cfg.get("overlay_border_enabled", False))
        self._active_border: bool = False
        self._caption: Optional[Dict[str, Any]] = None
        self._subtitle: Optional[Dict[str, Any]] = None
        self._banner: Optional[Dict[str, Any]] = None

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

    def _steps_and_delay(self) -> Tuple[int, float]:
        glide_ms, _settle_ms = self._ctrl.speed_timings_ms()
        if glide_ms <= 0:
            return 1, 0.0
        steps = 8 if glide_ms >= 180 else 5
        return steps, (glide_ms / 1000.0) / steps

    def set_cursor_speed(self, speed: str) -> str:
        self._ctrl.configure(speed_tier=speed)
        self._cursor_speed = self._ctrl.speed_tier
        return self._cursor_speed

    def apply_hud_config(self, *, cursor_mode: Optional[str] = None, cursor_speed: Optional[str] = None, cursor_accent: Optional[str] = None) -> None:
        self._ctrl.configure(pointer_mode=cursor_mode, speed_tier=cursor_speed, accent_preset=cursor_accent)
        self._cursor_speed = self._ctrl.speed_tier

    def set_mode_border(self, mode: str) -> None:
        colors = {"voice": "#E2E8F0", "thinking": "#E11D48", "ink": "#10B981"}
        if mode in colors:
            self.set_active_border(True, color=colors[mode])
        else:
            self.set_active_border(False)

    def show_typing_anchor(self, x: int, y: int) -> None:
        ax, ay = self._ctrl.enter_typing_anchor(x, y)
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "move", "x": ax, "y": ay, "label": "Typing…"})

    def show_scroll(self, x: int, y: int, direction: str = "down") -> None:
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "scroll", "x": int(x), "y": int(y), "dir": direction})

    def complete_turn(self) -> None:
        self._ctrl.complete_turn()

    def hard_stop(self) -> None:
        self._ctrl.hard_stop()
        self.set_active_border(False)
        self.hide()

    def update_caption_style(
        self,
        *,
        text_color: Optional[str] = None,
        bg_color: Optional[str] = None,
        border_color: Optional[str] = None,
        font_size: Optional[int] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if text_color:
                self._style["text_color"] = str(text_color)
            if bg_color:
                self._style["bg_color"] = str(bg_color)
            if border_color:
                self._style["border_color"] = str(border_color)
            if font_size is not None:
                self._style["font_size"] = max(10, min(28, int(font_size)))
            res = dict(self._style, cursor_speed=self._cursor_speed, active_border=self._active_border)
        if self._running:
            self._cmd_q.put({"cmd": "refresh"})
        return res

    def set_active_border(self, enabled: bool, color: Optional[str] = None, *, force: bool = False) -> None:
        eff = bool(enabled) if (force or getattr(self, "_border_enabled_by_config", False)) else False
        with self._lock:
            self._active_border = eff
            if color:
                self._style["border_color"] = str(color)
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "refresh"})

    def add_annotation(
        self,
        *,
        shape: str = "circle",
        x: int = 0,
        y: int = 0,
        x2: Optional[int] = None,
        y2: Optional[int] = None,
        radius: int = 32,
        label: str = "",
        color: str = "#00E5FF",
        duration_s: float = 12.0,
    ) -> Dict[str, Any]:
        ann = {
            "shape": str(shape or "circle").lower(),
            "x": int(x),
            "y": int(y),
            "x2": int(x2) if x2 is not None else None,
            "y2": int(y2) if y2 is not None else None,
            "radius": max(8, int(radius or 32)),
            "label": str(label or ""),
            "color": str(color or "#00E5FF"),
            "expires_at": time.monotonic() + max(0.5, float(duration_s or 12.0)),
        }
        with self._lock:
            self._annotations.append(ann)
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "refresh"})
        return ann

    def clear_annotations(self) -> None:
        with self._lock:
            self._annotations.clear()
        if self._running:
            self._cmd_q.put({"cmd": "refresh"})

    def get_active_annotations(self) -> List[Dict[str, Any]]:
        now = time.monotonic()
        with self._lock:
            self._annotations = [a for a in self._annotations if a.get("expires_at", 0.0) > now]
            return [dict(a) for a in self._annotations]

    def show_thought_pill(self, text: str, duration_s: float = 4.0) -> None:
        with self._lock:
            self._caption = {"text": str(text or ""), "expires_at": time.monotonic() + max(0.5, float(duration_s))}
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "refresh"})

    def show_reply_caption(self, text: str, duration_s: float = 6.0) -> None:
        self.show_thought_pill(text, duration_s=duration_s)

    def prewarm(self) -> bool:
        """Pre-create the layered cursor/overlay HWNDs so the first action glides immediately."""
        return self._ensure_thread()

    def set_subtitle(
        self,
        speaker: str,
        text: str,
        *,
        action_badge: str = "",
        is_final: bool = False,
        reset: bool = False,
    ) -> None:
        """Show a multi-line spoken subtitle in the capture-excluded native overlay."""
        raw_text = str(text or "")
        if not raw_text.strip():
            return
        now = time.time()
        spk = str(speaker or "nexus")
        with self._lock:
            prev = self._subtitle
            if (
                not reset
                and prev is not None
                and prev.get("speaker") == spk
                and not prev.get("is_final")
                and float(prev.get("expires_at") or 0.0) > now
            ):
                combined = (str(prev.get("text") or "") + raw_text)[:1200]
            else:
                combined = (raw_text.strip() if is_final else raw_text.lstrip())[:1200]
            self._subtitle = {
                "speaker": spk,
                "text": combined,
                "action_badge": str(action_badge or prev.get("action_badge", "") if (not reset and prev) else action_badge)[:20],
                "is_final": bool(is_final),
                "expires_at": now + (9.5 if is_final else 8.0),
            }
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "refresh"})

    def set_rolling_caption(
        self,
        speaker: str,
        text: str,
        *,
        badge: str = "",
        transcript_id: str = "",
        is_final: bool = False,
        reset: bool = False,
    ) -> None:
        """Update concurrent YOU / NEXUS rolling caption with optional micro action badge."""
        raw_text = str(text or "")
        if not raw_text.strip():
            return
        now = time.time()
        spk = "user" if str(speaker or "").lower() == "user" else "nexus"
        with self._lock:
            prev = self._rolling_captions.get(spk)
            if (
                not reset
                and prev is not None
                and float(prev.get("expires_at") or 0.0) > now
                and (not transcript_id or prev.get("transcript_id") == transcript_id)
            ):
                combined = (str(prev.get("text") or "") + raw_text)[:800]
            else:
                combined = raw_text.strip()[:800]
            self._rolling_captions[spk] = {
                "speaker": spk,
                "text": combined,
                "badge": str(badge or (prev.get("badge", "") if (not reset and prev) else ""))[:24],
                "transcript_id": transcript_id,
                "is_final": bool(is_final),
                "expires_at": now + 9.5,
            }
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "refresh"})

    def get_rolling_captions(self) -> Dict[str, Dict[str, Any]]:
        now = time.time()
        with self._lock:
            return {
                k: dict(v)
                for k, v in self._rolling_captions.items()
                if float(v.get("expires_at") or 0.0) > now and v.get("text")
            }

    def show_safety_card(self, card: Any) -> None:
        with self._lock:
            self._safety_card = card
        if self._ensure_thread():
            self._cmd_q.put({"cmd": "refresh"})

    def get_safety_card(self) -> Optional[Any]:
        with self._lock:
            return self._safety_card

    def clear_safety_card(self) -> None:
        with self._lock:
            self._safety_card = None
        if self._running:
            self._cmd_q.put({"cmd": "refresh"})

    def clear_subtitle(self) -> None:
        with self._lock:
            self._subtitle = None
        if self._running:
            self._cmd_q.put({"cmd": "refresh"})

    def run_pre_action_countdown(self, label: str, duration_s: float = 3.0) -> Dict[str, Any]:
        """Show a cancellable pre-action countdown banner; returns {proceed, cancelled_by_user}."""
        from nexus_tools.automation_guard import get_cursor_pos, guard_check_abort

        dur = max(0.1, float(duration_s or 3.0))
        t0 = time.monotonic()
        start_pos = get_cursor_pos()
        use_ui = self._ensure_thread()
        try:
            while True:
                elapsed = time.monotonic() - t0
                rem = max(0.0, dur - elapsed)
                if guard_check_abort():
                    return {"proceed": False, "cancelled_by_user": True, "elapsed_s": round(elapsed, 3), "reason": "Escx2 abort"}
                cur_pos = get_cursor_pos()
                if start_pos and cur_pos:
                    if abs(cur_pos[0] - start_pos[0]) > 45 or abs(cur_pos[1] - start_pos[1]) > 45:
                        return {"proceed": False, "cancelled_by_user": True, "elapsed_s": round(elapsed, 3), "reason": "Mouse moved"}
                if rem <= 0.0:
                    return {"proceed": True, "cancelled_by_user": False, "elapsed_s": round(elapsed, 3)}
                with self._lock:
                    self._banner = {"label": str(label), "remaining_s": rem, "fraction": rem / dur}
                if use_ui:
                    self._cmd_q.put({"cmd": "refresh"})
                time.sleep(0.05)
        finally:
            with self._lock:
                self._banner = None
            if use_ui:
                self._cmd_q.put({"cmd": "refresh"})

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
                u32.PostMessageW(wt.HWND(hwnd), 0x0010, 0, 0)
            except Exception:
                pass
        self._cmd_q.put(None)
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None

    def _has_fullscreen_layers(self) -> bool:
        now = time.monotonic()
        with self._lock:
            self._annotations = [a for a in self._annotations if a.get("expires_at", 0.0) > now]
            if self._caption and self._caption.get("expires_at", 0.0) <= now:
                self._caption = None
            if self._subtitle and self._subtitle.get("expires_at", 0.0) <= time.time():
                self._subtitle = None
            return bool(self._annotations or self._active_border or self._caption or self._subtitle or self._banner)

    def _ui_loop(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class _WNDCLASSEXW(ctypes.Structure):
            _fields_ = [
                ("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", ctypes.c_void_p),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HANDLE),
                ("hIcon", wt.HANDLE), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HANDLE),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HANDLE),
            ]

        wndproc_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
        kernel32.GetModuleHandleW.restype = wt.HANDLE
        user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.RegisterClassExW.argtypes = [ctypes.POINTER(_WNDCLASSEXW)]
        user32.RegisterClassExW.restype = wt.ATOM
        user32.CreateWindowExW.argtypes = [
            wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wt.HWND, wt.HANDLE, wt.HANDLE, ctypes.c_void_p,
        ]
        user32.CreateWindowExW.restype = wt.HWND
        user32.SetWindowDisplayAffinity.argtypes = [wt.HWND, wt.DWORD]
        user32.SetWindowDisplayAffinity.restype = wt.BOOL
        user32.GetSystemMetrics.argtypes = [ctypes.c_int]
        user32.GetSystemMetrics.restype = ctypes.c_int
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
        user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.PostMessageW.restype = wt.BOOL
        user32.PostQuitMessage.argtypes = [ctypes.c_int]
        user32.PostQuitMessage.restype = None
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
            wt.HDC, ctypes.POINTER(_BITMAPINFO), wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD,
        ]
        gdi32.CreateDIBSection.restype = wt.HBITMAP
        gdi32.SelectObject.argtypes = [wt.HDC, wt.HANDLE]
        gdi32.SelectObject.restype = wt.HANDLE
        gdi32.DeleteObject.argtypes = [wt.HANDLE]
        gdi32.DeleteObject.restype = wt.BOOL

        @wndproc_type
        def _wnd_proc(hwnd_cb, msg_cb, wp, lp):
            if msg_cb == 0x0010:
                user32.DestroyWindow(hwnd_cb)
                return 0
            if msg_cb == 0x0002:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd_cb, msg_cb, wp, lp)

        self._wnd_proc_ref = _wnd_proc
        _ACTIVE_WNDPROCS[id(self)] = _wnd_proc
        hinst = kernel32.GetModuleHandleW(None)
        cls_name = f"NexusAgentCursor_{os.getpid()}_{id(self)}"
        wc = _WNDCLASSEXW(
            cbSize=ctypes.sizeof(_WNDCLASSEXW),
            lpfnWndProc=ctypes.cast(_wnd_proc, ctypes.c_void_p).value,
            hInstance=hinst,
            lpszClassName=cls_name,
        )
        if not user32.RegisterClassExW(ctypes.byref(wc)):
            _ACTIVE_WNDPROCS.pop(id(self), None)
            self._running = False
            return

        ex_style = _WS_EX_LAYERED | _WS_EX_TRANSPARENT | _WS_EX_TOPMOST | _WS_EX_NOACTIVATE | _WS_EX_TOOLWINDOW
        hwnd = user32.CreateWindowExW(ex_style, cls_name, "NexusAgentCursor", _WS_POPUP, 0, 0, _CANVAS_W, _CANVAS_H, None, None, hinst, None)
        hwnd_cursor = user32.CreateWindowExW(ex_style, cls_name, "NexusSkydivePointer", _WS_POPUP, 0, 0, _CANVAS_W, _CANVAS_H, None, None, hinst, None)
        if not hwnd:
            if hwnd_cursor:
                user32.DestroyWindow(hwnd_cursor)
            user32.UnregisterClassW(cls_name, hinst)
            _ACTIVE_WNDPROCS.pop(id(self), None)
            self._running = False
            return
        self._hwnd = hwnd
        for h_target in (hwnd, hwnd_cursor):
            if h_target:
                try:
                    user32.SetWindowDisplayAffinity(h_target, _WDA_EXCLUDEFROMCAPTURE)
                except Exception:
                    pass

        hdc_screen = user32.GetDC(None)
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen) if hdc_screen else None
        hdc_cur = gdi32.CreateCompatibleDC(hdc_screen) if hdc_screen else None
        dib_state: Dict[str, Any] = {"w": 0, "h": 0, "hbmp": None, "old": None, "bits": ctypes.c_void_p()}
        cur_dib: Dict[str, Any] = {"w": 0, "h": 0, "hbmp": None, "old": None, "bits": ctypes.c_void_p()}

        def _ensure_dib_target(target_dib: Dict[str, Any], target_hdc: Any, tw: int, th: int) -> bool:
            if not hdc_screen or not target_hdc:
                return False
            if target_dib["w"] == tw and target_dib["h"] == th and target_dib["hbmp"] and target_dib["bits"].value:
                return True
            if target_dib["old"] and target_hdc:
                gdi32.SelectObject(target_hdc, target_dib["old"])
                target_dib["old"] = None
            if target_dib["hbmp"]:
                gdi32.DeleteObject(target_dib["hbmp"])
                target_dib["hbmp"] = None
            bmi = _BITMAPINFO()
            bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
            bmi.bmiHeader.biWidth = tw
            bmi.bmiHeader.biHeight = -th
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            bits = ctypes.c_void_p()
            hbmp = gdi32.CreateDIBSection(target_hdc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
            if not hbmp or not bits.value:
                if hbmp:
                    gdi32.DeleteObject(hbmp)
                return False
            target_dib.update({"w": tw, "h": th, "hbmp": hbmp, "old": gdi32.SelectObject(target_hdc, hbmp), "bits": bits})
            return True

        def _paint_overlay() -> None:
            if not self._running or not hwnd or not user32.IsWindow(hwnd):
                return
            if not self._has_fullscreen_layers():
                user32.ShowWindow(hwnd, _SW_HIDE)
                return
            accent = self._ctrl.accent_hex()
            tw = max(320, int(user32.GetSystemMetrics(0) or 1920))
            th = max(240, int(user32.GetSystemMetrics(1) or 1080))
            if not _ensure_dib_target(dib_state, hdc_mem, tw, th):
                return
            with self._lock:
                anns = list(self._annotations)
                border = self._active_border
                bcol = str(self._style.get("border_color") or accent)
                cap = dict(self._caption) if self._caption else None
                sub = dict(self._subtitle) if self._subtitle else None
                scard = self._safety_card
                st = dict(self._style)
                ban = dict(self._banner) if self._banner else None
            rcaps = self.get_rolling_captions() if self._rolling_captions else None
            hov_idx = None
            try:
                pt = wt.POINT()
                if user32.GetCursorPos(ctypes.byref(pt)):
                    hov_idx = hit_test_annotation_hover(pt.x, pt.y, anns)
            except Exception:
                pass
            raw = render_fullscreen_overlay_bgra(
                tw, th, cursor_pos=None, annotations=anns, hovered_ann_idx=hov_idx,
                active_border=border, border_color=bcol, caption=cap, subtitle=sub, style=st, banner=ban,
                rolling_captions=rcaps, safety_card=scard,
            )
            ctypes.memmove(dib_state["bits"].value, raw, len(raw))
            pt_dst, pt_src, sz = _POINT(0, 0), _POINT(0, 0), _SIZE(tw, th)
            blend = _BLENDFUNCTION(_AC_SRC_OVER, 0, 255, _AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(hwnd, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz), hdc_mem, ctypes.byref(pt_src), 0, ctypes.byref(blend), _ULW_ALPHA)
            user32.ShowWindow(hwnd, _SW_SHOWNOACTIVATE)

        def _paint(
            x: Optional[int], y: Optional[int], ring_progress: float = 0.0, status: str = "ok",
            label: str = "", opacity: float = 1.0, scale: float = 1.0, scroll_dir: str = "",
            drag_start: Optional[Tuple[int, int]] = None,
        ) -> None:
            target_h = hwnd_cursor if (hwnd_cursor and user32.IsWindow(hwnd_cursor)) else hwnd
            if not self._running or not target_h or not user32.IsWindow(target_h):
                return
            if x is None or y is None or opacity <= 0.01 or not _ensure_dib_target(cur_dib, hdc_cur, _CANVAS_W, _CANVAS_H):
                return
            accent = self._ctrl.accent_hex()
            raw = render_cursor_bgra(
                _CANVAS_W, _CANVAS_H, _HOTSPOT_X, _HOTSPOT_Y, ring_progress=ring_progress,
                status=status, label=label, opacity=opacity, scale=scale,
                accent_color=accent, scroll_dir=scroll_dir,
            )
            self._last_raw_buf = raw
            ctypes.memmove(cur_dib["bits"].value, raw, len(raw))
            pt_dst = _POINT(int(x) - _HOTSPOT_X, int(y) - _HOTSPOT_Y)
            pt_src, sz = _POINT(0, 0), _SIZE(_CANVAS_W, _CANVAS_H)
            blend = _BLENDFUNCTION(_AC_SRC_OVER, 0, 255, _AC_SRC_ALPHA)
            user32.UpdateLayeredWindow(target_h, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz), hdc_cur, ctypes.byref(pt_src), 0, ctypes.byref(blend), _ULW_ALPHA)
            user32.ShowWindow(target_h, _SW_SHOWNOACTIVATE)

        last_active_at = 0.0
        last_overlay_paint = 0.0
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
                    snap = self._ctrl.tick()
                    now_m = time.monotonic()
                    if self._has_fullscreen_layers() and (now_m - last_overlay_paint) >= 0.2:
                        _paint_overlay()
                        last_overlay_paint = now_m
                    elif not self._has_fullscreen_layers() and (now_m - last_overlay_paint) >= 0.2:
                        user32.ShowWindow(hwnd, _SW_HIDE)
                        last_overlay_paint = now_m
                    if visible:
                        if snap.state == "idle" or (now_m - last_active_at) > 2.1:
                            self._ctrl.hard_stop()
                            if hwnd_cursor:
                                user32.ShowWindow(hwnd_cursor, _SW_HIDE)
                            visible = False
                        elif snap.state in ("dwell", "fade_out", "paused_yield"):
                            _paint(self._last_pos[0], self._last_pos[1], opacity=snap.alpha, label=snap.label)
                    continue
                if item is None:
                    break
                cmd = item.get("cmd")
                if cmd == "hide":
                    self._ctrl.hard_stop()
                    if hwnd_cursor:
                        user32.ShowWindow(hwnd_cursor, _SW_HIDE)
                    visible = False
                elif cmd == "refresh":
                    _paint_overlay()
                    last_overlay_paint = time.monotonic()
                elif cmd == "move":
                    tx, ty = item["x"], item["y"]
                    lbl = str(item.get("label") or "Pointing")
                    sx, sy = self._ctrl.begin_action(tx, ty, label=lbl) if not visible else self._last_pos
                    steps, delay = self._steps_and_delay()
                    for step in range(1, steps + 1):
                        if not self._running:
                            break
                        px, py = cubic_bezier_arc((sx, sy), (tx, ty), step / steps)
                        _paint(px, py, label=lbl, opacity=min(1.0, step / max(1, min(3, steps))))
                        if delay > 0:
                            time.sleep(delay)
                    self._ctrl.move_to(tx, ty, label=lbl)
                    self._last_pos = (tx, ty)
                    visible, last_active_at = True, time.monotonic()
                elif cmd == "click":
                    tx, ty = item["x"], item["y"]
                    st, lbl = str(item.get("status") or "ok"), str(item.get("label") or "Clicking")
                    sx, sy = self._ctrl.begin_action(tx, ty, label=lbl) if not visible else self._last_pos
                    steps, delay = self._steps_and_delay()
                    for step in range(1, steps + 1):
                        if not self._running:
                            break
                        px, py = cubic_bezier_arc((sx, sy), (tx, ty), step / steps)
                        _paint(px, py, status=st, label=lbl)
                        if delay > 0:
                            time.sleep(delay)
                    self._ctrl.move_to(tx, ty, label=lbl)
                    self._last_pos = (tx, ty)
                    frames = 7 if st == "ok" else 9
                    dur = 0.28 if st == "ok" else 0.45
                    for f in range(1, frames + 1):
                        if not self._running:
                            break
                        _paint(tx, ty, ring_progress=f / frames, status=st, label=lbl, scale=(0.88 if f <= 2 else 1.0))
                        time.sleep(dur / frames)
                    if self._running:
                        _paint(tx, ty, ring_progress=0.0, status="ok", label="")
                    self._ctrl.complete_turn()
                    visible, last_active_at = True, time.monotonic()
                elif cmd == "scroll":
                    tx, ty = item["x"], item["y"]
                    sdir = str(item.get("dir") or "down")
                    self._ctrl.move_to(tx, ty, label="Scrolling")
                    self._last_pos = (tx, ty)
                    _paint(tx, ty, label="Scrolling", scroll_dir=sdir)
                    self._ctrl.complete_turn()
                    visible, last_active_at = True, time.monotonic()
                elif cmd == "drag":
                    x1, y1, x2, y2 = item["x1"], item["y1"], item["x2"], item["y2"]
                    for step in range(1, 9):
                        if not self._running:
                            break
                        px, py = cubic_bezier_arc((x1, y1), (x2, y2), step / 8.0)
                        _paint(px, py, label="Dragging", drag_start=(x1, y1))
                        time.sleep(0.02)
                    self._ctrl.move_to(x2, y2, label="Dragging")
                    self._last_pos = (x2, y2)
                    self._ctrl.complete_turn()
                    visible, last_active_at = True, time.monotonic()
        finally:
            try:
                for td, th in ((dib_state, hdc_mem), (cur_dib, hdc_cur)):
                    if td["old"] and th:
                        gdi32.SelectObject(th, td["old"])
                    if td["hbmp"]:
                        gdi32.DeleteObject(td["hbmp"])
                    if th:
                        gdi32.DeleteDC(th)
                if hdc_screen:
                    user32.ReleaseDC(None, hdc_screen)
                for hw in (hwnd_cursor, hwnd):
                    if hw and user32.IsWindow(hw):
                        user32.DestroyWindow(hw)
                user32.UnregisterClassW(cls_name, hinst)
            except Exception:
                pass
            _ACTIVE_WNDPROCS.pop(id(self), None)
            self._hwnd = 0
            self._running = False


AgentCursorOverlay = AgentCursor
_AGENT_CURSOR: Optional[AgentCursor] = None
_CURSOR_LOCK = threading.Lock()


def get_agent_cursor() -> AgentCursor:
    """Return the singleton Skydive-style unified overlay."""
    global _AGENT_CURSOR
    with _CURSOR_LOCK:
        if _AGENT_CURSOR is None:
            _AGENT_CURSOR = AgentCursor()
        return _AGENT_CURSOR
