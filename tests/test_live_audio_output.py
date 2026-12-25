"""Headless unit tests for nexus_brain/live_audio_output.py (Gate 3)."""

from __future__ import annotations

import numpy as np


def test_resample_24k_int16_mono_to_48k_stereo_float32():
    from nexus_brain.live_audio_output import resample_pcm_24k_to_float32

    t = np.linspace(0.0, 0.02, 480, endpoint=False)
    mono_i16 = (np.sin(2 * np.pi * 440.0 * t) * 16000.0).astype(np.int16)
    out = resample_pcm_24k_to_float32(mono_i16.tobytes(), target_sr=48000, channels=2)

    assert out.dtype == np.float32
    assert out.shape == (960, 2)
    assert np.allclose(out[:, 0], out[:, 1])
    assert np.max(np.abs(out)) > 0.4 and np.max(np.abs(out)) <= 1.0


def test_ring_buffer_zero_underflow_and_barge_in_flush():
    from types import SimpleNamespace
    from nexus_brain.live_audio_output import LiveAudioOutput

    out = LiveAudioOutput()
    out._stream = SimpleNamespace(active=True, abort=lambda: None, start=lambda: None, stop=lambda: None, close=lambda: None)
    out.sample_rate = 48000
    out.channels = 2
    out._prefill_bytes = int(48000 * 0.06) * 2 * 4

    # 1. Partial write below 60ms pre-fill -> outputs clean silence (zero underflow)
    small_pcm = (np.ones(240, dtype=np.int16) * 8000).tobytes()  # 10ms @ 24kHz
    out.write(small_pcm)
    buf = np.ones((2048, 2), dtype=np.float32)
    out._callback(buf, 2048, None, None)
    assert np.all(buf == 0.0)
    assert out.is_playing() is True

    # 2. Write enough to cross 60ms pre-fill -> outputs non-zero audio
    big_pcm = (np.ones(2400, dtype=np.int16) * 8000).tobytes()  # 100ms @ 24kHz
    out.write(big_pcm)
    out._callback(buf, 2048, None, None)
    assert np.any(buf != 0.0)

    # 3. Instant flush() on user barge-in clears ring buffer immediately
    elapsed_ms = out.flush()
    assert elapsed_ms >= 0.0
    assert out.is_playing() is False
    out._callback(buf, 2048, None, None)
    assert np.all(buf == 0.0)


def test_list_output_devices_headless():
    import sys
    from types import SimpleNamespace
    from unittest.mock import patch
    from nexus_brain.live_audio_output import list_output_devices, select_best_output_device

    fake_devs = [
        {"name": "Speakers (Realtek(R) Audio)", "hostapi": 0, "max_output_channels": 2, "default_samplerate": 44100.0},
        {"name": "Headset Hands-Free AG Audio", "hostapi": 0, "max_output_channels": 1, "default_samplerate": 16000.0},
    ]
    fake_apis = [{"name": "Windows WASAPI"}]
    fake_sd = SimpleNamespace(
        query_devices=lambda: fake_devs,
        query_hostapis=lambda: fake_apis,
        default=SimpleNamespace(device=[1, 0]),
    )
    with patch.dict(sys.modules, {"sounddevice": fake_sd}):
        devs = list_output_devices()
        assert len(devs) == 2
        idx, name, api, sr, ch = select_best_output_device()
        assert idx == 0
        assert "Realtek" in name
        assert api == "Windows WASAPI"
        assert sr == 44100
        assert ch == 2
