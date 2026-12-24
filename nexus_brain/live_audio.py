"""NEXUS AI v4.0 — Gemini Live microphone pump, VAD auto-stop, and 24 kHz PCM playback."""

from __future__ import annotations

import asyncio
import logging
import queue
import time
from typing import Any, Dict, Optional

from websockets.exceptions import ConnectionClosed

from nexus_brain.live_config import types

logger = logging.getLogger("nexus.live")


class LiveAudioMixin:
    """Audio capture, activity signaling, and callback-driven PCM playback for GeminiLiveSession."""

    def _get_audio_capture(self) -> Optional[Any]:
        if self._audio_capture is not None:
            return self._audio_capture
        try:
            from nexus_audio.capture import get_audio_capture

            self._audio_capture = get_audio_capture()
            self._capture_owner = True
        except Exception as exc:
            logger.debug("Live audio capture unavailable: %s", exc)
        return self._audio_capture

    def _push_mic_frame(self, frame: bytes) -> None:
        """Feed the HUD radial bars; never let a visualization failure kill audio."""
        if not frame:
            return
        data = bytes(frame)
        callback = getattr(self.callbacks, "on_mic_frame", None)
        if callback is not None:
            try:
                callback(data)
                return
            except Exception as exc:  # pragma: no cover - defensive
                logger.debug("Live mic-frame callback failed: %s", exc)
        try:
            from nexus_overlay.audio_tap import get_audio_tap_manager

            get_audio_tap_manager().push_mic_frame(data)
        except Exception:  # pragma: no cover - defensive
            pass

    def _is_speech_frame(self, frame: bytes) -> bool:
        if not self._click_vad_initialized:
            self._click_vad_initialized = True
            try:
                import webrtcvad

                self._click_vad = webrtcvad.Vad(1)
            except ImportError:
                self._click_vad = None
        if self._click_vad is not None:
            try:
                vad_frame = frame[:960]
                if len(vad_frame) == 960:
                    return bool(self._click_vad.is_speech(vad_frame, 16000))
            except (ValueError, TypeError):
                logger.debug("WebRTC VAD rejected a Live input frame; using RMS")

        try:
            import numpy as np

            samples = np.frombuffer(frame, dtype=np.int16).astype(np.float32)
            if samples.size == 0:
                return False
            rms = float(np.sqrt(np.mean(np.square(samples / 32768.0))))
            return rms > 0.003
        except (ImportError, ValueError):
            return False

    def _auto_stop_reason(self, frame: Optional[bytes] = None) -> Optional[str]:
        if not self._auto_stop_on_silence or not self._activity_active:
            return None

        elapsed = time.monotonic() - self._listen_started_at
        if elapsed >= self.max_listen_s:
            return "max_listen"
        if frame:
            if self._is_speech_frame(frame):
                self._speech_seen = True
                self._speech_ms += 30
                self._silence_ms = 0
            elif self._speech_ms >= 150:
                self._silence_ms += 30

        if self._speech_seen and self._speech_ms >= 150:
            if self._silence_ms >= self.config.silence_stop_s * 1000:
                return "silence"
        elif self._speech_ms < 150 and elapsed >= self.config.no_speech_timeout_s:
            return "no_speech"
        return None

    async def _finish_auto_stop(self, reason: str) -> None:
        await self.hold_activity("up")
        if reason in ("no_speech", "max_listen"):
            self._set_state("idle")

    async def _audio_pump_loop(self) -> None:
        try:
            await self._run_audio_pump()
        except asyncio.CancelledError:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live audio pump was cancelled unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await asyncio.shield(self._handle_disconnect(reason))
            raise
        except Exception as exc:
            logger.warning("Gemini Live audio pump exited unexpectedly: %s", exc)
            if self._running and self._session is not None:
                await self._handle_disconnect(exc)
        finally:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live audio pump exited unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)

    async def _run_audio_pump(self) -> None:
        capture = self._get_audio_capture()
        if capture is None:
            return
        try:
            started = await asyncio.to_thread(capture.ensure_started)
        except Exception as exc:
            self._emit_error(f"Microphone start failed: {exc}")
            return
        if not started:
            self._emit_error("Microphone unavailable for Gemini Live")
            return

        loop = asyncio.get_running_loop()
        frame_queue: asyncio.Queue = asyncio.Queue(maxsize=32)
        self._mic_frame_queue = frame_queue
        subscribe = getattr(capture, "subscribe_live_frames", None)
        unsubscribe = getattr(capture, "unsubscribe_live_frames", None)
        subscribed = callable(subscribe)
        if subscribed:
            subscribe(loop, frame_queue)
        try:
            while self._running and not self._private_mode:
                if not self._activity_active:
                    await asyncio.sleep(0.01)
                    continue
                await self._wait_setup_ready()
                generation = self._activity_generation
                try:
                    if subscribed:
                        frame = await asyncio.wait_for(frame_queue.get(), timeout=0.1)
                    else:
                        frame = await asyncio.to_thread(capture.get_frame, 0.10)
                except asyncio.TimeoutError:
                    reason = self._auto_stop_reason()
                    if reason:
                        await self._finish_auto_stop(reason)
                    continue
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.warning("Live mic frame error; retrying: %s", exc)
                    await asyncio.sleep(0.05)
                    continue
                if not frame:
                    reason = self._auto_stop_reason()
                    if reason:
                        await self._finish_auto_stop(reason)
                    continue
                session = self._session
                if generation != self._activity_generation or not self._activity_active:
                    continue
                if getattr(self, "_mic_muted", False):
                    continue
                self._push_mic_frame(bytes(frame))
                if session is None or types is None:
                    continue
                try:
                    await session.send_realtime_input(
                        audio=types.Blob(
                            data=bytes(frame), mime_type="audio/pcm;rate=16000"
                        )
                    )
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    error_text = str(exc).lower()
                    fatal_closed = (
                        isinstance(exc, ConnectionClosed)
                        or bool(getattr(session, "closed", False))
                        or (
                            any(
                                word in error_text
                                for word in ("websocket", "session", "connection")
                            )
                            and "closed" in error_text
                        )
                    )
                    if fatal_closed:
                        if self._session is session:
                            await self._handle_disconnect(exc)
                        break
                    logger.warning("Transient Live audio send failed; retrying: %s", exc)
                    await asyncio.sleep(0.05)
                    continue
                reason = self._auto_stop_reason(bytes(frame))
                if reason:
                    await self._finish_auto_stop(reason)
        finally:
            if subscribed and callable(unsubscribe):
                unsubscribe(frame_queue)
            if self._mic_frame_queue is frame_queue:
                self._mic_frame_queue = None

    async def _wait_setup_ready(self) -> None:
        if self._setup_ready.is_set():
            return
        await self._setup_ready.wait()

    async def hold_activity(self, phase: str, auto_stop: bool = False) -> None:
        """Hold-to-talk: activity_start on key down, activity_end on key up."""
        session = self._session
        if session is None or self._private_mode or types is None:
            return
        if phase == "down":
            if self._activity_active:
                return
            self._cancel_thinking_watchdog()
            self._speech_seen = False
            self._speech_ms = 0
            self._silence_ms = 0
            self._listen_started_at = time.monotonic()
            await self._wait_setup_ready()
            if self._session is not session:
                return
            self.flush_playback()
            self._activity_generation += 1
            self._drain_mic_frames()
            try:
                await session.send_realtime_input(activity_start=types.ActivityStart())
            except Exception as exc:
                logger.debug("Live activity_start failed: %s", exc)
                return
            self._drain_mic_frames()
            self._activity_active = True
            self._auto_stop_on_silence = bool(auto_stop)
            self._activity_started_at = self._listen_started_at
            self._set_state("listening")
        elif phase == "up":
            if not self._activity_active:
                return
            self._activity_active = False
            self._auto_stop_on_silence = False
            self._activity_generation += 1
            try:
                await session.send_realtime_input(activity_end=types.ActivityEnd())
            except Exception as exc:
                logger.debug("Live activity_end failed: %s", exc)
            self._set_state("thinking")
            self._start_thinking_watchdog()
        self._emit_status()

    async def toggle_activity(self) -> bool:
        """HUD click-to-talk toggle mapped onto activity start/end."""
        if not self.connected or self._private_mode:
            return False
        if self._activity_active:
            await self.hold_activity("up")
        else:
            await self.hold_activity("down", auto_stop=True)
        return self._activity_active

    def set_mic_muted(self, muted: bool) -> Dict[str, Any]:
        """Mute/unmute outbound mic audio without dropping the Live WebSocket or EYE."""
        self._mic_muted = bool(muted)
        try:
            from nexus_ui.agent_cursor import get_agent_cursor

            get_agent_cursor().show_thought_pill("Mic Muted — Text Mode" if self._mic_muted else "Voice Active", duration_s=2.5)
        except Exception:
            pass
        return {"connected": self.connected, "mic_muted": self._mic_muted}

    def toggle_mic_mode(self) -> Dict[str, Any]:
        """Alt+D voice <-> text toggle without dropping Gemini Live."""
        return self.set_mic_muted(not bool(getattr(self, "_mic_muted", False)))

    def _stop_output_stream(self) -> None:
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.stop()
            except Exception as exc:
                logger.warning("Live output stream stop failed: %s", exc)
            try:
                stream.close()
            except Exception as exc:
                logger.warning("Live output stream close failed: %s", exc)
            self._output_stream = None

    def _ensure_output_stream(self) -> None:
        if self._output_stream is not None or not self._owns_output_stream:
            return
        try:
            import sounddevice as sd

            candidate_rates = []
            for sample_rate in (24000, 48000):
                try:
                    sd.check_output_settings(
                        samplerate=sample_rate, channels=1, dtype="int16"
                    )
                    candidate_rates.append(sample_rate)
                except Exception as exc:
                    logger.info(
                        "Live output does not support %s Hz: %s", sample_rate, exc
                    )

            try:
                output_device = sd.query_devices(kind="output")
                default_rate = int(float(output_device.get("default_samplerate") or 0))
                if default_rate and default_rate not in candidate_rates:
                    sd.check_output_settings(
                        samplerate=default_rate, channels=1, dtype="int16"
                    )
                    candidate_rates.append(default_rate)
            except Exception as exc:
                logger.info("Live output default-rate probe failed: %s", exc)

            for sample_rate in candidate_rates:
                stream = None
                try:
                    stream = sd.RawOutputStream(
                        samplerate=sample_rate,
                        channels=1,
                        dtype="int16",
                        blocksize=max(1, int(round(sample_rate * 0.04))),
                        latency=0.15,
                        callback=self._audio_output_callback,
                    )
                    stream.start()
                    self._output_stream = stream
                    self._output_sample_rate = sample_rate
                    self._prebuffer_bytes = int(sample_rate * 0.12) * 2
                    logger.info(
                        "Live PCM output started at %s Hz", sample_rate
                    )
                    return
                except Exception as exc:
                    logger.warning(
                        "Live output stream failed at %s Hz: %s", sample_rate, exc
                    )
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception as close_exc:
                            logger.warning(
                                "Failed Live output stream close after open error: %s",
                                close_exc,
                            )
            logger.warning("No supported Live PCM output sample rate was found")
        except Exception as exc:
            logger.warning("Live PCM output unavailable: %s", exc)

    async def check_sleep_wake_jump(
        self,
        now_mono: Optional[float] = None,
        now_wall: Optional[float] = None,
    ) -> bool:
        """Detect OS sleep/hibernate wake jumps and force clean reconnect + audio re-probe."""
        cur_mono = time.monotonic() if now_mono is None else float(now_mono)
        cur_wall = time.time() if now_wall is None else float(now_wall)
        mono_delta = cur_mono - getattr(self, "_last_mono_tick", cur_mono)
        wall_delta = cur_wall - getattr(self, "_last_wall_tick", cur_wall)
        self._last_mono_tick = cur_mono
        self._last_wall_tick = cur_wall
        if (wall_delta - mono_delta) > 15.0:
            logger.warning(
                "Sleep/hibernate wake jump detected (%.1fs); reconnecting Live session & audio",
                wall_delta - mono_delta,
            )
            await self._handle_disconnect(RuntimeError("sleep_wake_jump"))
            self._reopen_output_stream()
            self._activity_active = False
            await self.start()
            return True
        return False

    def _reopen_output_stream(self) -> bool:
        """Close dead/disconnected output stream and re-probe default output device."""
        if not self._owns_output_stream:
            return False
        self._stop_output_stream()
        self._ensure_output_stream()
        if self._output_stream is None:
            with self._buf_lock:
                self._callback_active_audio = False
                self._pcm_buf.clear()
            if getattr(self, "_state", None) == "speaking":
                self._set_state("idle")
                self._emit_status()
            return False
        return True

    def enqueue_audio(self, pcm: bytes) -> None:
        if not pcm:
            return
        if self._owns_output_stream:
            stream = self._output_stream
            if stream is None or getattr(stream, "active", True) is False:
                self._reopen_output_stream()
        data = bytes(pcm)
        if len(data) % 2:
            data = data[:-1]
        if not data:
            return
        with self._buf_lock:
            generation = self._playback_generation
            output_rate = self._output_sample_rate
        if output_rate != 24000:
            try:
                import numpy as np

                samples = np.frombuffer(data, dtype=np.int16)
                if output_rate == 48000:
                    resampled = np.empty(samples.size * 2, dtype=np.int16)
                    resampled[::2] = samples
                    if samples.size > 1:
                        mids = (
                            samples[:-1].astype(np.int32)
                            + samples[1:].astype(np.int32)
                        ) / 2.0
                        resampled[1:-1:2] = np.rint(mids).astype(np.int16)
                    resampled[-1] = samples[-1]
                else:
                    output_count = max(
                        1, int(round(samples.size * output_rate / 24000))
                    )
                    source_positions = np.arange(samples.size, dtype=np.float64)
                    target_positions = (
                        np.arange(output_count, dtype=np.float64) * 24000 / output_rate
                    )
                    resampled = np.interp(
                        target_positions, source_positions, samples
                    ).astype(np.int16)
                data = resampled.tobytes()
            except Exception as exc:
                logger.warning("Live PCM resampling failed: %s", exc)
                return
        with self._buf_lock:
            if generation != self._playback_generation:
                return
            if self._turn_audio_done or self._prebuffer_bytes == 0:
                self._priming = True
                self._turn_audio_done = False
                if self._prebuffer_bytes == 0 and output_rate:
                    self._prebuffer_bytes = int(output_rate * 0.12) * 2
            self._pcm_buf.extend(data)

    def flush_playback(self) -> float:
        """Clear pending PCM and abort active audio output buffer immediately."""
        started = time.perf_counter()
        with self._buf_lock:
            self._playback_generation += 1
            self._pcm_buf.clear()
            self._prebuffer_bytes = 0
            self._priming = True
            self._turn_audio_done = False
            self._callback_active_audio = False
        stream = self._output_stream
        if stream is not None and self._owns_output_stream:
            try:
                stream.abort()
                stream.start()
            except Exception as exc:
                logger.debug("Live output stream abort/start failed (%s); reopening", exc)
                self._stop_output_stream()
                self._ensure_output_stream()
        self._last_barge_ms = (time.perf_counter() - started) * 1000.0
        return self._last_barge_ms

    def is_playing(self) -> bool:
        with self._buf_lock:
            return bool(self._pcm_buf) or self._callback_active_audio

    def _audio_output_callback(
        self, outdata: Any, frames: int, time_info: Any, status: Any
    ) -> None:
        """Drain buffered PCM into sounddevice without blocking the audio callback."""
        if status:
            with self._buf_lock:
                has_active_audio = self._callback_active_audio or bool(self._pcm_buf)
            if has_active_audio:
                now = time.monotonic()
                if now - getattr(self, "_last_underflow_warn_at", 0.0) >= 5.0:
                    self._last_underflow_warn_at = now
                    logger.warning("Live output callback status: %s", status)
            else:
                logger.debug("Live output callback idle status: %s", status)
        needed = max(0, int(frames)) * 2
        played = b""
        try:
            with self._buf_lock:
                if self._priming and (
                    len(self._pcm_buf) >= self._prebuffer_bytes
                    or self._turn_audio_done
                ):
                    self._priming = False
                if self._priming:
                    output = b"\x00" * needed
                    self._callback_active_audio = False
                else:
                    take = min(needed, len(self._pcm_buf))
                    played = bytes(self._pcm_buf[:take])
                    output = played + b"\x00" * (needed - take)
                    del self._pcm_buf[:take]
                    self._callback_active_audio = take > 0
                outdata[:needed] = output
                finished = (
                    self._turn_audio_done
                    and not self._pcm_buf
                    and not self._callback_active_audio
                )
            if played:
                self._emit_played_audio(played)
            if finished:
                self._set_state("idle")
                self._emit_status()
        except Exception as exc:
            logger.warning("Live output callback failed: %s", exc, exc_info=True)
            try:
                outdata[:] = b"\x00" * len(outdata)
            except Exception as silence_exc:
                logger.warning(
                    "Live output callback could not zero-fill: %s", silence_exc
                )
            with self._buf_lock:
                self._callback_active_audio = False
                finished = self._turn_audio_done and not self._pcm_buf
            if "portaudio" in str(exc).lower() or "device" in str(exc).lower() or not getattr(self._output_stream, "active", True):
                self._reopen_output_stream()
            if finished:
                self._set_state("idle")
                self._emit_status()

    def _emit_played_audio(self, pcm: bytes) -> None:
        """Forward audio to the FFT tap at the rate it is actually played."""
        try:
            import numpy as np

            samples = np.frombuffer(pcm, dtype=np.int16)
            if samples.size == 0:
                return
            output_count = max(
                1, int(round(samples.size * 16000 / self._output_sample_rate))
            )
            positions = (
                np.arange(output_count, dtype=np.float64)
                * self._output_sample_rate
                / 16000
            )
            resampled = np.interp(
                positions,
                np.arange(samples.size, dtype=np.float64),
                samples.astype(np.float64),
            ).astype(np.int16)
            self._emit("on_audio_output", resampled.tobytes())
        except Exception as exc:
            logger.warning("Live playback audio tap failed: %s", exc)

    def _mark_output_turn_complete(self) -> None:
        with self._buf_lock:
            self._turn_audio_done = True
            finished = not self._pcm_buf and not self._callback_active_audio
        if finished:
            self._set_state("idle")
            self._emit_status()

    def _drain_mic_frames(self) -> None:
        capture = self._get_audio_capture()
        frame_queue = getattr(capture, "_frame_queue", None)
        for target in (frame_queue, self._mic_frame_queue):
            if target is None:
                continue
            while True:
                try:
                    target.get_nowait()
                except (queue.Empty, asyncio.QueueEmpty):
                    break
