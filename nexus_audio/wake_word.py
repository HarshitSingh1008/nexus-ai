"""
NEXUS AI v4.0 — Porcupine wake-word + Whisper transcription daemon.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Runs on Thread 4 (Audio/Wake Word Thread) as a dedicated daemon.
Listens for wake words via Porcupine, then records audio and
transcribes via faster-whisper. Non-blocking — communicates with
the UI and agent threads via queues.

Performance (i3 7th Gen):
  - Porcupine frame processing: ~2-5ms per 512-sample frame
  - Whisper base transcription (5s audio): ~1-3 seconds on CPU
  - Total voice → text latency: ~2-5 seconds
"""

import asyncio
import logging
import queue
import threading
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional, Callable, Dict, Any, List
from functools import lru_cache

from nexus_config.settings import APP_ROOT, get_settings
from nexus_brain.service_lifecycle import ServiceBase

logger = logging.getLogger("nexus.wake_word")


def _resolve_kws_model_files(model_dir: Path) -> Optional[tuple[Path, Path, Path]]:
    """Resolve encoder, decoder, and joiner ONNX files in model_dir."""
    encoder = next(model_dir.glob("encoder*.onnx"), None)
    decoder = next(model_dir.glob("decoder*.onnx"), None)
    joiner = next(model_dir.glob("joiner*.onnx"), None)
    if encoder and decoder and joiner:
        return encoder, decoder, joiner
    return None


def ensure_kws_models() -> bool:
    """Check for local sherpa-onnx KWS model files without bundling weights."""
    from nexus_config.settings import APP_ROOT
    model_dir = APP_ROOT / "models" / "kws"
    files = _resolve_kws_model_files(model_dir)
    return files is not None and (model_dir / "tokens.txt").exists()

# Common Whisper hallucinations on low-energy / noisy mic windows (OpenUltron parity)
WHISPER_HALLUCINATIONS = {
    "", ".", "...", "…", "you", "thank you", "thank you.", "thanks.",
    "thanks for watching", "thanks for watching.", "subscribe", "bye",
    "bye.", "music", "[music]", "(music)", "thank you for watching.",
}

_PHONETIC_FIXES = (
    ("altron", "ultron"),
    ("ultran", "ultron"),
    ("old tron", "ultron"),
    ("all tron", "ultron"),
    ("nexis", "nexus"),
    ("nexas", "nexus"),
    ("nexes", "nexus"),
)


def is_whisper_hallucination(text: str) -> bool:
    """Return True if a short Whisper transcript looks like silence/hallucination noise."""
    norm = (text or "").strip().lower()
    if len(norm) < 2:
        return True
    return norm in WHISPER_HALLUCINATIONS


def normalize_wake_transcript(text: str) -> str:
    """Normalize common phonetic ASR slips (e.g., Nexis->nexus, Altron->ultron)."""
    if not text:
        return ""
    import re
    out = text.strip()
    for wrong, right in _PHONETIC_FIXES:
        out = re.sub(rf"\b{re.escape(wrong)}\b", right, out, flags=re.IGNORECASE)
    return out


# ─── Wake Word State ─────────────────────────────────────────────────────────

class WakeWordState(str, Enum):
    """States of the wake word daemon."""
    IDLE = "idle"                           # Listening for wake word
    WAKE_DETECTED = "wake_detected"         # Wake word heard, listening
    TRANSCRIBING = "transcribing"           # Processing audio via Whisper
    SPEAKING = "speaking"                   # NEXUS AI is speaking (silence detection off)
    DISABLED = "disabled"                   # Wake word disabled in settings
    ERROR = "error"                         # Something went wrong


@dataclass
class WakeWordEvent:
    """
    Event emitted by the wake word daemon.
    
    Fields:
        type: "wake" | "transcription" | "error" | "state_change"
        text: Transcribed text (for "transcription" events).
        state: Current daemon state.
        error: Error message (for "error" events).
        confidence: Wake word detection confidence.
    """
    type: str  # "wake" | "transcription" | "error" | "state_change"
    text: str = ""
    state: WakeWordState = WakeWordState.IDLE
    error: str = ""
    confidence: float = 0.0


