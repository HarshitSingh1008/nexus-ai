"""NEXUS AI v4.0 — Gemini Live private mode, screen JPEG capture, diffing & rollover."""

from __future__ import annotations

import asyncio
import io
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
        """Capture screen as JPEG and 64x36 grayscale NumPy thumbnail for diffing."""
        import numpy as np
        from PIL import ImageGrab

        image = ImageGrab.grab().convert("RGB")
        try:
            from nexus_tools.screen_probe import apply_privacy_masks

            image = apply_privacy_masks(image)
        except Exception:
            pass
        image_full = image.copy()
        image_full.thumbnail((1024, 1024))
        buffer = io.BytesIO()
        image_full.save(buffer, format="JPEG", quality=72)
        jpeg_bytes = buffer.getvalue()

        thumb = image.copy()
        thumb.thumbnail((64, 36))
        thumb_gray = thumb.convert("L")
        thumb_array = np.array(thumb_gray, dtype=np.float32)
        return jpeg_bytes, thumb_array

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
        """EYE frame diffing + seamless rollover."""
        import numpy as np

        DIFF_THRESHOLD = 1.8
        QUIET_HEARTBEAT = 15.0
        ROLLOVER_AT = 110.0
        ROLLOVER_GRACE = 15.0

        last_sent_time = time.monotonic()

        try:
            while self._vision_watch_enabled and self._session is not None and not self._private_mode:
                await asyncio.sleep(1.0)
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

                try:
                    jpeg, thumb = await asyncio.to_thread(self._capture_screen_jpeg_and_thumbnail)
                except Exception as e:
                    logger.debug("Screen capture failed in watch loop: %s", e)
                    continue

                send_frame = True
                if self._last_sent_thumbnail is not None and thumb.shape == self._last_sent_thumbnail.shape:
                    diff = np.mean(
                        np.abs(thumb.astype(np.float32) - self._last_sent_thumbnail.astype(np.float32))
                    )
                    if diff < DIFF_THRESHOLD:
                        send_frame = False

                if not send_frame and (time.monotonic() - last_sent_time >= QUIET_HEARTBEAT):
                    send_frame = True

                if send_frame:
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
