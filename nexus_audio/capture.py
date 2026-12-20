"""
NEXUS AI v4.0 — Unified Audio Capture Service with VAD endpointing.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Single audio owner: one input stream (sounddevice) feeding a thread-safe queue.
Wake-word and push-to-talk STT both read from this service.
Never opens two streams.
"""

import asyncio
import logging
import os
import queue
import threading
import time
import numpy as np
from dataclasses import dataclass
from typing import Optional, Callable, List, Dict, Any
from functools import lru_cache

from nexus_config.settings import get_settings
from nexus_brain.service_lifecycle import ServiceBase
from nexus_audio.audio_processor import (
    SILENCE_THRESHOLD,
    calculate_rms,
    detect_barge_in_frame,
    normalize_audio,
)

logger = logging.getLogger("nexus.audio.capture")


# ─── VAD (Voice Activity Detection) ───────────────────────────────────────────

try:
    import webrtcvad
    _WEBRTCAVAILABLE = True
except ImportError:
    _WEBRTCAVAILABLE = False
    logger.warning("webrtcvad not installed, using energy-based VAD fallback")


class VadDetector:
    """Voice Activity Detection using webrtcvad (preferred) or energy fallback."""
    
    def __init__(self, sample_rate: int = 16000, frame_duration_ms: int = 30):
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.frame_size = int(sample_rate * frame_duration_ms / 1000)
        self.bytes_per_frame = self.frame_size * 2  # 16-bit mono
        
        self._energy_threshold = 0.008
        if _WEBRTCAVAILABLE:
            self._vad = webrtcvad.Vad(1)  # Aggressiveness 0-3 (1 handles quiet laptop mics reliably)
            self._mode = "webrtcvad"
        else:
            self._vad = None
            self._mode = "energy"
        
        logger.info(f"VAD initialized: {self._mode} (sr={sample_rate}, frame={frame_duration_ms}ms)")
    
    def is_speech(self, frame_bytes: bytes) -> bool:
        """Return True if frame contains speech."""
        if len(frame_bytes) < self.bytes_per_frame:
            return False
        
        frame = frame_bytes[:self.bytes_per_frame]
        
        if self._mode == "webrtcvad" and self._vad:
            try:
                return self._vad.is_speech(frame, self.sample_rate)
            except Exception:
                pass
        
        # Energy-based fallback
        return self._energy_vad(frame)
    
    def _energy_vad(self, frame_bytes: bytes) -> bool:
        """Energy-based VAD fallback."""
        try:
            # Convert to numpy int16
            samples = np.frombuffer(frame_bytes, dtype=np.int16)
            if len(samples) == 0:
                return False
            
            # RMS energy
            rms = np.sqrt(np.mean(samples.astype(np.float32) ** 2))
            normalized = rms / 32768.0  # Normalize to 0-1
            
            return normalized > self._energy_threshold
        except Exception:
            return False


# ─── Audio Capture Service ────────────────────────────────────────────────────

@dataclass
class AudioConfig:
    """Audio capture configuration."""
    sample_rate: int = 16000
    channels: int = 1
    dtype: str = "int16"
    blocksize: int = 512  # frames per callback
    device_index: Optional[int] = None  # None = default
    vad_frame_ms: int = 30
    silence_timeout_ms: int = 700
    min_speech_ms: int = 300
    max_duration_s: float = 30.0
    pre_speech_buffer_ms: int = 300  # Keep audio before speech starts


