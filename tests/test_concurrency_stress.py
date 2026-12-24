"""10,000-step headless concurrency, real-thread cancellation, and state-machine stress tests."""

from __future__ import annotations

import asyncio
import ctypes
import json
import random
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

SENTENCE = "It was the best of times, it was the worst of times."


@pytest.mark.asyncio
async def test_real_thread_atomic_typing_no_interleaving():
    """200 concurrent/cancelled desktop_automation(type) calls on real threads produce 0 interleaved chars."""
    from nexus_tools.registry import get_tool_registry
    from nexus_tools.tools import t06_desktop_automation as da
    from nexus_tools.win_driver import keyboard as kb

    rng = random.Random(20261220)
    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    import pyautogui  # preload before patching SendInput

    assert pyautogui is not None
    recorded_chunks: list[tuple[int, str]] = []
    stream_lock = __import__("threading").Lock()

    def fake_send_input(n_inputs, arr_ptr, cb_size):
        # Decode unicode chars from KEYBDINPUT down events (dwFlags == 0x0004)
        chars = []
        for idx in range(int(n_inputs)):
            inp = arr_ptr[idx]
            ki = inp.u.ki
            if ki.dwFlags == 0x0004 and ki.wScan:
                chars.append(chr(ki.wScan))
        if chars:
            tid = __import__("threading").get_ident()
            with stream_lock:
                recorded_chunks.append((tid, "".join(chars)))
        return int(n_inputs)

    async def _run_one(idx: int) -> None:
        task = asyncio.create_task(
            reg.execute(
                "desktop_automation",
                {"action": "type", "text": SENTENCE, "mode": "drive"},
            )
        )
        if idx % 3 == 0:
            await asyncio.sleep(rng.uniform(0.0, 0.005))
            task.cancel()
        try:
            raw = await task
            parsed = json.loads(raw)
            assert isinstance(parsed.get("success"), bool)
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass

    with (
        patch.object(ctypes.windll.user32, "SendInput", side_effect=fake_send_input),
        patch.object(kb, "time", SimpleNamespace(sleep=lambda _s: None)),
        patch.object(da, "guard_arm", lambda: None),
        patch.object(da, "guard_disarm", lambda: None),
        patch.object(da, "guard_check_abort", lambda: False),
        patch("nexus_tools.win_driver.uia_actions.check_editable_focus", return_value=(True, None, None)),
        patch("nexus_tools.screen_probe.get_foreground_window", return_value={"title": "Test", "process": "test.exe", "hwnd": 1}),
        patch("nexus_tools.security_guard.log_action", lambda *a, **kw: None),
    ):
        # Run 200 calls in batches of 4 concurrently to force real thread contention without starving the default executor
        for batch_start in range(0, 200, 4):
            await asyncio.gather(*(_run_one(batch_start + j) for j in range(4)))

    assert len(recorded_chunks) > 0
    # Reassemble contiguous calls: each call starts with SENTENCE[:8] and must never interleave
    calls: list[str] = []
    for _tid, chunk in recorded_chunks:
        if not calls or len(calls[-1]) >= len(SENTENCE) or chunk == SENTENCE[: len(chunk)] and not SENTENCE.startswith(calls[-1] + chunk):
            calls.append(chunk)
        else:
            calls[-1] += chunk
    for full_call in calls:
        assert SENTENCE.startswith(full_call), f"Interleaved or corrupted output: {full_call!r}"
    assert reg._ui_lock.locked() is False


