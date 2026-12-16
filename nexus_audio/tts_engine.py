"""
NEXUS AI v4.0 — edge-tts multi-profile speech engine.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Text-to-speech using edge-tts (Microsoft Edge's TTS engine) with
pygame mixer for non-blocking playback. Supports 5 distinct voice
profiles for different interaction modes.

Memory-optimized: Temp MP3 files are cleaned within 30 seconds of
playback. pygame mixer runs on a dedicated audio sub-system.

Audio tap integration: Decodes MP3 to PCM for real-time FFT analysis
by the ring overlay.
"""

import asyncio
from concurrent.futures import Future, ThreadPoolExecutor
import logging
import os
import queue
import shutil
import sys
import tempfile
import threading
import time
from enum import Enum
from typing import Optional, Dict, Any, List, Tuple
from functools import lru_cache

from nexus_config.settings import get_settings, APP_ROOT
from nexus_brain.service_lifecycle import ServiceBase

logger = logging.getLogger("nexus.tts")


def ensure_kokoro_models() -> bool:
    """Check that local Kokoro weights exist; weights are never bundled."""
    model_dir = APP_ROOT / "models" / "tts"
    return (model_dir / "kokoro-v1.0.int8.onnx").exists() and (model_dir / "voices-v1.0.bin").exists()


# ─── Voice Profiles ──────────────────────────────────────────────────────────

class VoiceProfile(str, Enum):
    """
    TTS voice profiles for different interaction modes.
    
    NEXUS_PRIME:    Default — authoritative, clear, professional (default female en-US)
    NEXUS_ALERT:    Urgent — faster, higher pitch for warnings and errors
    NEXUS_CASUAL:   Friendly — warm tone for greetings and casual chat
    NEXUS_TECHNICAL: Precise — slower, clear enunciation for code and technical content
    NEXUS_FEMALE:   Alternative — a different voice option
    NEXUS_CYBER:    Synthetic metallic Ultron/Jarvis resonator voice with pitch + DSP FX
    """
    NEXUS_PRIME = "en-US-AriaNeural"
    NEXUS_ALERT = "en-US-GuyNeural"
    NEXUS_CASUAL = "en-US-JennyNeural"
    NEXUS_TECHNICAL = "en-US-EricNeural"
    NEXUS_FEMALE = "en-GB-SoniaNeural"
    NEXUS_CYBER = "en-US-ChristopherNeural"
    
    @classmethod
    def from_name(cls, name: str) -> "VoiceProfile":
        """Get VoiceProfile from profile name (e.g., 'NEXUS_PRIME' or 'ULTRON')."""
        norm = (name or "").strip().upper()
        if norm in {"ULTRON", "CYBER", "NEXUS_ULTRON"}:
            return cls.NEXUS_CYBER
        try:
            return cls[norm]
        except KeyError:
            return cls.NEXUS_PRIME


# Profile → style override map
VOICE_STYLES: Dict[VoiceProfile, Dict[str, Any]] = {
    VoiceProfile.NEXUS_PRIME: {"style": "newscast-formal", "rate": "+10%"},
    VoiceProfile.NEXUS_ALERT: {"style": "angry", "rate": "+20%"},
    VoiceProfile.NEXUS_CASUAL: {"style": "cheerful", "rate": "+5%"},
    VoiceProfile.NEXUS_TECHNICAL: {"style": "narration-professional", "rate": "-10%"},
    VoiceProfile.NEXUS_FEMALE: {"style": "gentle", "rate": "+0%"},
    VoiceProfile.NEXUS_CYBER: {"style": "newscast-formal", "rate": "+4%", "pitch": "-12Hz", "cyber_fx": True},
}


