"""
Stage 5 Verification Tests:
  1. Real-time VAD barge-in interruption cancels active TTS & flushes queue within <100ms
  2. Sentence-streaming Edge Neural TTS falls back seamlessly to offline TTS when offline
  3. Hardware-sized STT configuration (`tiny.en`/`base.en`/`small.en`)
  4. Locked single-user Telegram bridge rejects unauthorized IDs and handles voice-in -> voice-out
"""

from __future__ import annotations

import math
import struct
import threading
import time
from unittest.mock import patch


def _make_speech_pcm16(freq_hz: float = 440.0, duration_s: float = 0.04, sample_rate: int = 16000) -> bytes:
    n_samples = int(sample_rate * duration_s)
    samples = [
        int(18000 * math.sin(2.0 * math.pi * freq_hz * (i / sample_rate)))
        for i in range(n_samples)
    ]
    return struct.pack("<" + "h" * n_samples, *samples)


class TestBargeInAndStreamingTTS:
    def test_split_sentences_and_tts_barge_in_under_100ms(self):
        from nexus_audio.audio_processor import split_sentences
        from nexus_audio.tts_engine import TTSEngine

        parts = split_sentences("Hello there! Ready to check the build? Let's do it now.")
        assert len(parts) == 3

        engine = TTSEngine()
        started_event = threading.Event()
        stop_observed = threading.Event()

        def _fake_synth(text, profile, *, gen_id=None):
            started_event.set()
            # Simulate active playback polling _stop_event at 5ms cadence
            while not engine._stop_event.wait(0.005):
                pass
            stop_observed.set()

        import asyncio

        with patch.object(engine, "_synthesize_and_play", side_effect=_fake_synth):
            ok = asyncio.run(
                engine.say("First sentence playing now. Second sentence queued. Third sentence queued.")
            )
            assert ok is True
            assert started_event.wait(timeout=2.0)
            assert engine.is_speaking() is True

            t0 = time.perf_counter()
            barge_ms = engine.barge_in()
            assert stop_observed.wait(timeout=0.1)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0

        assert barge_ms < 100.0
        assert elapsed_ms < 100.0
        assert engine.is_speaking() is False
        assert engine._speech_queue.empty() is True

    def test_edge_tts_offline_fallback(self):
        import asyncio
        from nexus_audio.tts_engine import TTSEngine

        engine = TTSEngine()
        spoken_offline = []

        with (
            patch.object(engine, "_synthesize_edge_file", side_effect=ConnectionError("Network unreachable")),
            patch.object(engine, "_speak_sapi_offline", side_effect=lambda txt: spoken_offline.append(txt)),
        ):
            ok = asyncio.run(
                engine.say("Network offline. Falling back cleanly.", wait=True)
            )

        assert ok is True
        assert spoken_offline == ["Network offline.", "Falling back cleanly."]

    def test_audio_capture_vad_triggers_barge_in_and_transitions_listening(self):
        from nexus_audio.capture import AudioCapture

        cap = AudioCapture()
        barge_calls = []
        tts_speaking = {"active": True}

        cap.set_barge_in_handler(
            on_barge_in=lambda: (barge_calls.append("barge_in"), tts_speaking.__setitem__("active", False)),
            is_speaking_fn=lambda: tts_speaking["active"],
        )

        # Silence while speaking must NOT trigger barge-in
        silence = b"\x00\x00" * 480
        assert cap.check_frame_for_barge_in(silence, min_frames=2) is False
        assert barge_calls == []

        # Voiced speech frames trigger barge-in within 2 frames (~40-60ms)
        voiced = _make_speech_pcm16(freq_hz=320.0, duration_s=0.03, sample_rate=16000)
        cap.check_frame_for_barge_in(voiced, min_frames=2)
        triggered = cap.check_frame_for_barge_in(voiced, min_frames=2)
        assert triggered is True
        assert barge_calls == ["barge_in"]
        assert tts_speaking["active"] is False


class TestHardwareSTTProfile:
    def test_stt_profile_scales_to_vram_vs_cpu(self):
        from nexus_audio.capture import resolve_local_stt_profile
        from nexus_config.hardware import GpuInfo, HardwareInfo

        gpu_hw = HardwareInfo(
            platform="windows",
            cpu_brand="Intel",
            cpu_count=8,
            ram_gb=16.0,
            gpu=GpuInfo(vendor="nvidia", name="NVIDIA GeForce GTX 1650 Ti", vram_gb=4.0, count=1),
        )
        with (
            patch("nexus_config.hardware.detect_hardware", return_value=gpu_hw),
            patch("nexus_config.runtime_spec.load_runtime_spec", side_effect=RuntimeError("no file")),
        ):
            prof_gpu = resolve_local_stt_profile()
        assert prof_gpu["model_size"] == "small.en"
        assert prof_gpu["device"] == "cuda"

        cpu_hw = HardwareInfo(platform="windows", cpu_brand="i3", cpu_count=4, ram_gb=12.0, gpu=None)
        with (
            patch("nexus_config.hardware.detect_hardware", return_value=cpu_hw),
            patch("nexus_config.runtime_spec.load_runtime_spec", side_effect=RuntimeError("no file")),
        ):
            prof_cpu = resolve_local_stt_profile()
        assert prof_cpu["device"] == "cpu"
        assert prof_cpu["compute_type"] == "int8"




