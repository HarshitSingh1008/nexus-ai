import asyncio
import math
import struct
import threading
import time

import numpy as np

from nexus_audio.audio_processor import calculate_rms, normalize_audio
from nexus_audio.capture import AudioCapture


def _reference_normalize(audio_data, target_rms=0.15, max_gain=20.0):
    samples = struct.unpack(
        "<" + "h" * (len(audio_data) // 2),
        audio_data[: len(audio_data) - len(audio_data) % 2],
    )
    if not samples:
        return audio_data
    rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples)) / 32767
    if rms < 0.0004:
        return audio_data
    gain = max(0.1, min(target_rms / rms, max_gain))
    result = []
    for sample in samples:
        scaled = sample * gain / 32768.0
        if abs(scaled) > 0.85:
            scaled = math.copysign(
                0.85 + 0.15 * math.tanh((abs(scaled) - 0.85) / 0.15), scaled
            )
        result.append(max(-32768, min(32767, int(scaled * 32767.0))))
    return struct.pack("<" + "h" * len(result), *result)


def test_vectorized_audio_helpers_preserve_pcm16_semantics():
    samples = np.array(
        [0, 1, -1, 200, -500, 8192, -12000, 32767, -32768] * 40,
        dtype="<i2",
    )
    audio = samples.tobytes()
    expected_rms = min(
        math.sqrt(sum(int(sample) ** 2 for sample in samples) / len(samples)) / 32767,
        1.0,
    )

    assert calculate_rms(audio) == expected_rms
    assert normalize_audio(audio, target_rms=0.2, max_gain=8.0) == _reference_normalize(
        audio, target_rms=0.2, max_gain=8.0
    )
    assert calculate_rms(b"\x01", sample_width=2) == 0.0
    assert calculate_rms(bytes([0, 128, 255]), sample_width=1) == math.sqrt(
        (128**2 + 0**2 + 127**2) / 3
    ) / 127


def test_ensure_started_serializes_concurrent_stream_open(monkeypatch, mock_settings):
    capture = AudioCapture()
    open_count = 0
    count_lock = threading.Lock()

    def fake_start_stream():
        nonlocal open_count
        with count_lock:
            open_count += 1
        time.sleep(0.03)
        capture._stream = object()
        capture._running = True

    monkeypatch.setattr(capture, "_start_stream", fake_start_stream)
    barrier = threading.Barrier(8)
    results = []

    def ensure():
        barrier.wait()
        results.append(capture.ensure_started())

    threads = [threading.Thread(target=ensure) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=2)

    assert all(not thread.is_alive() for thread in threads)
    assert results == [True] * 8
    assert open_count == 1


def test_live_frame_subscription_is_thread_safe_and_drops_oldest(mock_settings):
    capture = AudioCapture()
    loop = asyncio.new_event_loop()
    frame_queue = asyncio.Queue(maxsize=2)
    capture.subscribe_live_frames(loop, frame_queue)
    capture.subscribe_live_frames(loop, frame_queue)

    worker = threading.Thread(
        target=lambda: [
            capture._notify_live_frame_subscribers(frame)
            for frame in (b"first", b"second", b"third")
        ]
    )
    worker.start()
    worker.join(timeout=2)
    loop.run_until_complete(asyncio.sleep(0))

    assert frame_queue.get_nowait() == b"second"
    assert frame_queue.get_nowait() == b"third"

    capture.unsubscribe_live_frames(frame_queue)
    capture._notify_live_frame_subscribers(b"after-unsubscribe")
    loop.run_until_complete(asyncio.sleep(0))
    assert frame_queue.empty()
    loop.close()