def clean_text_for_speech(text: str) -> str:
    """Strip markdown, <think> blocks, code backticks, and URLs so TTS sounds natural."""
    import re
    if not text:
        return ""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<think>.*", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    cleaned = re.sub(r"```[\s\S]*?```", " code snippet ", cleaned)
    cleaned = re.sub(r"[*_`#>~|]", "", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def apply_cyber_fx(samples, sample_rate: int = 24000):
    """Apply subtle metallic Ultron/cyber resonator DSP using pure NumPy (no scipy required)."""
    import numpy as np
    arr = np.asarray(samples, dtype=np.float32)
    if arr.size < 64:
        return arr

    # Comb resonator (11.6 ms delay) + tight room echo (28 ms) via vectorized slice shifts
    d1 = max(1, int(sample_rate * 0.0116))
    d2 = max(1, int(sample_rate * 0.028))
    comb = arr.copy()
    if comb.shape[0] > d1:
        comb[d1:] += 0.30 * arr[:-d1]
    echo = comb.copy()
    if echo.shape[0] > d2:
        echo[d2:] += 0.16 * comb[:-d2]

    # Subtle 115 Hz ring modulation for synthetic vocoder edge
    t = np.arange(echo.shape[0], dtype=np.float32) / float(sample_rate)
    carrier = np.sin(2.0 * np.pi * 115.0 * t)
    mod = echo * (0.94 + 0.06 * carrier)

    # Smooth high-end harshness (0.85 * x[n] + 0.15 * x[n-1]) + soft tanh saturation
    warm = mod.copy()
    warm[1:] = 0.84 * mod[1:] + 0.16 * mod[:-1]
    return np.tanh(warm * 1.12).astype(np.float32)


# ─── TTS Engine ──────────────────────────────────────────────────────────────

MAX_TTS_TEXT_LENGTH = 1000  # Characters — longer text is truncated with warning
MAX_TEMP_AGE = 30  # Seconds — temp files cleaned after this time

# Audio tap callback (set by overlay integration)
_tts_audio_tap_callback: Optional[callable] = None


def set_tts_audio_tap_callback(callback: callable) -> None:
    """Set the callback for TTS audio data (called with PCM bytes)."""
    global _tts_audio_tap_callback
    _tts_audio_tap_callback = callback


# Audio failure callback (set by the overlay so the HUD can show a warning)
_tts_failure_callback: Optional[callable] = None


def set_tts_failure_callback(callback: callable) -> None:
    """Set the callback used when every TTS audio backend fails."""
    global _tts_failure_callback
    _tts_failure_callback = callback


def _decode_mp3_to_pcm(mp3_path: str) -> Optional[bytes]:
    """
    Decode MP3 file to raw PCM bytes (16-bit, mono, 16kHz).
    
    Uses pydub with ffmpeg if available, falls back to None.
    """
    # pydub's MP3 decoder shells out to ffmpeg/ffprobe. Do not import pydub
    # unless both binaries exist, otherwise PyInstaller builds without ffmpeg
    # emit NeedDownloadError/FileNotFoundError on every synthesis.
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        logger.debug("MP3 decode skipped: ffmpeg/ffprobe not available on PATH")
        return None

    try:
        from pydub import AudioSegment
        
        # Load MP3
        audio = AudioSegment.from_mp3(mp3_path)
        
        # Convert to 16kHz mono 16-bit PCM
        audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
        
        # Return raw bytes
        return audio.raw_data
        
    except Exception as e:
        logger.debug("MP3 decode failed (ffmpeg may not be available): %s", e)
        return None


class TTSEngine(ServiceBase):
    """
    Non-blocking text-to-speech engine with lifecycle management.
    
    Uses edge-tts for online synthesis and pygame.mixer for playback.
    Both operations are async-compatible via thread pool execution.
    
    Usage:
        tts = get_tts_engine()
        async with tts.lifespan():
            await tts.say("Hello, I am NEXUS AI")
            await tts.say("Warning!", profile=VoiceProfile.NEXUS_ALERT)
            await tts.stop()
    """
    
    def __init__(self):
        super().__init__("tts")
        self._settings = get_settings()
        self._current_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._speech_queue: "queue.Queue[Tuple[int, Optional[str], Optional[VoiceProfile], Optional[Future]]]" = queue.Queue()
        self._generation_id: int = 0
        self._active_stream_gen: Optional[int] = None
        self._presynth_pool: ThreadPoolExecutor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="nexus-tts-pre")
        self._current_presynth_future: Optional[Future] = None
        self._active_sapi_proc: Optional[Any] = None
        self._speaking_active: bool = False
        self._last_backend: str = "edge_tts"
        self._edge_disabled_until: float = 0.0
        self._sapi_worker_proc: Optional[Any] = None
        self._sapi_worker_lock = threading.Lock()
        self._pygame_initialized = False
        self._init_lock = threading.Lock()
        self._last_failure_warn: float = 0.0
        self._pcm_ring = bytearray()
        self._raw_output = None
        
        # Track temp files for cleanup
        self._temp_files: List[str] = []
        self._cleanup_thread: Optional[threading.Thread] = None
    
    def _init_pygame(self) -> None:
        """Initialize pygame mixer for audio playback (safe to call again)."""
        if self._pygame_initialized:
            return
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(
                    frequency=24000,
                    size=-16,
                    channels=1,
                    buffer=self._settings.AUDIO_BUFFER_SIZE,
                )
                pygame.mixer.init()
            self._pygame_initialized = True
            logger.info("TTS audio output ready (pygame mixer, %dHz)",
                24000)
        except Exception as e:
            self._pygame_initialized = False
            logger.warning("pygame mixer init failed: %s", e)

    def warmup_async(self) -> None:
        """Pre-warm persistent SAPI5 / audio output in background so first reply is instant."""
        def _warm():
            if sys.platform == "win32":
                self._ensure_sapi_worker()
            self._ensure_playback_ready()

        threading.Thread(target=_warm, daemon=True, name="nexus-tts-warmup").start()

    def _ensure_playback_ready(self) -> bool:
        """
        Lazily start the audio output path.

        The live app never runs the service lifespan, so pygame mixer was never
        initialised and every non-blocking say() played into nothing. Start it
        on first use instead, from whichever thread speaks.
        """
        if self._pygame_initialized:
            return True
        with self._init_lock:
            if not self._pygame_initialized:
                self._init_pygame()
            return self._pygame_initialized

    def _synthesize_kokoro(self, text: str, voice: str = "af_heart") -> Optional[bytes]:
        """Synthesize raw 24 kHz PCM through kokoro-onnx, or return None for SAPI fallback."""
        if not ensure_kokoro_models():
            return None
        try:
            from kokoro_onnx import Kokoro
            model_dir = APP_ROOT / "models" / "tts"
            kokoro = Kokoro(str(model_dir / "kokoro-v1.0.int8.onnx"), str(model_dir / "voices-v1.0.bin"))
            samples, sample_rate = kokoro.create(text, voice=voice, speed=1.0, lang="en-us")
            import numpy as np
            pcm = np.asarray(samples, dtype=np.float32)
            pcm = np.clip(pcm, -1.0, 1.0)
            return (pcm * 32767).astype("<i2").tobytes()
        except Exception as exc:
            logger.warning("Kokoro synthesis unavailable: %s", exc)
            return None

    def _report_audio_failure(self, message: str, *, once_per: float = 30.0) -> None:
        """Log audio failures at WARNING and warn the HUD, never silently."""
        now = time.monotonic()
        if now - self._last_failure_warn >= once_per:
            self._last_failure_warn = now
            logger.warning("TTS audio output failed: %s", message)
        callback = _tts_failure_callback
        if callable(callback):
            try:
                callback(message)
            except Exception as exc:
                logger.warning("TTS failure callback error: %s", exc)
    
    # ── Service Lifecycle ───────────────────────────────────────────────────
    
    async def _start(self) -> None:
        """Start TTS engine."""
        self._init_pygame()
        
        # Start cleanup thread
        self._cleanup_thread = threading.Thread(
            target=self._cleanup_loop,
            daemon=True,
            name="nexus-tts-cleanup",
        )
        self._cleanup_thread.start()
        
        logger.info("TTSEngine started (profile: %s)", self._settings.DEFAULT_TTS_VOICE)
    
    async def _stop(self) -> None:
        """Stop TTS engine."""
        self._stop_current()
        self._presynth_pool.shutdown(wait=True, cancel_futures=True)
        
        # Stop cleanup thread
        if self._cleanup_thread:
            # The thread is daemon, so it will exit when main thread exits
            pass
        
        # Clean up temp files
        for temp_path in self._temp_files:
            try:
                os.unlink(temp_path)
            except Exception:
                pass
        self._temp_files.clear()
        
        # Quit pygame
        try:
            import pygame
            pygame.mixer.quit()
        except Exception:
            pass
        
        logger.info("TTSEngine stopped")
    
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
        """Check TTS health."""
        if not self._settings.ENABLE_TTS:
            return False, "TTS disabled in settings", {"enabled": False}
        
        if not self._pygame_initialized:
            return False, "pygame mixer not initialized", {"pygame": False}
        
        # Check edge-tts import
        try:
            import edge_tts
            voices = await edge_tts.list_voices()
            return True, "TTS healthy", {
                "pygame": True,
                "edge_tts": True,
                "available_voices": len(voices),
            }
        except Exception as e:
            return False, f"edge-tts error: {e}", {"pygame": True, "edge_tts": False}
    
    # ── Public API ───────────────────────────────────────────────────────────
    
    async def say(
        self,
        text: str,
        profile: Optional[VoiceProfile] = None,
        wait: bool = False,
    ) -> bool:
        """
        Speak the given text sentence-by-sentence using Edge Neural TTS with
        automatic offline fallback (pyttsx3 / Windows SAPI5) and <100ms barge-in.
        """
        if not self._settings.ENABLE_TTS:
            return False

        cleaned = clean_text_for_speech(text)
        if not cleaned:
            return False
        text = cleaned

        if len(text) > MAX_TTS_TEXT_LENGTH:
            logger.warning("TTS text truncated from %d to %d chars", len(text), MAX_TTS_TEXT_LENGTH)
            text = text[:MAX_TTS_TEXT_LENGTH] + "... [truncated]"

        profile = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)

        from nexus_audio.audio_processor import split_sentences

        sentences = split_sentences(text) or [text]

        # Interrupt any active playback and flush previous queued chunks
        self._stop_current()
        with self._lock:
            self._generation_id += 1
            gen_id = self._generation_id
            self._active_stream_gen = None
            self._stop_event.clear()
            self._speaking_active = True
            for sent in sentences:
                pre_fut = self._maybe_presynthesize(sent, profile)
                self._speech_queue.put((gen_id, sent, profile, pre_fut))
            self._speech_queue.put((gen_id, None, profile, None))  # end sentinel

        thread = threading.Thread(
            target=self._run_sentence_worker,
            args=(gen_id,),
            daemon=True,
            name="nexus-tts-playback",
        )
        thread.start()
        self._current_thread = thread

        if wait:
            thread.join()

        return True

    def _maybe_presynthesize(self, text: str, profile: VoiceProfile) -> Optional[Future]:
        """Pre-synthesize MP3 in background while previous sentence plays (when Edge TTS is enabled)."""
        if time.monotonic() < self._edge_disabled_until or not text:
            return None
        try:
            return self._presynth_pool.submit(self._synthesize_edge_file, text, profile)
        except Exception:
            return None

    def begin_sentence_stream(self, profile: Optional[VoiceProfile] = None) -> int:
        """
        Start a live sentence-streaming TTS session. Sentences enqueued via
        `enqueue_sentence()` begin playing immediately while subsequent sentences synthesize.
        Returns the stream generation ID, or 0 if TTS is disabled.
        """
        if not self._settings.ENABLE_TTS:
            return 0
        prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
        self._stop_current()
        with self._lock:
            self._generation_id += 1
            gen_id = self._generation_id
            self._active_stream_gen = gen_id
            self._stop_event.clear()
            self._speaking_active = True

        thread = threading.Thread(
            target=self._run_sentence_worker,
            args=(gen_id, True),
            daemon=True,
            name="nexus-tts-stream-playback",
        )
        thread.start()
        self._current_thread = thread
        logger.debug("Started streaming TTS session gen=%d (%s)", gen_id, prof.name)
        return gen_id

    def enqueue_sentence(
        self,
        text: str,
        *,
        gen_id: Optional[int] = None,
        profile: Optional[VoiceProfile] = None,
    ) -> bool:
        """Queue a single spoken sentence immediately onto the active stream worker."""
        if not self._settings.ENABLE_TTS:
            return False
        cleaned = clean_text_for_speech(text)
        if not cleaned:
            return False
        prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
        with self._lock:
            target_gen = gen_id if gen_id is not None else (self._active_stream_gen or 0)
            if target_gen <= 0 or target_gen != self._generation_id or self._stop_event.is_set():
                return False
            self._speaking_active = True
            pre_fut = self._maybe_presynthesize(cleaned, prof)
            self._speech_queue.put((target_gen, cleaned, prof, pre_fut))
        return True

    def end_sentence_stream(self, gen_id: Optional[int] = None, *, wait: bool = False) -> None:
        """Signal that no more sentences will be enqueued for *gen_id*."""
        with self._lock:
            target_gen = gen_id if gen_id is not None else self._active_stream_gen
            if target_gen and target_gen == self._generation_id:
                self._speech_queue.put((target_gen, None, None, None))
                if self._active_stream_gen == target_gen:
                    self._active_stream_gen = None
        if wait and self._current_thread is not None:
            self._current_thread.join()

    async def speak_sentence_stream(
        self,
        token_stream,
        profile: Optional[VoiceProfile] = None,
    ) -> str:
        """
        Stream LLM tokens, extract completed sentences incrementally (preserving abbreviations/decimals),
        and enqueue each sentence immediately so Sentence 1 speaks while Sentence 2+ generate.
        """
        from nexus_audio.audio_processor import extract_ready_sentences

        prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
        gen_id = self.begin_sentence_stream(profile=prof)
        buf = ""
        full_chunks: List[str] = []
        async for chunk in token_stream:
            if not chunk:
                continue
            buf += chunk
            full_chunks.append(chunk)
            ready, buf = extract_ready_sentences(buf, min_chunk_chars=8, flush_all=False)
            for sent in ready:
                if gen_id:
                    self.enqueue_sentence(sent, gen_id=gen_id, profile=prof)
        if buf.strip():
            tail_sents, _ = extract_ready_sentences(buf, min_chunk_chars=1, flush_all=True)
            for sent in tail_sents:
                if gen_id:
                    self.enqueue_sentence(sent, gen_id=gen_id, profile=prof)
        if gen_id:
            self.end_sentence_stream(gen_id=gen_id, wait=False)
        return "".join(full_chunks)

    async def say_stream(
        self,
        token_stream,
        profile: Optional[VoiceProfile] = None,
    ) -> str:
        """Stream LLM tokens sentence-by-sentence into TTS for minimal TTFA."""
        return await self.speak_sentence_stream(token_stream, profile=profile)

    def synthesize_to_bytes(
        self,
        text: str,
        profile: Optional[VoiceProfile] = None,
    ) -> tuple[bytes, str]:
        """Synthesize *text* into audio bytes (MP3 via edge-tts) for voice replies."""
        from pathlib import Path as _Path

        cleaned = clean_text_for_speech(text) or text.strip()
        if not cleaned:
            return b"", "reply.mp3"
        prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
        temp_path = None
        if time.monotonic() < self._edge_disabled_until:
            return b"", "reply.mp3"

        try:
            temp_path = self._synthesize_edge_file(cleaned, prof)
            return _Path(temp_path).read_bytes(), "reply.mp3"
        except Exception:
            return b"", "reply.mp3"
        finally:
            if temp_path:
                self._cleanup_file(temp_path)

    def _run_sentence_worker(self, gen_id: int, blocking_wait: bool = False) -> None:
        try:
            while not self._stop_event.is_set() and gen_id == self._generation_id:
                try:
                    item = self._speech_queue.get(timeout=0.05 if blocking_wait else 0.0)
                except queue.Empty:
                    if blocking_wait:
                        continue
                    break
                item_gen, sentence, prof, pre_fut = item
                if item_gen != self._generation_id or self._stop_event.is_set():
                    if pre_fut is not None:
                        pre_fut.cancel()
                    break
                if sentence is None:
                    break
                self._current_presynth_future = pre_fut
                try:
                    self._synthesize_and_play(sentence, prof, gen_id=gen_id)
                finally:
                    self._current_presynth_future = None
        finally:
            if gen_id == self._generation_id:
                self._speaking_active = False

    def _synthesize_edge_file(self, text: str, profile: VoiceProfile) -> str:
        import edge_tts

        voice = profile.value
        style = VOICE_STYLES.get(profile, {})
        rate = str(style.get("rate", self._settings.TTS_SPEAKING_RATE))
        pitch = style.get("pitch")
        comm_kwargs = {"voice": voice, "rate": rate}
        if pitch:
            comm_kwargs["pitch"] = str(pitch)

        communicate = edge_tts.Communicate(text, **comm_kwargs)
        temp_dir = APP_ROOT / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False, dir=str(temp_dir))
        temp_path = tmp.name
        tmp.close()

        async def _synthesize():
            await asyncio.wait_for(communicate.save(temp_path), timeout=2.0)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(_synthesize())
        finally:
            loop.close()
        return temp_path

    def _aborted(self, gen_id: Optional[int]) -> bool:
        """True when playback was stopped or replaced by a newer utterance."""
        return self._stop_event.is_set() or (
            gen_id is not None and gen_id != self._generation_id
        )

    def _synthesize_and_play(
        self,
        text: str,
        profile: Optional[VoiceProfile],
        *,
        gen_id: Optional[int] = None,
    ) -> None:
        """Synthesize sentence via Edge TTS, with automatic offline SAPI5 fallback."""
        pre_synth_future = getattr(self, "_current_presynth_future", None)
        self._current_presynth_future = None
        if self._aborted(gen_id):
            if pre_synth_future is not None:
                pre_synth_future.cancel()
            return

        prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
        temp_path = None
        if time.monotonic() < self._edge_disabled_until:
            if pre_synth_future is not None:
                pre_synth_future.cancel()
            self._speak_sapi_offline(text)
            return

        try:
            style = VOICE_STYLES.get(prof, {})
            if pre_synth_future is not None:
                temp_path = pre_synth_future.result(timeout=2.2)
            else:
                temp_path = self._synthesize_edge_file(text, prof)
            self._last_backend = "edge_tts"

            if self._aborted(gen_id):
                self._cleanup_file(temp_path)
                temp_path = None
                return

            with self._lock:
                self._temp_files.append(temp_path)

            pcm_data = _decode_mp3_to_pcm(temp_path)
            if pcm_data and _tts_audio_tap_callback:
                try:
                    _tts_audio_tap_callback(pcm_data)
                except Exception as e:
                    logger.debug("TTS audio tap callback error: %s", e)

            use_cyber = bool(style.get("cyber_fx")) or os.getenv("NEXUS_CYBER_FX", "") == "1"
            if use_cyber and pcm_data:
                try:
                    import numpy as np
                    import sounddevice as sd

                    arr = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32) / 32768.0
                    fx = apply_cyber_fx(arr, sample_rate=16000)
                    sd.play(fx, samplerate=16000)
                    sd.wait()
                    return
                except Exception as fx_err:
                    logger.warning("Cyber FX playback failed (%s); using pygame", fx_err)

            # The live app never starts the service lifespan, so make sure the
            # speaker output exists before we try to play the clip.
            if not self._ensure_playback_ready():
                if self._aborted(gen_id):
                    return
                self._report_audio_failure("speaker output unavailable (pygame mixer)")
                self._speak_sapi_offline(text)
                return

            if not self._play_mp3(temp_path) and not self._aborted(gen_id):
                logger.warning("pygame could not play the TTS clip; using offline TTS fallback")
                self._speak_sapi_offline(text)

        except ImportError:
            if self._aborted(gen_id):
                return
            logger.warning("edge-tts not installed; falling back to offline TTS")
            self._speak_sapi_offline(text)
        except Exception as e:
            if self._aborted(gen_id):
                return
            self._edge_disabled_until = time.monotonic() + 600.0
            logger.warning("Edge TTS failed (%s); disabling Edge TTS for 10m and using offline TTS", e)
            self._speak_sapi_offline(text)
        finally:
            if temp_path:
                threading.Timer(MAX_TEMP_AGE, self._cleanup_file, args=[temp_path]).start()

    def _speak_sapi_offline(self, text: str) -> None:
        """
        Offline TTS fallback that is safe from any thread.

        Windows SAPI5 runs in a child PowerShell process, so it has no COM
        apartment requirements and works from the TTS worker thread. pyttsx3
        is only a secondary option because it needs COM on the calling thread.
        """
        if self._stop_event.is_set():
            return

        if sys.platform == "win32" and self._speak_windows_sapi(text):
            return

        try:
            import pythoncom  # type: ignore

            pythoncom.CoInitialize()
        except Exception:
            pass

        try:
            import pyttsx3

            self._last_backend = "pyttsx3"
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return
        except Exception as e:
            logger.warning("pyttsx3 offline TTS unavailable: %s", e)

        self._last_backend = "offline_noop"
        self._report_audio_failure(
            "all audio backends failed (edge-tts, pygame, Windows SAPI5)"
        )

    def _ensure_sapi_worker(self):
        """Start or reuse a persistent hidden PowerShell SAPI5 worker (<30ms per sentence)."""
        import base64
        import subprocess

        with self._sapi_worker_lock:
            if self._sapi_worker_proc is not None and self._sapi_worker_proc.poll() is None:
                return self._sapi_worker_proc

            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate = 1; "
                "Write-Output 'READY'; "
                "[Console]::Out.Flush(); "
                "while (($line = [Console]::In.ReadLine()) -ne $null) { "
                "if ($line -eq '__EXIT__') { break }; "
                "$txt = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($line)); "
                "$s.Speak($txt); "
                "Write-Output 'DONE'; "
                "[Console]::Out.Flush() "
                "}"
            )
            encoded = base64.b64encode(ps_script.encode("utf-16-le")).decode("ascii")
            try:
                proc = subprocess.Popen(
                    [
                        "powershell",
                        "-NoProfile",
                        "-NonInteractive",
                        "-WindowStyle",
                        "Hidden",
                        "-EncodedCommand",
                        encoded,
                    ],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                ready = proc.stdout.readline().strip() if proc.stdout else ""
                if ready != "READY" or proc.poll() is not None:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    return None
                self._sapi_worker_proc = proc
                return proc
            except Exception as e:
                logger.warning("Persistent SAPI5 worker could not start: %s", e)
                return None

    def _speak_windows_sapi(self, text: str) -> bool:
        """Speak through persistent Windows SAPI5 worker (instant playback, <50ms barge-in)."""
        import base64

        safe_text = (text or "").replace("\r", " ").replace("\n", " ").strip()[:600]
        if not safe_text:
            return False

        proc = self._ensure_sapi_worker()
        if proc is None or proc.stdin is None or proc.stdout is None:
            return False

        payload = base64.b64encode(safe_text.encode("utf-8")).decode("ascii")
        self._last_backend = "sapi5"
        self._active_sapi_proc = proc
        done_event = threading.Event()
        read_err: List[Optional[Exception]] = [None]

        def _wait_done():
            try:
                line = proc.stdout.readline()
                if not line:
                    read_err[0] = RuntimeError("SAPI5 worker closed stdout")
            except Exception as exc:
                read_err[0] = exc
            finally:
                done_event.set()

        reader = threading.Thread(target=_wait_done, daemon=True, name="nexus-sapi-wait")
        try:
            proc.stdin.write(payload + "\n")
            proc.stdin.flush()
            reader.start()

            deadline = time.monotonic() + 30.0
            while not done_event.wait(0.01):
                if self._stop_event.is_set() or time.monotonic() >= deadline:
                    with self._sapi_worker_lock:
                        try:
                            proc.kill()
                        except Exception:
                            pass
                        if self._sapi_worker_proc is proc:
                            self._sapi_worker_proc = None
                    return True
            if read_err[0] is not None:
                with self._sapi_worker_lock:
                    if self._sapi_worker_proc is proc:
                        self._sapi_worker_proc = None
                return False
            return True
        except Exception as e:
            logger.warning("Windows SAPI5 playback error: %s", e)
            with self._sapi_worker_lock:
                try:
                    proc.kill()
                except Exception:
                    pass
                if self._sapi_worker_proc is proc:
                    self._sapi_worker_proc = None
            return False
        finally:
            self._active_sapi_proc = None
    
    def _play_mp3(self, file_path: str) -> bool:
        """
        Play an MP3 file using pygame mixer.

        Blocks until playback finishes or stop is requested.
        Returns True when the clip played or playback was stopped on purpose,
        and False when the mixer could not play it at all.
        """
        if not self._pygame_initialized and not self._ensure_playback_ready():
            return False

        try:
            import pygame

            if self._stop_event.is_set():
                return True

            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()

            # Wait for playback to finish (checking stop event)
            while pygame.mixer.music.get_busy():
                if self._stop_event.wait(0.01):
                    pygame.mixer.music.stop()
                    break
            return True

        except Exception as e:
            self._report_audio_failure(f"pygame playback error: {e}")
            return False
    
    def _stop_current(self) -> None:
        """Stop any currently playing audio and flush pending queued sentences (<100ms)."""
        self._stop_event.set()
        self._speaking_active = False
        with self._lock:
            self._generation_id += 1
            self._active_stream_gen = None
            while not self._speech_queue.empty():
                try:
                    item = self._speech_queue.get_nowait()
                    if isinstance(item, tuple) and len(item) >= 4 and item[3] is not None:
                        item[3].cancel()
                except queue.Empty:
                    break
        if self._active_sapi_proc is not None:
            proc = self._active_sapi_proc
            try:
                proc.terminate()
            except Exception:
                pass
            if getattr(self, "_sapi_worker_proc", None) is proc:
                self._sapi_worker_proc = None
            self._active_sapi_proc = None
        try:
            import pygame

            if self._pygame_initialized:
                pygame.mixer.music.stop()
        except Exception:
            pass
        self._current_thread = None

    def barge_in(self) -> float:
        """Immediately interrupt active TTS for real-time user speech; returns elapsed ms."""
        t0 = time.perf_counter()
        self._stop_current()
        return (time.perf_counter() - t0) * 1000.0

    def flush_playback(self) -> float:
        """Clear queued PCM immediately for sub-50 ms barge-in."""
        t0 = time.perf_counter()
        self._pcm_ring.clear()
        if self._raw_output is not None:
            try:
                self._raw_output.stop()
            except Exception:
                pass
        return (time.perf_counter() - t0) * 1000.0

    def stream_kokoro_pcm(self, pcm_bytes: bytes) -> None:
        """Push raw 24 kHz PCM to the callback ring and TTS audio tap."""
        if not pcm_bytes:
            return
        self._pcm_ring.extend(pcm_bytes)
        if _tts_audio_tap_callback:
            try:
                _tts_audio_tap_callback(pcm_bytes)
            except Exception:
                pass

    async def stop(self) -> None:
        """Stop current speech and clear queue."""
        self._stop_current()
    
    def _cleanup_file(self, file_path: Optional[str], _attempts: int = 0) -> None:
        """Remove a temp file, retrying while Windows still holds the handle."""
        if not file_path:
            return
        if not os.path.exists(file_path):
            with self._lock:
                if file_path in self._temp_files:
                    self._temp_files.remove(file_path)
            return
        try:
            os.unlink(file_path)
            with self._lock:
                if file_path in self._temp_files:
                    self._temp_files.remove(file_path)
        except OSError:
            # Windows keeps the MP3 locked while pygame reads it.
            if _attempts < 5:
                threading.Timer(
                    5.0, self._cleanup_file, args=[file_path, _attempts + 1]
                ).start()
    
    def _cleanup_loop(self) -> None:
        """Periodic cleanup of old temp files."""
        while True:
            time.sleep(60)
            try:
                now = time.time()
                temp_dir = APP_ROOT / "temp"
                if temp_dir.exists():
                    for f in temp_dir.glob("*.mp3"):
                        try:
                            age = now - f.stat().st_mtime
                            if age > MAX_TEMP_AGE:
                                f.unlink()
                        except Exception:
                            pass
            except Exception:
                pass
    
    def is_speaking(self) -> bool:
        """Check if audio is currently playing or queued."""
        if self._speaking_active and not self._stop_event.is_set():
            return True
        if self._pygame_initialized:
            try:
                import pygame

                return bool(pygame.mixer.music.get_busy())
            except Exception:
                pass
        return False


@lru_cache(maxsize=1)
def get_tts_engine() -> TTSEngine:
    """
    Return the singleton TTSEngine instance.
    
    Returns:
        TTSEngine: The singleton TTS engine instance.
    """
    return TTSEngine()