@pytest.mark.asyncio
async def test_10000_step_state_machine_fuzz():
    """10,000 randomized colliding transitions across OverlayIntegration, WakeWordDaemon, Live, and SharedUILock."""
    from nexus_audio.wake_word import WakeWordDaemon, WakeWordEvent, WakeWordState
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_tools.registry import SHARED_UI_LOCK

    rng = random.Random(20261221)

    class FakeWS:
        def __init__(self):
            self._loop = asyncio.get_running_loop()

        def send_state(self, state: str) -> None:
            pass

        def send_message(self, role: str, text: str, **kw) -> None:
            pass

        def send_summon_command(self) -> None:
            pass

        def send_demote_command(self) -> None:
            pass

        def send_live_status(self, payload: dict) -> None:
            pass

        def send_vision_status(self, enabled: bool) -> None:
            pass

        def _enqueue(self, data: str) -> None:
            pass

        def set_input_callback(self, cb) -> None:
            pass

        def set_mic_callback(self, cb) -> None:
            pass

        def set_voice_input_callback(self, cb) -> None:
            pass

        def set_control_callback(self, cb) -> None:
            pass

        def set_live_status_provider(self, cb) -> None:
            pass

    class FakeAudioTap:
        def set_wake_word_daemon(self, d) -> None:
            pass

        def set_tts_engine(self, t) -> None:
            pass

        def push_mic_frame(self, frame) -> None:
            pass

        def push_tts_data(self, pcm) -> None:
            pass

    class FakeCapture:
        def __init__(self):
            self.capturing = False

        def is_capturing(self) -> bool:
            return self.capturing

        def ensure_started(self) -> bool:
            return True

        def capture_once(self, callback=None, **kw) -> bool:
            self.capturing = True
            return True

        def stop_capture(self) -> None:
            self.capturing = False

        def set_barge_in_handler(self, **kw) -> None:
            pass

    class FakeTTS:
        def __init__(self):
            self.speaking = False

        def is_speaking(self) -> bool:
            return self.speaking

        async def stop(self) -> None:
            self.speaking = False

        def barge_in(self) -> None:
            self.speaking = False

    class FakeLive:
        def __init__(self, integration_ref):
            self.connected = True
            self.private_mode = False
            self.activity_active = False
            self._state = "idle"
            self.quota_cooldown_active = False
            self._integration = integration_ref

        def is_playing(self) -> bool:
            return False

        async def start(self) -> bool:
            self.connected = True
            self._integration._push_live_status({"connected": True})
            return True

        async def hold_activity(self, phase: str, auto_stop: bool = False) -> None:
            if not self.connected:
                raise RuntimeError("disconnected")
            if phase == "down":
                self.activity_active = True
                self._state = "listening"
                self._integration.set_state("listening")
            elif phase == "up":
                self.activity_active = False
                self._state = "thinking"
                self._integration.set_state("thinking")

        async def toggle_activity(self) -> None:
            await self.hold_activity("up" if self.activity_active else "down")

        async def send_text_turn(self, text: str) -> None:
            self._state = "thinking"
            self._integration.set_state("thinking")

    ws = FakeWS()
    tap = FakeAudioTap()
    capture = FakeCapture()
    tts = FakeTTS()
    wake = WakeWordDaemon()
    integration = OverlayIntegration()
    integration._ws_server = ws
    integration._audio_tap = tap
    live = FakeLive(integration)
    integration._live_session = live
    integration._private_mode = False
    integration._live_enabled = lambda: True
    integration._process_text_input = AsyncMock()
    integration.initialize(wake_word_daemon=wake, tts_engine=tts)

    events = (
        "hold_down",
        "hold_up",
        "live_drop",
        "live_reconnect",
        "watchdog_fire",
        "mic_toggle",
        "wake_bare",
        "tts_start",
        "tts_stop",
        "ui_lock_pulse",
    )

    with patch("nexus_audio.capture.get_audio_capture", return_value=capture):
        for step in range(10_000):
            ev = rng.choice(events)
            if ev == "hold_down":
                await integration._handle_hold_to_talk("down")
            elif ev == "hold_up":
                await integration._handle_hold_to_talk("up")
                assert integration._hold_active is False
            elif ev == "live_drop":
                live.connected = False
                live.activity_active = False
                live._state = "idle"
                integration._push_live_status({"connected": False})
                assert integration._hold_active is False
            elif ev == "live_reconnect":
                await live.start()
            elif ev == "watchdog_fire":
                live.activity_active = False
                live._state = "idle"
                integration.set_state("idle")
            elif ev == "mic_toggle":
                await integration._handle_mic_toggle("mic_toggle")
            elif ev == "wake_bare":
                wake._callback(WakeWordEvent(type="wake", state=WakeWordState.WAKE_DETECTED))
            elif ev == "tts_start":
                tts.speaking = True
                integration.set_state("speaking")
            elif ev == "tts_stop":
                tts.speaking = False
                if not integration._hold_active and not live.activity_active:
                    live._state = "idle"
                    integration.set_state("idle")
            elif ev == "ui_lock_pulse":
                with SHARED_UI_LOCK:
                    pass
                assert SHARED_UI_LOCK.locked() is False

            if step % 200 == 0:
                await asyncio.sleep(0)

    # Final settle check
    await integration._handle_hold_to_talk("up")
    assert integration._hold_active is False
    assert SHARED_UI_LOCK.locked() is False