class AudioCapture(ServiceBase):
    """
    Single audio capture service for the entire application.
    
    Provides:
    - One input stream (sounddevice) at 16kHz mono
    - Thread-safe frame queue for consumers (wake-word, STT)
    - VAD endpointing for push-to-talk
    - Device enumeration and selection
    """
    
    def __init__(self):
        super().__init__("audio_capture")
        self._settings = get_settings()
        self._config = AudioConfig(
            sample_rate=16000,  # STT + WebRTC VAD require 8/16/32/48kHz (16kHz mono)
            blocksize=self._settings.AUDIO_BUFFER_SIZE,
        )
        
        # Stream state
        self._stream = None
        self._running = False
        self._stream_thread: Optional[threading.Thread] = None
        self._cached_noise_floor: Optional[float] = None
        self._last_calibrated_at: float = 0.0
        
        # Frame queue for consumers
        self._frame_queue: queue.Queue = queue.Queue(maxsize=100)
        self._live_frame_subscribers: List[tuple] = []
        self._live_frame_subscribers_lock = threading.Lock()
        self._stream_start_lock = threading.Lock()
        
        # VAD
        self._vad = VadDetector(
            sample_rate=self._config.sample_rate,
            frame_duration_ms=self._config.vad_frame_ms,
        )
        
        # Capture session state (for push-to-talk)
        self._capture_session: Optional["_CaptureSession"] = None
        self._session_lock = threading.Lock()

        # Real-time VAD barge-in callbacks
        self._barge_in_callback: Optional[Callable[[], None]] = None
        self._is_speaking_fn: Optional[Callable[[], bool]] = None
        self._barge_in_streak: int = 0
        self._barge_in_enabled: bool = True
        self._speaking_since: Optional[float] = None
        self._barge_grace_s: float = 0.0
        self._live_barge_min_frames: int = 2

        # Device info & last failure diagnostics
        self._device_info: Optional[Dict] = None
        self.last_error: Optional[str] = None
        self._last_callback_at: float = 0.0
        self._stream_started_at: float = 0.0
        self._reopen_failures: int = 0
        self.audio_device_lost: bool = False

    def set_barge_in_handler(
        self,
        on_barge_in: Optional[Callable[[], None]],
        is_speaking_fn: Optional[Callable[[], bool]] = None,
    ) -> None:
        """Configure real-time VAD barge-in interruption while assistant speaks."""
        self._barge_in_callback = on_barge_in
        self._is_speaking_fn = is_speaking_fn
        self._barge_in_streak = 0

    def check_frame_for_barge_in(self, frame_bytes: bytes, *, min_frames: int = 2) -> bool:
        """
        Inspect an audio frame during active TTS playback. Triggers immediate
        barge-in once `min_frames` consecutive speech frames are detected (~40-60ms).
        """
        if not self._barge_in_enabled or not self._barge_in_callback:
            return False
        speaking = self._is_speaking_fn() if self._is_speaking_fn else False
        if not speaking:
            self._barge_in_streak = 0
            self._speaking_since = None
            return False

        # Grace window: the microphone also hears our own speakers, so ignore
        # the first frames of a new utterance instead of killing it at once.
        now = time.monotonic()
        if self._speaking_since is None:
            self._speaking_since = now
        if now - self._speaking_since < self._barge_grace_s:
            self._barge_in_streak = 0
            return False

        speech_hit = self._vad.is_speech(frame_bytes) or detect_barge_in_frame(
            frame_bytes, rms_threshold=SILENCE_THRESHOLD * 2.5
        )
        if speech_hit:
            self._barge_in_streak += 1
            if self._barge_in_streak >= max(1, int(min_frames)):
                self._barge_in_streak = 0
                try:
                    self._barge_in_callback()
                except Exception as exc:
                    logger.debug("Barge-in callback error: %s", exc)
                return True
        else:
            self._barge_in_streak = 0
        return False
    
    # ── Service Lifecycle ───────────────────────────────────────────────────
    
    async def _start(self) -> None:
        """Start audio capture stream."""
        if not self.ensure_started():
            raise RuntimeError(self.last_error or "Audio capture failed to start")
        logger.info("AudioCapture started (device=%s)", self._device_info)
    
    async def _stop(self) -> None:
        """Stop audio capture stream."""
        self._stop_stream()
        logger.info("AudioCapture stopped")
    
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
        """Check audio capture health."""
        if not self._running:
            return False, "Not running", {"running": False}
        
        try:
            import sounddevice as sd
            sd.query_devices()
            return True, "Healthy", {
                "running": True,
                "device": self._device_info,
                "sample_rate": self._config.sample_rate,
                "queue_size": self._frame_queue.qsize(),
            }
        except Exception as e:
            return False, f"Health check failed: {e}", {"running": self._running}
    
    # ── Stream Management ───────────────────────────────────────────────────
    
    def _start_stream(self) -> None:
        """Start the sounddevice input stream."""
        try:
            import sounddevice as sd
        except ImportError:
            logger.error("sounddevice not installed. Install: pip install sounddevice")
            raise
        
        # Select device
        device_idx = self._config.device_index
        if device_idx is None:
            device_idx = sd.default.device[0]  # Default input
        
        if device_idx is None or (isinstance(device_idx, int) and device_idx < 0):
            # Fall back to first working input device if default device index is unset (-1)
            inputs = self.list_devices()
            if not inputs:
                self.last_error = "No microphone input devices found on this system."
                raise RuntimeError(self.last_error)
            device_idx = inputs[0]["index"]

        # Get device info
        try:
            info = sd.query_devices(device_idx, "input")
            if int(info.get("max_input_channels", 0) or 0) <= 0:
                self.last_error = f"Selected device '{info.get('name', device_idx)}' has 0 input channels."
                raise RuntimeError(self.last_error)
            self._device_info = {
                "index": device_idx,
                "name": info["name"],
                "max_input_channels": info["max_input_channels"],
                "default_samplerate": info["default_samplerate"],
            }
        except RuntimeError:
            raise
        except Exception as e:
            logger.warning(f"Could not query device {device_idx}: {e}")
            self._device_info = {"index": device_idx}
        
        # Check if device supports our sample rate
        try:
            sd.check_input_settings(
                device=device_idx,
                samplerate=self._config.sample_rate,
                channels=self._config.channels,
                dtype=self._config.dtype,
            )
        except Exception as e:
            logger.warning(f"Device {device_idx} may not support {self._config.sample_rate}Hz: {e}")
        
        # A live mic needs a longer grace window and more sustained speech
        # before it interrupts TTS, or speaker echo stops playback at once.
        self._barge_grace_s = 0.4
        self._live_barge_min_frames = 4

        # Flush any stale pre-existing frames
        while not self._frame_queue.empty():
            try:
                self._frame_queue.get_nowait()
            except queue.Empty:
                break

        target_sr = int(self._config.sample_rate)
        stream_sr = target_sr
        stream_block = int(self._config.blocksize)

        # Build candidate (device_idx, sample_rate) pairs: preferred device at 16kHz,
        # native sample rate fallback, then other available input devices.
        candidates = [(device_idx, target_sr)]
        native_sr = int(float(self._device_info.get("default_samplerate") or 0))
        if native_sr and native_sr != target_sr:
            candidates.append((device_idx, native_sr))
        for dev in self.list_devices():
            d_idx = dev["index"]
            if d_idx != device_idx:
                candidates.append((d_idx, target_sr))
                d_sr = int(dev.get("sample_rate") or 0)
                if d_sr and d_sr != target_sr:
                    candidates.append((d_idx, d_sr))

        chosen = None
        for cand_idx, cand_sr in candidates:
            try:
                sd.check_input_settings(
                    device=cand_idx,
                    samplerate=cand_sr,
                    channels=self._config.channels,
                    dtype=self._config.dtype,
                )
                chosen = (cand_idx, cand_sr)
                break
            except Exception as e:
                logger.debug("Input check skipped for dev=%s sr=%s: %s", cand_idx, cand_sr, e)

        if chosen is not None:
            device_idx, stream_sr = chosen
            if stream_sr != target_sr:
                stream_block = max(256, int(round(self._config.blocksize * stream_sr / target_sr)))

        # Start stream
        def audio_callback(indata, frames, time_info, status):
            self._last_callback_at = time.monotonic()
            if status:
                logger.debug(f"Audio callback status: {status}")
            if self._running:
                try:
                    samples = indata.reshape(-1)
                    if stream_sr != target_sr and len(samples) > 1:
                        new_len = max(1, int(round(len(samples) * target_sr / stream_sr)))
                        x_old = np.linspace(0.0, 1.0, num=len(samples), endpoint=False)
                        x_new = np.linspace(0.0, 1.0, num=new_len, endpoint=False)
                        samples = np.interp(x_new, x_old, samples.astype(np.float32)).astype(np.int16)
                    frame_bytes = samples.tobytes()
                    self.check_frame_for_barge_in(
                        frame_bytes, min_frames=self._live_barge_min_frames
                    )
                    self._frame_queue.put_nowait(frame_bytes)
                except queue.Full:
                    # Drop oldest frame if queue full
                    try:
                        self._frame_queue.get_nowait()
                        self._frame_queue.put_nowait(frame_bytes)
                    except queue.Empty:
                        pass
                self._notify_live_frame_subscribers(frame_bytes)

        self._stream = sd.InputStream(
            device=device_idx,
            samplerate=stream_sr,
            channels=self._config.channels,
            dtype=self._config.dtype,
            blocksize=stream_block,
            callback=audio_callback,
        )

        self._stream.start()
        self._running = True
        now_m = time.monotonic()
        self._stream_started_at = now_m
        self._last_callback_at = now_m
        self._reopen_failures = 0
        self.audio_device_lost = False
        logger.info(f"Audio stream started on device {device_idx} ({stream_sr}Hz -> {target_sr}Hz)")
    
    def _stop_stream(self) -> None:
        """Stop the sounddevice input stream."""
        self._running = False
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception as e:
                logger.debug(f"Stream close error: {e}")
            self._stream = None
        
        # Clear queue
        while not self._frame_queue.empty():
            try:
                self._frame_queue.get_nowait()
            except queue.Empty:
                break
    
    # ── Public API ──────────────────────────────────────────────────────────
    
    def get_frame(self, timeout: float = 1.0) -> Optional[bytes]:
        """Get next audio frame (blocking with timeout; auto-heals dead/stalled streams)."""
        try:
            return self._frame_queue.get(timeout=timeout)
        except queue.Empty:
            if self._running and self._stream is not None:
                stalled = (time.monotonic() - max(self._last_callback_at, self._stream_started_at)) > 3.0
                inactive = not getattr(self._stream, "active", True)
                if stalled or inactive:
                    self.check_stream_health_and_heal()
            return None

    def check_stream_health_and_heal(self, stall_timeout_s: float = 3.0) -> bool:
        """Detect dead/stalled PortAudio input stream and reopen on current default device (max 3 retries)."""
        with self._stream_start_lock:
            if not self._running:
                return False
            stream = self._stream
            inactive = stream is None or not getattr(stream, "active", True)
            stalled = (time.monotonic() - max(self._last_callback_at, self._stream_started_at)) > stall_timeout_s
            if not inactive and not stalled:
                return True
            if stream is not None:
                try:
                    stream.stop()
                except Exception:
                    pass
                try:
                    stream.close()
                except Exception:
                    pass
                self._stream = None
            for attempt in range(1, 4):
                try:
                    self._start_stream()
                    self._reopen_failures = 0
                    self.audio_device_lost = False
                    logger.info("AudioCapture stream healed on attempt %d", attempt)
                    return True
                except Exception as exc:
                    self._reopen_failures = attempt
                    self.last_error = f"{type(exc).__name__}: {exc}"
            self.audio_device_lost = True
            self.last_error = "audio_device_lost"
            self._running = False
            logger.error("AudioCapture failed to reopen after 3 retries: audio_device_lost")
            return False
    
    def get_frames_generator(self):
        """Generator yielding audio frames."""
        while self._running:
            frame = self.get_frame(0.1)
            if frame:
                yield frame

    def subscribe_live_frames(
        self,
        loop: asyncio.AbstractEventLoop,
        frame_queue: asyncio.Queue,
    ) -> None:
        """Subscribe a Live asyncio queue to microphone frames."""
        subscriber = (loop, frame_queue)
        with self._live_frame_subscribers_lock:
            if subscriber not in self._live_frame_subscribers:
                self._live_frame_subscribers.append(subscriber)

    def unsubscribe_live_frames(
        self,
        frame_queue: asyncio.Queue,
    ) -> None:
        """Remove a previously registered Live microphone queue."""
        with self._live_frame_subscribers_lock:
            self._live_frame_subscribers = [
                subscriber
                for subscriber in self._live_frame_subscribers
                if subscriber[1] is not frame_queue
            ]

    @staticmethod
    def _enqueue_live_frame(frame_queue: asyncio.Queue, frame_bytes: bytes) -> None:
        """Enqueue a frame on the owning event loop without blocking."""
        try:
            frame_queue.put_nowait(frame_bytes)
        except asyncio.QueueFull:
            try:
                frame_queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
            try:
                frame_queue.put_nowait(frame_bytes)
            except asyncio.QueueFull:
                pass

    def _notify_live_frame_subscribers(self, frame_bytes: bytes) -> None:
        with self._live_frame_subscribers_lock:
            subscribers = tuple(self._live_frame_subscribers)
        for loop, frame_queue in subscribers:
            try:
                loop.call_soon_threadsafe(
                    self._enqueue_live_frame, frame_queue, frame_bytes
                )
            except RuntimeError:
                # The owning loop may have been closed before unsubscribe ran.
                continue
    
    def ensure_started(self) -> bool:
        """Synchronously ensure the sounddevice input stream is running."""
        with self._stream_start_lock:
            self.last_error = None
            if self._running and self._stream is not None:
                if getattr(self._stream, "active", True):
                    return True
                # Dead stream detected; close and fall through to reopen
                try:
                    self._stream.close()
                except Exception:
                    pass
                self._stream = None
                self._running = False
            try:
                self._start_stream()
                return True
            except Exception as e:
                self.last_error = f"{type(e).__name__}: {e}"
                self._running = False
                self._stream = None
                logger.error("Failed to start audio capture stream: %s", e, exc_info=True)
                return False

    def warmup_async(self) -> None:
        """Pre-warm PortAudio input stream and Groq STT client in background."""
        def _warm():
            self.ensure_started()
            _get_groq_stt_client()

        threading.Thread(target=_warm, daemon=True, name="nexus-audio-warmup").start()

    def capture_once(
        self,
        callback: Callable[[str], None],
        max_duration: float = 30.0,
        silence_timeout: float = 0.7,
        min_speech_duration: float = 0.3,
        on_frame: Optional[Callable[[bytes], None]] = None,
        on_transcribing: Optional[Callable[[], None]] = None,
        hold_mode: bool = False,
    ) -> bool:
        """
        Capture one utterance with VAD endpointing (push-to-talk).

        Runs in background thread, calls callback(transcript) when done.
        Returns True if capture session started, False otherwise.
        hold_mode=True disables silence auto-finalize; caller must stop_capture() on release.
        """
        if not self.ensure_started():
            if callback:
                callback("")
            return False

        with self._session_lock:
            if self._capture_session and self._capture_session.active:
                logger.warning("Capture session already active")
                return False

            session = _CaptureSession(
                capture=self,
                callback=callback,
                max_duration=max_duration,
                silence_timeout=silence_timeout,
                min_speech_duration=min_speech_duration,
                vad=self._vad,
                on_frame=on_frame,
                on_transcribing=on_transcribing,
                hold_mode=hold_mode,
            )
            self._capture_session = session
            session.start()
            return True
    
    def stop_capture(self) -> None:
        """Stop current capture session."""
        with self._session_lock:
            if self._capture_session:
                self._capture_session.stop()
                self._capture_session = None
    
    def is_capturing(self) -> bool:
        with self._session_lock:
            return self._capture_session is not None and self._capture_session.active
    
    def list_devices(self) -> List[Dict[str, Any]]:
        """List available audio input devices."""
        try:
            import sounddevice as sd
            devices = []
            for i, dev in enumerate(sd.query_devices()):
                if dev["max_input_channels"] > 0:
                    devices.append({
                        "index": i,
                        "name": dev["name"],
                        "channels": dev["max_input_channels"],
                        "sample_rate": int(dev["default_samplerate"]),
                        "is_default": i == sd.default.device[0],
                    })
            return devices
        except Exception as e:
            logger.error(f"Device enumeration failed: {e}")
            return []
    
    def set_device(self, device_index: int) -> bool:
        """Change input device (restarts stream)."""
        if self._running:
            self._stop_stream()
        self._config.device_index = device_index
        if self.ensure_started():
            return True
        logger.error("Failed to set device %s: %s", device_index, self.last_error)
        return False