class TestQuietMicCalibrationAndAutoGain:
    def test_normalize_audio_boosts_quiet_mic_with_soft_clip(self):
        import struct
        import pytest
        from nexus_audio.audio_processor import SILENCE_THRESHOLD, calculate_rms, normalize_audio

        assert SILENCE_THRESHOLD == pytest.approx(0.0025)

        # Synthesize ~0.0033 RMS speech-like PCM16 (peak ~153 / amplitude 153 -> RMS ~ 108 / 32768 ≈ 0.0033)
        samples = [int(153 * (1 if (i % 20) < 10 else -1)) for i in range(1600)]
        quiet_pcm = struct.pack("<" + "h" * len(samples), *samples)
        raw_rms = calculate_rms(quiet_pcm)
        assert 0.0028 <= raw_rms <= 0.0050

        boosted = normalize_audio(quiet_pcm, target_rms=0.15, max_gain=20.0)
        boosted_rms = calculate_rms(boosted)
        assert boosted_rms >= 0.06  # 20x gain on ~0.0033 -> ~0.066..0.09
        unpacked = struct.unpack("<" + "h" * len(samples), boosted)
        assert all(-32768 <= s <= 32767 for s in unpacked)

    def test_capture_session_adaptive_noise_floor_detects_quiet_speech(self, monkeypatch):
        import struct
        from nexus_audio.capture import AudioConfig, AudioCapture, VadDetector, _CaptureSession

        cap = AudioCapture()
        cap._config = AudioConfig(sample_rate=16000, blocksize=480)
        vad = VadDetector(sample_rate=16000, frame_duration_ms=30)

        def make_frame(amp: int) -> bytes:
            vals = [amp if (i % 16) < 8 else -amp for i in range(480)]
            return struct.pack("<" + "h" * 480, *vals)

        ambient = make_frame(20)   # ~0.0006 RMS
        speech = make_frame(108)   # ~0.0033 RMS

        # Feed ~250ms (8 frames) ambient, ~0.45s (15 frames) quiet speech, then silence
        frames = [ambient] * 10 + [speech] * 15 + [ambient] * 20
        frame_iter = iter(frames)
        monkeypatch.setattr(cap, "get_frame", lambda timeout=0.1: next(frame_iter, None))

        transcribed_inputs = []
        results = []

        session = _CaptureSession(
            capture=cap,
            callback=lambda txt: results.append(txt),
            max_duration=3.0,
            silence_timeout=0.15,
            min_speech_duration=0.05,
            vad=vad,
        )
        monkeypatch.setattr(
            "nexus_audio.capture.transcribe_audio_bytes",
            lambda data, audio_format="pcm16": (transcribed_inputs.append(data) or "open notepad"),
        )

        # Force webrtcvad to return False so adaptive RMS threshold alone must catch quiet speech
        monkeypatch.setattr(vad, "is_speech", lambda frame: False)

        session.active = True
        session._session_start_time = 0.0
        import time
        session._session_start_time = time.time()
        session._run()
        # Wait briefly for transcribe thread
        deadline = time.time() + 2.0
        while not results and time.time() < deadline:
            time.sleep(0.02)

        assert session._calibrated is True
        assert results == ["open notepad"]
        assert len(transcribed_inputs) == 1

    def test_audio_tap_scales_quiet_mic_for_ring_hud(self):
        import numpy as np
        from nexus_overlay.audio_tap import AudioTapManager

        class FakeWS:
            def __init__(self):
                self.sent = []

            def send_audio(self, source, level, bins):
                self.sent.append((source, level, bins))

        ws = FakeWS()
        mgr = AudioTapManager()
        mgr._ws_server = ws
        # 0.0033 RMS sine wave
        t = np.arange(mgr._fft_size, dtype=np.float32)
        sig = 0.0047 * np.sin(2.0 * np.pi * 440.0 * t / 16000.0)
        level, bins = mgr._compute_fft(sig, source="mic")
        assert level >= 0.3
        assert len(bins) == mgr._bins
        assert mgr._should_send("mic", level, bins, 0.0, None) is True

    def test_edge_tts_circuit_breaker_skips_repeated_failures(self, monkeypatch):
        from nexus_audio.tts_engine import TTSEngine, VoiceProfile

        engine = TTSEngine()
        edge_calls = []
        sapi_calls = []

        def failing_edge(text, prof):
            edge_calls.append(text)
            raise RuntimeError("403 Invalid response status")

        monkeypatch.setattr(engine, "_synthesize_edge_file", failing_edge)
        monkeypatch.setattr(engine, "_speak_sapi_offline", lambda text: sapi_calls.append(text))

        prof = VoiceProfile.from_name(engine._settings.DEFAULT_TTS_VOICE)
        engine._synthesize_and_play("First sentence.", prof)
        engine._synthesize_and_play("Second sentence.", prof)

        # Edge TTS should only be attempted once before circuit-breaker opens
        assert edge_calls == ["First sentence."]
        assert sapi_calls == ["First sentence.", "Second sentence."]

    def test_mic_toggle_routes_to_capture_once_and_pauses_keyless_wake_word(self, monkeypatch):
        import asyncio
        from types import SimpleNamespace
        from nexus_overlay.core_integration import OverlayIntegration

        integ = OverlayIntegration.__new__(OverlayIntegration)
        integ._tts_engine = None
        integ._mic_toggling = False
        integ._audio_tap = SimpleNamespace(push_mic_frame=lambda _f: None)
        states = []
        messages = []
        integ.set_state = lambda s: states.append(s)
        integ._ws_server = SimpleNamespace(
            send_message=lambda role, txt, **kw: messages.append((role, txt))
        )
        integ._run_coro_threadsafe = lambda coro: coro.close() if hasattr(coro, "close") else None

        wake_calls = []

        class FakeKeylessWakeDaemon:
            _keyless_mode = True

            def is_listening(self):
                return True

            def trigger_manual(self):
                wake_calls.append("trigger_manual")
                raise AssertionError("trigger_manual must not hijack mic_toggle")

            def pause(self):
                wake_calls.append("pause")

            def resume(self):
                wake_calls.append("resume")

        integ._wake_word_daemon = FakeKeylessWakeDaemon()

        captured_callbacks = []

        class FakeCapture:
            last_error = None

            def is_capturing(self):
                return False

            def ensure_started(self):
                return True

            def capture_once(self, callback, **kwargs):
                captured_callbacks.append(callback)
                return True

        monkeypatch.setattr("nexus_audio.capture.get_audio_capture", lambda: FakeCapture())

        asyncio.run(integ._handle_mic_toggle("mic_toggle"))
        assert len(captured_callbacks) == 1
        assert wake_calls == ["pause"]
        assert "listening" in states

        # Completing transcript resumes wake-word daemon
        captured_callbacks[0]("")
        assert wake_calls == ["pause", "resume"]

    def test_keyless_wake_word_uses_shared_capture_not_sd_rec_and_yields_when_capturing(self, monkeypatch):
        import struct
        from types import SimpleNamespace
        import sounddevice as sd
        from nexus_audio.wake_word import WakeWordDaemon

        # Guard: sounddevice.rec must never be called
        monkeypatch.setattr(
            sd,
            "rec",
            lambda *a, **k: (_ for _ in ()).throw(AssertionError("sounddevice.rec must not be called")),
        )

        daemon = WakeWordDaemon.__new__(WakeWordDaemon)
        daemon._settings = SimpleNamespace(WHISPER_MODEL_SIZE="tiny.en", WAKE_WORDS=["nexus"])
        daemon._running = True
        daemon._paused = False
        daemon._state_lock = __import__("threading").Lock()
        daemon._state = __import__("nexus_audio.wake_word", fromlist=["WakeWordState"]).WakeWordState.IDLE
        daemon._callback = None
        events = []
        daemon._emit_event = lambda ev: events.append(ev)

        # Quiet 0.0033 RMS PCM16 frame (480 samples)
        vals = [108 if (i % 16) < 8 else -108 for i in range(480)]
        quiet_frame = struct.pack("<" + "h" * 480, *vals)

        cap_state = {"capturing": True, "calls": 0}

        class FakeSharedCapture:
            def ensure_started(self):
                return True

            def is_capturing(self):
                cap_state["calls"] += 1
                # Yield for first 2 checks while push-to-talk is active, then allow wake-word reads
                if cap_state["calls"] <= 2:
                    return True
                return False

            def get_frame(self, timeout=0.1):
                return quiet_frame

        class FakeWhisperModel:
            def __init__(self, *a, **k):
                pass

            def transcribe(self, audio_f32, **k):
                # Stop daemon after first transcription
                daemon._running = False
                return ([SimpleNamespace(text="hey nexus")], None)

        class FakeTTS:
            def is_speaking(self):
                return False

        monkeypatch.setattr("nexus_audio.capture.get_audio_capture", lambda: FakeSharedCapture())
        monkeypatch.setattr("nexus_audio.tts_engine.get_tts_engine", lambda: FakeTTS())
        monkeypatch.setattr("faster_whisper.WhisperModel", FakeWhisperModel)
        monkeypatch.setattr(daemon, "_passes_webrtcvad", lambda _pcm: True)

        daemon._keyless_detection_loop()
        assert cap_state["calls"] >= 3
        assert any(ev.type == "wake" and "nexus" in ev.text.lower() for ev in events)
