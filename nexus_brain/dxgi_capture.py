"""60 FPS local DXGI / BitBlt ring buffer and event-driven cloud vision feeder."""

from __future__ import annotations

import collections
import ctypes
import ctypes.wintypes as wt
import io
import logging
import sys
import threading
import time
from typing import Any, Callable, Deque, Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageGrab

logger = logging.getLogger("nexus.dxgi_capture")


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


class _BitBltGrabber:
    """Fast private-WinDLL BitBlt desktop capture (zero global ctypes.windll mutation)."""

    def __init__(self) -> None:
        self._u32 = ctypes.WinDLL("user32", use_last_error=True)
        self._g32 = ctypes.WinDLL("gdi32", use_last_error=True)
        self._u32.GetDC.argtypes = [wt.HWND]
        self._u32.GetDC.restype = wt.HDC
        self._u32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
        self._u32.ReleaseDC.restype = ctypes.c_int
        self._u32.GetSystemMetrics.argtypes = [ctypes.c_int]
        self._u32.GetSystemMetrics.restype = ctypes.c_int
        self._g32.CreateCompatibleDC.argtypes = [wt.HDC]
        self._g32.CreateCompatibleDC.restype = wt.HDC
        self._g32.DeleteDC.argtypes = [wt.HDC]
        self._g32.DeleteDC.restype = wt.BOOL
        self._g32.CreateDIBSection.argtypes = [wt.HDC, ctypes.POINTER(_BITMAPINFO), wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
        self._g32.CreateDIBSection.restype = wt.HBITMAP
        self._g32.SelectObject.argtypes = [wt.HDC, wt.HANDLE]
        self._g32.SelectObject.restype = wt.HANDLE
        self._g32.DeleteObject.argtypes = [wt.HANDLE]
        self._g32.DeleteObject.restype = wt.BOOL
        self._g32.BitBlt.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]
        self._g32.BitBlt.restype = wt.BOOL

    def grab(self) -> Image.Image:
        vx = int(self._u32.GetSystemMetrics(76))
        vy = int(self._u32.GetSystemMetrics(77))
        w = max(1, int(self._u32.GetSystemMetrics(78)))
        h = max(1, int(self._u32.GetSystemMetrics(79)))
        hdc_scr = self._u32.GetDC(None)
        if not hdc_scr:
            return ImageGrab.grab().convert("RGB")
        hdc_mem = self._g32.CreateCompatibleDC(hdc_scr)
        if not hdc_mem:
            self._u32.ReleaseDC(None, hdc_scr)
            return ImageGrab.grab().convert("RGB")
        bmi = _BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bits_ptr = ctypes.c_void_p()
        hbmp = self._g32.CreateDIBSection(hdc_mem, ctypes.byref(bmi), 0, ctypes.byref(bits_ptr), None, 0)
        if not hbmp or not bits_ptr.value:
            if hbmp:
                self._g32.DeleteObject(hbmp)
            self._g32.DeleteDC(hdc_mem)
            self._u32.ReleaseDC(None, hdc_scr)
            return ImageGrab.grab().convert("RGB")
        old = self._g32.SelectObject(hdc_mem, hbmp)
        try:
            self._g32.BitBlt(hdc_mem, 0, 0, w, h, hdc_scr, vx, vy, 0x00CC0020)  # SRCCOPY
            buf = (ctypes.c_ubyte * (w * h * 4)).from_address(bits_ptr.value)
            arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 4))
            rgb = arr[:, :, [2, 1, 0]].copy()
            return Image.fromarray(rgb, mode="RGB")
        finally:
            if old:
                self._g32.SelectObject(hdc_mem, old)
            self._g32.DeleteObject(hbmp)
            self._g32.DeleteDC(hdc_mem)
            self._u32.ReleaseDC(None, hdc_scr)