# ─── Wake Word Daemon ───────────────────────────────────────────────────────

class WakeWordDaemon(ServiceBase):
    """
    Background daemon for wake-word-triggered voice input with lifecycle management.
    
    Architecture:
      - Thread 1 (this class): Audio capture + Porcupine detection loop
      - On wake: record audio → queue for Whisper → transcribe → emit result
    
    Usage:
        daemon = get_wake_word_daemon()
        async with daemon.lifespan():
            daemon.set_callback(lambda event: print(event.text))
            # daemon runs in background
    """
    
    def __init__(self):
        super().__init__("wake_word")
        self._settings = get_settings()
        
        # Callback for transcription results
        self._callback: Optional[Callable[[WakeWordEvent], None]] = None
        
        # Porcupine and recorder instances
        self._porcupine = None
        self._recorder = None
        self._keyword_spotter = None
        self._kws_ring = []
        self._whisper_model = None
        
        # Control flags
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # Current state
        self._state = WakeWordState.DISABLED
        self._state_lock = threading.Lock()
        
        # Audio buffer (for recording after wake)
        self._audio_buffer: List[int] = []
        self._recording = False
        
        # Queues for async transcription
        self._transcription_queue: queue.Queue = queue.Queue()
        
        # Result event
        self._wake_detected_event = threading.Event()
        self._keyless_mode = False
        self._paused = False
        
        if not self._settings.ENABLE_WAKE_WORD:
            self._state = WakeWordState.DISABLED
        elif not self._settings.PORCUPINE_ACCESS_KEY:
            if getattr(self._settings, "ENABLE_KEYLESS_WAKE_WORD", True):
                logger.info("No PORCUPINE_ACCESS_KEY set; enabling keyless faster-whisper wake-word mode.")
                self._keyless_mode = True
                self._state = WakeWordState.IDLE
            else:
                logger.info(
                    "No PORCUPINE_ACCESS_KEY set and ENABLE_KEYLESS_WAKE_WORD=False; "
                    "continuous wake-word polling disabled (use push-to-talk / hotkey)."
                )
                self._keyless_mode = False
                self._state = WakeWordState.DISABLED
        else:
            self._state = WakeWordState.IDLE
    
    def set_callback(self, callback: Callable[[WakeWordEvent], None]) -> None:
        """
        Set the callback for transcription results.
        
        Args:
            callback: Called with WakeWordEvent when wake word is detected
                     or transcription completes.
        """
        self._callback = callback
    
    # ── Service Lifecycle ───────────────────────────────────────────────────
    
    async def _start(self) -> None:
        """Start wake word daemon (Porcupine or keyless faster-whisper fallback)."""
        if self._state == WakeWordState.DISABLED:
            return
        
        if self._running:
            return

        if self._keyless_mode:
            self._running = True
            self._thread = threading.Thread(
                target=self._keyless_detection_loop,
                daemon=True,
                name="nexus-keyless-wake-word",
            )
            self._thread.start()
            logger.info("Keyless faster-whisper wake-word listener started (words: %s)", self._settings.WAKE_WORDS)
            return
        
        try:
            self._init_porcupine()
        except Exception as e:
            logger.error("Failed to initialize Porcupine: %s", e)
            self._set_state(WakeWordState.ERROR)
            self._emit_event(WakeWordEvent(
                type="error",
                error=f"Porcupine init failed: {e}",
                state=WakeWordState.ERROR,
            ))
            return
        
        self._running = True
        self._thread = threading.Thread(
            target=self._detection_loop,
            daemon=True,
            name="nexus-wake-word",
        )
        self._thread.start()
        
        # Start transcription worker thread
        threading.Thread(
            target=self._transcription_worker,
            daemon=True,
            name="nexus-whisper-worker",
        ).start()
        
        logger.info("Wake word daemon started (words: %s)", self._settings.WAKE_WORDS)

    def _keyless_detection_loop(self) -> None:
        """
        Keyless faster-whisper background wake-word loop (requires no Porcupine API key).
        Reads exclusively from the shared AudioCapture stream (never opens a competing
        sounddevice.rec() stream) and yields whenever push-to-talk or TTS is active.
        """
        try:
            import numpy as np
            from faster_whisper import WhisperModel
            from nexus_audio.audio_processor import SILENCE_THRESHOLD, calculate_rms, normalize_audio
            from nexus_audio.capture import get_audio_capture
            from nexus_audio.tts_engine import get_tts_engine
        except Exception as e:
            logger.info("Keyless wake-word dependencies/audio unavailable (%s); idling cleanly.", e)
            return

        try:
            model = WhisperModel(
                model_size_or_path=self._settings.WHISPER_MODEL_SIZE,
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
        except Exception as e:
            logger.info("Keyless wake-word Whisper load skipped: %s", e)
            return

        capture = get_audio_capture()
        tts = get_tts_engine()
        wake_words = [w.lower() for w in (self._settings.WAKE_WORDS or ["nexus", "hey nexus", "ultron"])]
        target_bytes = int(2.2 * 16000) * 2  # ~2.2s PCM16 mono @ 16kHz
        pcm_chunks: List[bytes] = []
        buffered_bytes = 0
        noise_floor = float(SILENCE_THRESHOLD) / 3.0

        self._set_state(WakeWordState.IDLE)
        while self._running:
            try:
                if self._paused or capture.is_capturing() or tts.is_speaking():
                    pcm_chunks.clear()
                    buffered_bytes = 0
                    time.sleep(0.05)
                    continue

                if not capture.ensure_started():
                    time.sleep(0.5)
                    continue

                frame = capture.get_frame(timeout=0.1)
                if not frame:
                    continue

                pcm_chunks.append(frame)
                buffered_bytes += len(frame)
                if buffered_bytes < target_bytes:
                    continue

                pcm_data = b"".join(pcm_chunks)
                pcm_chunks.clear()
                buffered_bytes = 0

                if self._paused or capture.is_capturing() or tts.is_speaking():
                    continue

                rms = calculate_rms(pcm_data, sample_width=2)
                gate = max(SILENCE_THRESHOLD, noise_floor * 3.0)
                if rms < gate:
                    noise_floor = noise_floor * 0.85 + rms * 0.15
                    continue

                boosted = normalize_audio(pcm_data, target_rms=0.15, max_gain=20.0)
                audio_f32 = np.frombuffer(boosted, dtype=np.int16).astype(np.float32) / 32768.0
                segments, _ = model.transcribe(audio_f32, beam_size=1, language="en")
                text = normalize_wake_transcript(" ".join(s.text for s in segments))
                if is_whisper_hallucination(text):
                    continue
                if self._paused or capture.is_capturing():
                    continue
                lower = text.lower()
                phonetic_variants = ("hey nexus", "hey next us", "a nexus", "hey lexus")
                matched = any(w in lower for w in wake_words) or any(v in lower for v in phonetic_variants)
                if matched:
                    self._emit_event(WakeWordEvent(type="wake", text=text, confidence=0.85, state=WakeWordState.WAKE_DETECTED))
                    self._emit_event(WakeWordEvent(type="transcription", text=text, state=WakeWordState.IDLE))
            except Exception as loop_err:
                logger.debug("Keyless wake loop paused: %s", loop_err)
                pcm_chunks.clear()
                buffered_bytes = 0
                time.sleep(0.5)
    
    async def _stop(self) -> None:
        """Stop wake word daemon."""
        self._running = False
        self._wake_detected_event.set()  # Unblock any waiting
        
        if self._recorder:
            try:
                self._recorder.delete()
            except Exception:
                pass
            self._recorder = None
        
        if self._porcupine:
            try:
                self._porcupine.delete()
            except Exception:
                pass
            self._porcupine = None
        
        self._set_state(WakeWordState.DISABLED)
        logger.info("Wake word daemon stopped.")
    
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
        """Check wake word health."""
        if self._state == WakeWordState.DISABLED:
            return False, "Wake word disabled", {"enabled": False, "kws": False}
        if not self._running:
            return False, "Daemon not running", {"running": False}
        if self._keyword_spotter is not None:
            return True, "Wake word healthy", {
                "running": True,
                "kws": True,
                "state": self._state.value,
            }
        return False, "sherpa-onnx keyword spotter unavailable", {"kws": False}
    
    # ── Public API (legacy sync methods for compatibility) ──────────────────
    
    def start(self) -> bool:
        """Start the wake word detection daemon (sync wrapper)."""
        try:
            try:
                asyncio.get_running_loop()
                asyncio.create_task(self._start())
                return True
            except RuntimeError:
                asyncio.run(self._start())
                return self._running
        except Exception:
            return False

    def stop(self) -> None:
        """Stop the wake word daemon (sync wrapper)."""
        try:
            try:
                asyncio.get_running_loop()
                asyncio.create_task(self._stop())
            except RuntimeError:
                asyncio.run(self._stop())
        except Exception:
            pass
    
    def pause(self) -> None:
        """Pause wake-word detection while push-to-talk capture owns the mic."""
        self._paused = True

    def resume(self) -> None:
        """Resume wake-word detection after push-to-talk capture completes."""
        self._paused = False

    def trigger_manual(self) -> None:
        """
        Manually trigger voice input (Porcupine hotkey fallback).
        Safe no-op in keyless mode (push-to-talk uses AudioCapture.capture_once()).
        """
        if self._state == WakeWordState.DISABLED:
            return
        if self._keyless_mode or self._recorder is None:
            logger.debug("Ignoring trigger_manual in keyless mode; use AudioCapture.capture_once()")
            return

        logger.info("Manual wake triggered (hotkey)")
        self._start_recording()
    
    def is_listening(self) -> bool:
        """Check if the daemon is actively listening for wake words."""
        with self._state_lock:
            return self._state == WakeWordState.IDLE and self._running

    def set_nexus_state(self, state: str) -> None:
        """Mirror the Nexus Live/overlay state for self-trigger and lifecycle guards."""
        normalized = str(state).strip().lower()
        if normalized == "idle":
            self._set_state(WakeWordState.IDLE)
        elif normalized == "speaking":
            self._set_state(WakeWordState.SPEAKING)
        elif normalized in ("listening", "thinking", "error"):
            self._set_state(WakeWordState.DISABLED if normalized == "error" else WakeWordState.TRANSCRIBING)

    def process_audio_frame(self, frame: Any) -> bool:
        """Process one 16 kHz PCM frame; return True on a verified Hey Nexus hit."""
        if self.get_state() is not WakeWordState.IDLE:
            return False
        if getattr(self, "_paused", False):
            return False
        spotter = getattr(self, "_kws_spotter", None)
        if spotter is None:
            return False
        try:
            stream = getattr(spotter, "_test_stream", None) or getattr(self, "_live_stream", None)
            if stream is not None:
                stream.accept_waveform(frame)
                hit = bool(getattr(spotter, "is_ready", lambda: False)())
            else:
                hit = False
            if hit:
                self._emit_event(WakeWordEvent(type="wake", state=WakeWordState.WAKE_DETECTED))
            return hit
        except Exception:
            return False

    def feed_audio_frame(self, frame: Any) -> bool:
        """Compatibility alias used by the live overlay audio bridge."""
        return self.process_audio_frame(frame)
    
    def get_state(self) -> WakeWordState:
        """Get the current daemon state."""
        with self._state_lock:
            return self._state
    
    # ── Internal ──────────────────────────────────────────────────────────
    
    def _set_state(self, state: WakeWordState) -> None:
        """Update daemon state and emit state change event."""
        with self._state_lock:
            old_state = self._state
            self._state = state
        
        if old_state != state:
            self._emit_event(WakeWordEvent(
                type="state_change",
                state=state,
            ))
    
    def _emit_event(self, event: WakeWordEvent) -> None:
        """Emit an event to the registered callback."""
        if self._callback:
            try:
                self._callback(event)
            except Exception as e:
                logger.error("Wake word callback error: %s", e)
    
    def _init_porcupine(self) -> None:
        """Initialize sherpa-onnx keyword spotting from the local model directory."""
        try:
            import sherpa_onnx
            model_root = APP_ROOT / "models" / "kws"
            if not model_root.exists():
                return
            files = _resolve_kws_model_files(model_root)
            tokens = model_root / "tokens.txt"
            if not files or not tokens.exists():
                return
            encoder, decoder, joiner = files
            keywords = model_root / "keywords.txt"
            if not keywords.exists():
                phrase = getattr(self._settings, "WAKE_PHRASE", "hey nexus")
                keywords.write_text(f"{phrase}\n", encoding="utf-8")
            transducer = sherpa_onnx.OnlineTransducerModelConfig(
                encoder=str(encoder), decoder=str(decoder), joiner=str(joiner)
            )
            model_config = sherpa_onnx.OnlineModelConfig(
                transducer=transducer, tokens=str(tokens), num_threads=1, provider="cpu"
            )
            config = sherpa_onnx.KeywordSpotterConfig(
                model_config=model_config, keywords_file=str(keywords)
            )
            self._kws_spotter = sherpa_onnx.KeywordSpotter(config)
            self._live_stream = self._kws_spotter.create_stream()
            logger.debug("Sherpa-onnx keyword spotter initialized")
        except Exception as exc:
            logger.warning("Sherpa-onnx KWS unavailable: %s", exc)
    
    def _detection_loop(self) -> None:
        """
        Main detection loop — runs on background thread.
        
        Continuously reads audio frames and checks for wake words.
        On detection: records audio, queues for transcription.
        """
        if not (self._porcupine or getattr(self, "_kws_spotter", None)) or not self._recorder:
            return
        
        try:
            self._recorder.start()
            self._set_state(WakeWordState.IDLE)
            
            while self._running:
                # Read audio frame (32ms at 16kHz)
                frame = self._recorder.read()
                
                if self._recording:
                    # Collect audio for transcription
                    self._audio_buffer.extend(frame)
                    
                    # Check recording duration
                    elapsed = (time.time() - self._record_start_time)
                    if elapsed >= self._settings.WHISPER_RECORD_SECONDS:
                        self._stop_recording_and_transcribe()
                    continue
                
                # Check for wake word
                result = self._porcupine.process(frame)
                
                if result >= 0:
                    keyword_index = result
                    keyword = self._settings.WAKE_WORDS[keyword_index]
                    confidence = 0.95  # Porcupine doesn't give confidence scores
                    
                    logger.info("Wake word detected: '%s' (idx=%d)", keyword, keyword_index)
                    self._emit_event(WakeWordEvent(
                        type="wake",
                        text=keyword,
                        state=WakeWordState.WAKE_DETECTED,
                        confidence=confidence,
                    ))
                    
                    # Start recording
                    self._start_recording()
                
                # Small sleep to prevent busy-waiting on weak hardware
                if not self._recording:
                    time.sleep(0.005)  # 5ms = ~200Hz polling, fine for voice
        
        except Exception as e:
            logger.error("Wake word detection loop error: %s", e)
            self._set_state(WakeWordState.ERROR)
            self._emit_event(WakeWordEvent(
                type="error",
                error=f"Detection loop: {e}",
                state=WakeWordState.ERROR,
            ))
        finally:
            try:
                self._recorder.stop()
            except Exception:
                pass
    
    def _start_recording(self) -> None:
        """Start recording audio after wake word detection."""
        self._audio_buffer = []
        self._recording = True
        self._record_start_time = time.time()
        self._set_state(WakeWordState.WAKE_DETECTED)
        
        # Start a timeout thread (in case recording hangs)
        threading.Timer(
            self._settings.WHISPER_RECORD_SECONDS + 2.0,
            self._recording_timeout,
        ).start()
    
    def _recording_timeout(self) -> None:
        """Timeout handler — forces transcription if recording is stuck."""
        if self._recording:
            logger.warning("Recording timeout — forcing transcription")
            self._stop_recording_and_transcribe()
    
    def _stop_recording_and_transcribe(self) -> None:
        """Stop recording and queue audio for Whisper transcription."""
        if not self._recording:
            return
        
        self._recording = False
        self._set_state(WakeWordState.TRANSCRIBING)
        
        # Convert signed int16 samples from PvRecorder to float32 waveform for Whisper
        import numpy as np

        if not self._audio_buffer:
            self._set_state(WakeWordState.IDLE)
            return

        audio_data = (
            np.asarray(self._audio_buffer, dtype=np.int16).astype(np.float32) / 32768.0
        )

        # Queue for transcription
        self._transcription_queue.put(audio_data)
        
        logger.debug("Recording stopped (%d frames, %.1f seconds)",
            len(self._audio_buffer),
            len(self._audio_buffer) / 16000 if self._audio_buffer else 0)
    
    def _transcription_worker(self) -> None:
        """
        Background thread for Whisper transcription.
        
        Processes audio from the transcription queue. Whisper runs on CPU
        (int8 quantized) which takes ~1-3 seconds for 5s of audio on i3.
        """
        # Lazy-load Whisper model
        model = None
        
        while self._running:
            try:
                audio_data = self._transcription_queue.get(timeout=1.0)
            except queue.Empty:
                continue
            
            if audio_data is None:
                break
            
            try:
                if model is None:
                    model = self._load_whisper_model()
                
                if model is None:
                    self._emit_event(WakeWordEvent(
                        type="error",
                        error="Whisper model failed to load",
                        state=WakeWordState.ERROR,
                    ))
                    self._set_state(WakeWordState.IDLE)
                    continue
                
                # Transcribe
                logger.debug("Transcribing %d audio samples...", len(audio_data))
                segments, info = model.transcribe(
                    audio_data,
                    beam_size=1,               # Fastest (vs 5 for best quality)
                    best_of=1,
                    temperature=0.0,
                    vad_filter=True,            # Filter out silence
                    vad_parameters={"threshold": 0.5, "min_speech_duration_ms": 250},
                )
                
                text = " ".join(seg.text for seg in segments).strip()
                
                if text:
                    logger.info("Transcription: '%s'", text)
                    self._emit_event(WakeWordEvent(
                        type="transcription",
                        text=text,
                        state=WakeWordState.IDLE,
                    ))
                else:
                    logger.debug("No speech detected in audio")
                
                self._set_state(WakeWordState.IDLE)
                
            except Exception as e:
                logger.error("Transcription error: %s", e)
                self._emit_event(WakeWordEvent(
                    type="error",
                    error=f"Transcription: {e}",
                    state=WakeWordState.IDLE,
                ))
                self._set_state(WakeWordState.IDLE)
    
    def _load_whisper_model(self):
        """
        Lazy-load faster-whisper model.
        
        Model loading takes ~2-3 seconds for 'base' on i3.
        Only loads when first wake word is detected.
        """
        try:
            from faster_whisper import WhisperModel
            
            model_size = self._settings.WHISPER_MODEL_SIZE
            compute_type = self._settings.WHISPER_COMPUTE_TYPE
            device = self._settings.WHISPER_DEVICE
            
            logger.info("Loading Whisper model '%s' (%s, %s)...", model_size, device, compute_type)
            
            model = WhisperModel(
                model_size_or_path=model_size,
                device=device,
                compute_type=compute_type,
                cpu_threads=2,  # i3 has 2 physical cores
                num_workers=1,
            )
            
            logger.info("Whisper model loaded.")
            return model
        
        except ImportError:
            logger.error("faster-whisper not installed. Install: pip install faster-whisper")
            return None
        except Exception as e:
            logger.error("Failed to load Whisper model: %s", e)
            return None


@lru_cache(maxsize=1)
def get_wake_word_daemon() -> WakeWordDaemon:
    """
    Return the singleton WakeWordDaemon instance.
    
    Returns:
        WakeWordDaemon: The singleton daemon instance.
    """
    return WakeWordDaemon()