# ─── Capture Session (Push-to-Talk) ──────────────────────────────────────────

class _CaptureSession:
    """Single push-to-talk capture session with VAD endpointing."""

    def __init__(
        self,
        capture: AudioCapture,
        callback: Callable[[str], None],
        max_duration: float,
        silence_timeout: float,
        min_speech_duration: float,
        vad: VadDetector,
        on_frame: Optional[Callable[[bytes], None]] = None,
        on_transcribing: Optional[Callable[[], None]] = None,
        hold_mode: bool = False,
    ):
        self.capture = capture
        self.callback = callback
        self.max_duration = max_duration
        self.silence_timeout = silence_timeout
        self.min_speech_duration = min_speech_duration
        self.vad = vad
        self.on_frame = on_frame
        self.on_transcribing = on_transcribing
        self.hold_mode = hold_mode
        
        self.active = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # Audio buffering
        self._audio_buffer: List[bytes] = []
        self._pre_speech_buffer: List[bytes] = []
        self._max_pre_speech_frames = int(
            capture._config.sample_rate * capture._config.pre_speech_buffer_ms / 1000
        ) // capture._config.blocksize
        
        # Adaptive noise-floor calibration (~120ms baseline before speech detection)
        self._calib_frames_target = max(3, int(0.12 * capture._config.sample_rate / max(1, capture._config.blocksize)))
        self._calib_rms: List[float] = []
        cached_floor = getattr(capture, "_cached_noise_floor", None)
        last_cal = getattr(capture, "_last_calibrated_at", 0.0)
        if cached_floor is not None and (time.time() - last_cal) < 600.0:
            self._noise_floor: float = cached_floor
            self._calibrated: bool = True
        else:
            self._noise_floor = 0.0008
            self._calibrated = False
        self._speech_started = False
        self._finalized = False
        self._speech_start_time = 0.0
        self._last_speech_time = 0.0
        self._session_start_time = 0.0
    
    def start(self) -> None:
        self.active = True
        self._stop_event.clear()
        self._session_start_time = time.time()
        self._thread = threading.Thread(target=self._run, daemon=True, name="nexus-capture-session")
        self._thread.start()
    
    def stop(self) -> None:
        self.active = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
    
    def _run(self) -> None:
        """Main capture loop with VAD endpointing."""
        try:
            logger.info("Capture session started (push-to-talk)")
            
            # Notify UI we're listening
            # (UI state is set by caller before calling capture_once)
            
            frames_received = 0
            while self.active and not self._stop_event.is_set():
                # Check max duration
                elapsed = time.time() - self._session_start_time
                if elapsed > self.max_duration:
                    logger.info("Max duration reached, finalizing")
                    break
                if frames_received == 0 and elapsed > 3.0:
                    self.capture.last_error = (
                        "Microphone stream opened but no audio frames arrived (check mute/device permissions)."
                    )
                    logger.error(self.capture.last_error)
                    break

                # Get frame
                frame = self.capture.get_frame(timeout=0.1)
                if frame is None:
                    continue
                frames_received += 1

                if self.on_frame:
                    try:
                        self.on_frame(frame)
                    except Exception:
                        pass

                frame_rms = calculate_rms(frame, sample_width=2)

                # Phase 1: ~250ms ambient noise-floor calibration
                if not self._calibrated:
                    self._calib_rms.append(frame_rms)
                    self._pre_speech_buffer.append(frame)
                    if len(self._pre_speech_buffer) > self._max_pre_speech_frames:
                        self._pre_speech_buffer.pop(0)
                    if len(self._calib_rms) >= self._calib_frames_target:
                        sorted_rms = sorted(self._calib_rms)
                        # Cap the learned floor so a noisy room cannot desensitize VAD.
                        self._noise_floor = min(sorted_rms[len(sorted_rms) // 2], 0.0018)
                        self._calibrated = True
                        self.capture._cached_noise_floor = self._noise_floor
                        self.capture._last_calibrated_at = time.time()
                        logger.info(
                            "Mic noise floor calibrated: %.5f (start>=%.5f, stop>=%.5f)",
                            self._noise_floor,
                            max(self._noise_floor * 2.2, 0.0015),
                            max(self._noise_floor * 1.4, 0.0010),
                        )
                    continue

                start_thresh = max(self._noise_floor * 2.2, 0.0015)
                stop_thresh = max(self._noise_floor * 1.4, 0.0010)
                vad_speech = self.vad.is_speech(frame)
                if not self._speech_started:
                    is_speech = (frame_rms >= start_thresh) or (vad_speech and frame_rms >= stop_thresh)
                else:
                    is_speech = (frame_rms >= stop_thresh) or (vad_speech and frame_rms >= self._noise_floor * 1.1)
                now = time.time()
                
                if is_speech:
                    if not self._speech_started:
                        # Speech just started
                        self._speech_started = True
                        self._speech_start_time = now
                        self._last_speech_time = now
                        # Include pre-speech buffer
                        self._audio_buffer.extend(self._pre_speech_buffer)
                        self._pre_speech_buffer.clear()
                        logger.debug("Speech detected, starting recording")
                    else:
                        self._last_speech_time = now
                    
                    self._audio_buffer.append(frame)
                
                else:
                    # Silence
                    if self._speech_started:
                        self._audio_buffer.append(frame)
                        
                        # Check silence timeout (disabled in hold_mode; key release finalizes)
                        if (not self.hold_mode) and (now - self._last_speech_time >= self.silence_timeout):
                            speech_duration = self._last_speech_time - self._speech_start_time
                            if speech_duration >= self.min_speech_duration:
                                logger.info(f"Speech ended after {speech_duration:.1f}s, transcribing...")
                                self._finalize_and_transcribe()
                            else:
                                logger.debug(f"Speech too short ({speech_duration:.1f}s), discarding")
                                self._reset_speech_state()
                            break
                    else:
                        # Still waiting for speech - maintain pre-speech buffer
                        self._pre_speech_buffer.append(frame)
                        if len(self._pre_speech_buffer) > self._max_pre_speech_frames:
                            self._pre_speech_buffer.pop(0)

            # Loop exited via max_duration or stop_capture()
            if not self._finalized:
                if self._speech_started and self._audio_buffer:
                    self._finalize_and_transcribe()
                elif self.callback:
                    self.callback("")
            
        except Exception as e:
            logger.error(f"Capture session error: {e}")
            if self.callback:
                try:
                    self.callback("")
                except Exception:
                    pass
        finally:
            self.active = False
    
    def _reset_speech_state(self) -> None:
        self._speech_started = False
        self._audio_buffer.clear()
        self._pre_speech_buffer.clear()
    
    def _finalize_and_transcribe(self) -> None:
        """Convert buffered audio to WAV and transcribe."""
        if self._finalized:
            return
        self._finalized = True
        if not self._audio_buffer:
            if self.callback:
                self.callback("")
            return
        
        # Concatenate frames
        audio_data = b"".join(self._audio_buffer)
        if self.on_transcribing:
            try:
                self.on_transcribing()
            except Exception as cb_err:
                logger.debug("on_transcribing callback error: %s", cb_err)
        
        # Run transcription in background to not block
        def transcribe_thread():
            try:
                text = self._transcribe_audio(audio_data)
                if text and text.strip():
                    logger.info(f"Transcription: '{text[:100]}'")
                else:
                    logger.debug("Empty transcription")
                    text = ""
                
                if self.callback:
                    self.callback(text)
            except Exception as e:
                logger.error(f"Transcription failed: {e}")
                if self.callback:
                    self.callback("")
        
        threading.Thread(target=transcribe_thread, daemon=True, name="nexus-transcribe").start()
    
    def _transcribe_audio(self, audio_data: bytes) -> str:
        """Transcribe audio using configured online/local STT pipeline."""
        boosted = normalize_audio(audio_data, target_rms=0.15, max_gain=20.0)
        return transcribe_audio_bytes(boosted, audio_format="pcm16")

    def _transcribe_groq(self, audio_data: bytes) -> Optional[str]:
        """Transcribe via Groq Whisper API."""
        return _transcribe_groq_bytes(audio_data, is_pcm16=True)

    def _transcribe_local(self, audio_data: bytes) -> str:
        """Transcribe using hardware-sized local faster-whisper / whisper.cpp."""
        return _transcribe_local_bytes(audio_data, is_pcm16=True)

    @staticmethod
    def _write_wav(file_obj, audio_data: bytes) -> None:
        """Write PCM16 mono audio data as WAV."""
        import wave

        with wave.open(file_obj, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(16000)
            wf.writeframes(audio_data)


def resolve_local_stt_profile() -> Dict[str, str]:
    """
    Resolve local Whisper model size & compute settings from nexus.toml + hardware profiler:
    - >= 3.5 GB VRAM GPU -> `small.en` (`cuda`, `int8_float16`)
    - CPU-only -> `base.en` / `tiny.en` (`cpu`, `int8`)
    """
    backend = "faster_whisper"
    model_size = ""
    try:
        from nexus_config.runtime_spec import load_runtime_spec

        spec = load_runtime_spec()
        backend = spec.tools_and_memory.audio.stt_backend
        model_size = spec.tools_and_memory.audio.stt_model
    except Exception:
        pass

    device = "cpu"
    compute_type = "int8"
    try:
        from nexus_config.hardware import detect_hardware, recommend_profile

        hw = detect_hardware()
        rec = recommend_profile(hw)
        if not model_size:
            model_size = rec.stt_model
        if hw.gpu and hw.gpu.vendor == "nvidia" and hw.gpu.vram_gb >= 3.5:
            device = "cuda"
            compute_type = "int8_float16"
    except Exception:
        pass

    if not model_size:
        try:
            model_size = get_settings().WHISPER_MODEL_SIZE or "base.en"
        except Exception:
            model_size = "base.en"

    return {
        "backend": backend,
        "model_size": model_size,
        "device": device,
        "compute_type": compute_type,
    }


def _pcm16_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


_CACHED_GROQ_STT: Dict[str, Any] = {}


def _get_groq_stt_client():
    """Return a cached Groq client with persistent HTTP/TLS connection pooling."""
    try:
        from groq import Groq

        settings = get_settings()
        api_key = getattr(settings, "GROQ_API_KEY", None)
        if not api_key:
            return None
        cached = _CACHED_GROQ_STT.get("client")
        if cached is not None and _CACHED_GROQ_STT.get("key") == api_key:
            return cached
        client = Groq(api_key=api_key)
        _CACHED_GROQ_STT["client"] = client
        _CACHED_GROQ_STT["key"] = api_key
        return client
    except Exception:
        return None


def _transcribe_groq_bytes(audio_data: bytes, *, audio_format: str = "wav", is_pcm16: bool = False) -> Optional[str]:
    try:
        import io

        client = _get_groq_stt_client()
        if client is None:
            return None

        payload_bytes = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
        ext = "wav" if is_pcm16 else audio_format.lstrip(".")
        buf = io.BytesIO(payload_bytes)
        buf.name = f"audio.{ext}"
        resp = client.audio.transcriptions.create(
            file=buf,
            model="whisper-large-v3-turbo",
            language="en",
            prompt="Nexus, Chrome, YouTube, VS Code, PowerShell",
            response_format="text",
            temperature=0.0,
        )
        return resp.strip() if resp else None
    except Exception as exc:
        logger.debug("Groq transcription failed: %s", exc)
        return None


_CACHED_WHISPER: Dict[str, Any] = {}


def _transcribe_local_bytes(audio_data: bytes, *, audio_format: str = "wav", is_pcm16: bool = False) -> str:
    profile = resolve_local_stt_profile()
    backend = profile["backend"]
    if backend == "disabled":
        return ""

    # Optional whisper.cpp local HTTP server endpoint
    if backend == "whisper_cpp":
        try:
            import httpx

            endpoint = os.environ.get("WHISPER_CPP_URL", "http://127.0.0.1:8081/inference")
            payload = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
            r = httpx.post(endpoint, files={"file": (f"audio.{audio_format}", payload)}, timeout=30)
            r.raise_for_status()
            return str(r.json().get("text", "")).strip()
        except Exception as exc:
            logger.debug("whisper.cpp fallback to faster_whisper (%s)", exc)

    try:
        import os as _os
        import tempfile
        from faster_whisper import WhisperModel

        key = f"{profile['model_size']}:{profile['device']}:{profile['compute_type']}"
        if key not in _CACHED_WHISPER:
            _CACHED_WHISPER[key] = WhisperModel(
                model_size_or_path=profile["model_size"],
                device=profile["device"],
                compute_type=profile["compute_type"],
                cpu_threads=2,
            )
        model = _CACHED_WHISPER[key]
        payload = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
        suffix = ".wav" if is_pcm16 else f".{audio_format.lstrip('.')}"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(payload)
            temp_path = f.name
        try:
            segments, _info = model.transcribe(
                temp_path,
                beam_size=1,
                best_of=1,
                temperature=0.0,
                vad_filter=True,
                vad_parameters={"threshold": 0.5, "min_speech_duration_ms": 250},
                language="en",
            )
            return " ".join(seg.text for seg in segments).strip()
        finally:
            try:
                _os.unlink(temp_path)
            except Exception:
                pass
    except Exception as exc:
        logger.error("Local transcription failed: %s", exc)
        return ""


def transcribe_audio_bytes(audio_data: bytes, audio_format: str = "wav") -> str:
    """Unified STT entrypoint: Groq Whisper turbo when online, else hardware-sized local Whisper."""
    is_pcm = audio_format.lower() in ("pcm", "pcm16")
    text = _transcribe_groq_bytes(audio_data, audio_format=audio_format, is_pcm16=is_pcm)
    if text:
        return text
    return _transcribe_local_bytes(audio_data, audio_format=audio_format, is_pcm16=is_pcm)


# ─── Singleton Accessor ──────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_audio_capture() -> AudioCapture:
    """Get the singleton AudioCapture instance."""
    return AudioCapture()


# ─── Selftest ─────────────────────────────────────────────────────────────────

def selftest() -> bool:
    """Test audio capture: list devices, record 3s, print RMS, transcribe."""
    print("=== NEXUS Audio Capture Selftest ===")
    
    capture = get_audio_capture()
    
    # List devices
    devices = capture.list_devices()
    print(f"\nInput devices ({len(devices)}):")
    for d in devices:
        default = " (DEFAULT)" if d["is_default"] else ""
        print(f"  [{d['index']}] {d['name']} - {d['channels']}ch @ {d['sample_rate']}Hz{default}")
    
    if not devices:
        print("No input devices found!")
        return False
    
    # Start capture
    asyncio.run(capture._start())
    
    print("\nRecording 3 seconds... (speak now)")
    frames = []
    start = time.time()
    while time.time() - start < 3.0:
        frame = capture.get_frame(0.5)
        if frame:
            frames.append(frame)
    
    # Calculate RMS
    if frames:
        all_audio = b"".join(frames)
        samples = np.frombuffer(all_audio, dtype=np.int16)
        rms = np.sqrt(np.mean(samples.astype(np.float32) ** 2))
        peak = np.max(np.abs(samples))
        print(f"\nAudio stats: {len(frames)} frames, {len(all_audio)} bytes")
        print(f"  Peak: {peak} ({peak/32768*100:.1f}%)")
        print(f"  RMS: {rms:.1f} ({rms/32768*100:.2f}%)")
    
    # Test transcription
    print("\nTranscribing...")
    # Create a temporary session to access transcription methods
    session = _CaptureSession(
        capture=capture,
        callback=lambda x: None,
        max_duration=30.0,
        silence_timeout=0.7,
        min_speech_duration=0.3,
        vad=capture._vad,
    )
    text = session._transcribe_groq(b"".join(frames)) if frames else ""
    if not text and frames:
        text = session._transcribe_local(b"".join(frames))
    
    print(f"Transcription: '{text}'")
    
    asyncio.run(capture._stop())
    print("\nSelftest complete.")
    return True


if __name__ == "__main__":
    selftest()