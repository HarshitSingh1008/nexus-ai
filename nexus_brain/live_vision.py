"""NEXUS AI v4.0 — Gemini Live private mode, screen JPEG capture, diffing & rollover."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, Tuple

from nexus_brain.live_config import types

logger = logging.getLogger("nexus.live")


class LiveVisionMixin:
    """Private-mode gating and change-gated EYE vision watch loop for GeminiLiveSession."""

    async def set_private_mode(self, enabled: bool) -> Dict[str, Any]:
        """LOCAL mode: disconnect immediately and block every outbound frame."""
        enabled = bool(enabled)
        self._private_mode = enabled
        self._vision_watch = False
        self._vision_watch_enabled = False
        self._last_sent_thumbnail = None
        self._video_session_started_at = None
        if self._vision_task and not self._vision_task.done():
            self._vision_task.cancel()
            self._vision_task = None
        if enabled:
            await self.stop()
        elif self.config.enabled:
            await self.start()
        self._emit("on_vision_status", False)
        self._emit_status()
        return self._status()

    @staticmethod
    def _capture_screen_jpeg() -> bytes:
        """Backward compatibility: capture screen as JPEG only (for existing tests)."""
        jpeg_bytes, _ = LiveVisionMixin._capture_screen_jpeg_and_thumbnail()
        return jpeg_bytes

    @staticmethod
    def _capture_screen_jpeg_and_thumbnail() -> Tuple[bytes, Any]:
        """Capture screen as JPEG and 96x54 grayscale NumPy thumbnail via DesktopFrameBuffer."""
        from nexus_brain.dxgi_capture import DesktopFrameBuffer, get_frame_buffer

        buf = get_frame_buffer()
        latest = buf.get_latest_frame()
        if latest is not None and (time.monotonic() - latest[2]) < 0.25:
            img, thumb, _ = latest
            return DesktopFrameBuffer.encode_jpeg(img), thumb
        from PIL import ImageGrab

        image = ImageGrab.grab().convert("RGB")
        buf.ingest_frame(image)
        latest2 = buf.get_latest_frame()
        thumb = latest2[1] if latest2 is not None else None
        return DesktopFrameBuffer.encode_jpeg(image), thumb

    def push_video_frame_threadsafe(self, jpeg_bytes: bytes) -> bool:
        if not jpeg_bytes:
            return False
        loop = getattr(self, "_running_loop", None)
        if loop is None or not loop.is_running():
            return False
        try:
            asyncio.run_coroutine_threadsafe(self._push_video_frame(jpeg_bytes), loop)
            return True
        except Exception:
            return False

    async def _push_video_frame(self, jpeg_bytes: bytes) -> None:
        if self._session is not None:
            await self._session.send_realtime_input(
                video=types.Blob(data=jpeg_bytes, mime_type="image/jpeg")
            )

    async def send_screen_frame(self, *, watch: bool = False) -> bool:
        """Send one fresh JPEG, or start/stop a 1 FPS watch stream."""
        if watch:
            return await self.set_vision_watch(True)
        return await self._send_one_screen_frame()

    async def _send_one_screen_frame(self) -> bool:
        if self._private_mode or self._session is None or types is None:
            self._emit("on_vision_status", False)
            return False
        try:
            jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
            if self._video_session_started_at is None:
                self._video_session_started_at = time.monotonic()
            await self._session.send_realtime_input(
                video=types.Blob(data=jpeg, mime_type="image/jpeg")
            )
            self._last_sent_thumbnail = thumb
            self._emit("on_vision_status", self._vision_watch_enabled)
            return True
        except Exception as exc:
            logger.debug("Live screen frame failed: %s", exc)
            return False

    async def set_vision_watch(self, enabled: bool) -> bool:
        self._eye_muted_by_user = not bool(enabled)
        enabled = (
            bool(enabled) and not self._private_mode and self._session is not None
        )
        self._vision_watch_enabled = enabled
        self._vision_watch = enabled
        if not enabled:
            if self._vision_task and not self._vision_task.done():
                self._vision_task.cancel()
            self._vision_task = None
            self._last_sent_thumbnail = None
            self._video_session_started_at = None
            self._emit("on_vision_status", False)
            return False
        await self._send_one_screen_frame()
        if self._vision_task is None or self._vision_task.done():
            self._vision_task = asyncio.create_task(
                self._vision_watch_loop(), name="nexus-live-vision"
            )
        self._emit("on_vision_status", True)
        return True

    async def _vision_watch_loop(self) -> None:
        """Event-driven EYE feeder backed by 60 FPS DesktopFrameBuffer (0 idle spam)."""
        from nexus_brain.dxgi_capture import get_frame_buffer

        ROLLOVER_AT = 110.0
        ROLLOVER_GRACE = 15.0
        buf = get_frame_buffer()
        buf.start()
        last_sent_time = time.monotonic()

        try:
            while self._vision_watch_enabled and self._session is not None and not self._private_mode:
                await asyncio.sleep(0.15)
                if self._session is None or self._private_mode:
                    break

                if self._video_session_started_at is not None:
                    elapsed = time.monotonic() - self._video_session_started_at
                    if elapsed >= ROLLOVER_AT:
                        grace_deadline = time.monotonic() + ROLLOVER_GRACE
                        while time.monotonic() < grace_deadline:
                            if (
                                self._state in ("listening", "thinking", "speaking")
                                or bool(self._tool_tasks)
                            ):
                                await asyncio.sleep(0.2)
                                continue
                            break
                        logger.info("EYE rollover: reconnecting Live session at %.1fs", elapsed)
                        self._vision_watch = False
                        try:
                            self._video_session_started_at = None
                            self._last_sent_thumbnail = None
                            self._resumption_handle = None
                            await self._handle_disconnect(RuntimeError("EYE rollover reconnect"))
                            self._vision_watch_enabled = True
                            await self.start()
                            if (
                                self._vision_task is not None
                                and self._vision_task is not asyncio.current_task()
                            ):
                                break
                            if self._session is not None:
                                self._vision_watch = True
                                if self._video_session_started_at is None:
                                    await self._send_one_screen_frame()
                                last_sent_time = time.monotonic()
                                continue
                        except Exception as e:
                            logger.error("EYE rollover reconnect failed: %s", e)
                        break

                should_send, jpeg, thumb = buf.should_push_cloud(
                    self._last_sent_thumbnail,
                    last_sent_time,
                    change_threshold=1.8,
                    quiet_heartbeat_s=0.0,
                )
                if should_send and jpeg is not None:
                    try:
                        await self._session.send_realtime_input(
                            video=types.Blob(data=jpeg, mime_type="image/jpeg")
                        )
                        self._last_sent_thumbnail = thumb
                        last_sent_time = time.monotonic()
                    except Exception as e:
                        logger.debug("Live vision send failed: %s", e)
                        break
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error("Vision watch loop error: %s", e)
        finally:
            buf.stop()