class DesktopFrameBuffer:
    """Continuous 60 FPS local ring buffer with motion-settle & cloud-push gating."""

    def __init__(
        self,
        *,
        target_fps: float = 60.0,
        ring_size: int = 16,
        motion_threshold: float = 1.8,
        settle_ms: float = 120.0,
        grab_fn: Optional[Callable[[], Image.Image]] = None,
    ) -> None:
        self.target_fps = max(1.0, min(float(target_fps), 120.0))
        self.motion_threshold = float(motion_threshold)
        self.settle_ms = float(settle_ms)
        self._grab_fn = grab_fn
        self._ring: Deque[Tuple[Image.Image, np.ndarray, float]] = collections.deque(maxlen=max(2, int(ring_size)))
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None

        self._prev_thumb: Optional[np.ndarray] = None
        self.is_moving: bool = False
        self.settled_since: Optional[float] = None
        self.last_change_at: float = 0.0
        self.frames_captured_local: int = 0
        self.frames_pushed_cloud: int = 0
        self.idle_frames_suppressed: int = 0
        self.last_settle_latency_ms: float = 0.0
        self._started_at: float = 0.0

    def _make_grabber(self) -> Callable[[], Image.Image]:
        if self._grab_fn is not None:
            return self._grab_fn
        try:
            import dxcam  # type: ignore

            cam = dxcam.create(output_color="RGB")
            if cam is not None:
                def _dx_grab() -> Image.Image:
                    fr = cam.grab()
                    if fr is not None:
                        return Image.fromarray(fr, mode="RGB")
                    return ImageGrab.grab().convert("RGB")
                return _dx_grab
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                grabber = _BitBltGrabber()
                return grabber.grab
            except Exception:
                pass
        return lambda: ImageGrab.grab().convert("RGB")

    def start(self) -> None:
        with self._lock:
            if self._running and self._thread and self._thread.is_alive():
                return
            self._running = True
            self._started_at = time.monotonic()
            self._thread = threading.Thread(target=self._capture_loop, name="nexus-dxgi-capture", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._running = False
        t = self._thread
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=1.5)
        self._thread = None

    def _capture_loop(self) -> None:
        grab = self._make_grabber()
        interval = 1.0 / self.target_fps
        while self._running:
            t0 = time.perf_counter()
            try:
                img = grab()
                if img is not None:
                    self.ingest_frame(img)
            except Exception as exc:
                logger.debug("DXGI capture frame error: %s", exc)
            dt = time.perf_counter() - t0
            if dt < interval:
                time.sleep(interval - dt)

    def ingest_frame(self, image: Image.Image, now: Optional[float] = None) -> float:
        """Compute 96x54 diff, update motion/settle state, and push into ring buffer."""
        ts = float(now if now is not None else time.monotonic())
        thumb_img = image.resize((96, 54)).convert("L")
        thumb = np.asarray(thumb_img, dtype=np.float32)

        with self._lock:
            diff = 0.0
            if self._prev_thumb is not None and self._prev_thumb.shape == thumb.shape:
                diff = float(np.mean(np.abs(thumb - self._prev_thumb)))
            self._prev_thumb = thumb
            self.frames_captured_local += 1
            self._ring.append((image, thumb, ts))

            if diff >= self.motion_threshold:
                self.is_moving = True
                self.last_change_at = ts
                self.settled_since = None
            else:
                if self.is_moving:
                    if self.settled_since is None:
                        self.settled_since = ts
                    elif (ts - self.settled_since) * 1000.0 >= self.settle_ms:
                        self.is_moving = False
                        self.last_settle_latency_ms = round((ts - self.last_change_at) * 1000.0, 2)
                elif self.settled_since is None:
                    self.settled_since = ts
            return diff

    def get_latest_frame(self) -> Optional[Tuple[Image.Image, np.ndarray, float]]:
        with self._lock:
            return self._ring[-1] if self._ring else None

    @staticmethod
    def encode_jpeg(image: Image.Image, *, quality: int = 72, max_dim: int = 1024) -> bytes:
        try:
            from nexus_tools.screen_probe import apply_privacy_masks

            image = apply_privacy_masks(image)
        except Exception:
            pass
        img = image.copy().convert("RGB")
        img.thumbnail((max_dim, max_dim))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        return buf.getvalue()

    def should_push_cloud(
        self,
        last_pushed_thumb: Optional[np.ndarray],
        last_pushed_at: float,
        *,
        change_threshold: float = 1.8,
        quiet_heartbeat_s: float = 0.0,
    ) -> Tuple[bool, Optional[bytes], Optional[np.ndarray]]:
        """Event-driven cloud feeder: 0 frames when static; instant post-settle push <=1 FPS."""
        latest = self.get_latest_frame()
        if latest is None:
            return False, None, None
        img, thumb, now = latest
        if (now - last_pushed_at) < 1.0:
            return False, None, None

        if last_pushed_thumb is not None and last_pushed_thumb.shape == thumb.shape:
            diff = float(np.mean(np.abs(thumb - last_pushed_thumb)))
            if diff < change_threshold:
                if quiet_heartbeat_s > 0.0 and (now - last_pushed_at) >= quiet_heartbeat_s:
                    jpeg = self.encode_jpeg(img)
                    self.frames_pushed_cloud += 1
                    return True, jpeg, thumb
                self.idle_frames_suppressed += 1
                return False, None, None

        if self.is_moving:
            return False, None, None

        jpeg = self.encode_jpeg(img)
        self.frames_pushed_cloud += 1
        return True, jpeg, thumb

    def wait_for_visual_settle(self, timeout_s: float = 3.0, settle_ms: float = 150.0) -> Dict[str, Any]:
        """Wait until local screen motion stops and stays settled for settle_ms."""
        started_here = not self._running
        if started_here:
            self.start()
        t0 = time.monotonic()
        saw_motion = False
        stable_since: Optional[float] = None
        last_seen_count = self.frames_captured_local
        try:
            while (time.monotonic() - t0) < timeout_s:
                with self._lock:
                    moving = self.is_moving
                    count = self.frames_captured_local
                if moving:
                    saw_motion = True
                    stable_since = None
                else:
                    if stable_since is None:
                        stable_since = time.monotonic()
                    elapsed_stable = (time.monotonic() - stable_since) * 1000.0
                    if elapsed_stable >= settle_ms and (saw_motion or (time.monotonic() - t0) * 1000.0 >= settle_ms):
                        return {
                            "settled": True,
                            "saw_motion": saw_motion,
                            "settle_latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
                            "frames_observed": max(0, count - last_seen_count),
                        }
                time.sleep(0.02)
            return {
                "settled": False,
                "saw_motion": saw_motion,
                "settle_latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
                "frames_observed": max(0, self.frames_captured_local - last_seen_count),
            }
        finally:
            if started_here:
                self.stop()

    def telemetry(self) -> Dict[str, Any]:
        elapsed = max(0.001, time.monotonic() - self._started_at) if self._started_at else 0.001
        return {
            "frames_captured_local": self.frames_captured_local,
            "frames_pushed_cloud": self.frames_pushed_cloud,
            "idle_frames_suppressed": self.idle_frames_suppressed,
            "last_settle_latency_ms": self.last_settle_latency_ms,
            "estimated_fps": round(self.frames_captured_local / elapsed, 1),
            "is_moving": self.is_moving,
        }


_GLOBAL_BUFFER: Optional[DesktopFrameBuffer] = None
_BUFFER_LOCK = threading.Lock()


def get_frame_buffer() -> DesktopFrameBuffer:
    global _GLOBAL_BUFFER
    with _BUFFER_LOCK:
        if _GLOBAL_BUFFER is None:
            _GLOBAL_BUFFER = DesktopFrameBuffer()
        return _GLOBAL_BUFFER
