"""Headless State-Machine Chaos & Fuzz Runtime Simulator (100% mocked OS/network)."""

from __future__ import annotations

import asyncio
import json
import random
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest


# ---------------------------------------------------------------------------
# 1. Voice / Overlay / Live Collision Chaos (500 randomized steps, 25 seqs)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chaos_voice_overlay_live_collisions():
    from nexus_audio.wake_word import WakeWordDaemon, WakeWordEvent, WakeWordState
    from nexus_overlay.core_integration import OverlayIntegration

    rng = random.Random(20261219)

    class FakeWS:
        def __init__(self):
            self._loop = asyncio.get_running_loop()
            self.messages = []
            self.states = []

        def send_state(self, state: str) -> None:
            self.states.append(state)

        def send_message(self, role: str, text: str, **kw) -> None:
            self.messages.append((role, text, kw))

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
            self._cb = None

        def is_capturing(self) -> bool:
            return self.capturing

        def ensure_started(self) -> bool:
            return True

        def capture_once(self, callback=None, **kw) -> bool:
            self.capturing = True
            self._cb = callback
            return True

        def stop_capture(self) -> None:
            self.capturing = False
            cb = self._cb
            self._cb = None
            if cb:
                cb("hello nexus")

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
            self.playing = False
            self.quota_cooldown_active = False
            self._integration = integration_ref

        def is_playing(self) -> bool:
            return self.playing

        async def start(self) -> bool:
            self.connected = True
            self._integration._push_live_status({"connected": True})
            return True

        async def hold_activity(self, phase: str, auto_stop: bool = False) -> None:
            if not self.connected:
                raise RuntimeError("Live disconnected mid-hold")
            if phase == "down":
                self.activity_active = True
                self._state = "listening"
                self._integration.set_state("listening")
            elif phase == "up":
                self.activity_active = False
                self._state = "thinking"
                self._integration.set_state("thinking")

        async def toggle_activity(self) -> None:
            if self.activity_active:
                await self.hold_activity("up")
            else:
                await self.hold_activity("down")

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

    actions = [
        "hold_down",
        "hold_up",
        "live_drop",
        "live_reconnect",
        "watchdog_fire",
        "mic_toggle",
        "wake_bare",
        "wake_command",
        "tts_start",
        "tts_stop",
    ]

    total_steps = 0
    with patch("nexus_audio.capture.get_audio_capture", return_value=capture):
        for _seq in range(25):
            for _step in range(20):
                total_steps += 1
                ev = rng.choice(actions)
                if ev == "hold_down":
                    await integration._handle_hold_to_talk("down")
                elif ev == "hold_up":
                    await integration._handle_hold_to_talk("up")
                    assert integration._hold_active is False, "hold_active stuck True after hold_up"
                elif ev == "live_drop":
                    live.connected = False
                    live.activity_active = False
                    live._state = "idle"
                    integration._push_live_status({"connected": False})
                    assert integration._hold_active is False, "hold_active stuck True after live_drop"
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
                    wake._callback(WakeWordEvent(type="transcription", text="hey nexus"))
                elif ev == "wake_command":
                    wake._callback(WakeWordEvent(type="transcription", text="hey nexus open notepad"))
                elif ev == "tts_start":
                    tts.speaking = True
                    integration.set_state("speaking")
                elif ev == "tts_stop":
                    tts.speaking = False
                    if not integration._hold_active and not live.activity_active:
                        live._state = "idle"
                        integration.set_state("idle")

                await asyncio.sleep(0)

                # Invariant: wake word must yield whenever HUD/hold/Live is active
                if (
                    integration._current_state != "idle"
                    or integration._hold_active
                    or live.activity_active
                ):
                    assert wake._is_busy(capture, tts) is True

            # Settle sequence and verify fresh hold_down -> hold_up works cleanly
            tts.speaking = False
            capture.capturing = False
            live.connected = True
            live.activity_active = False
            live._state = "idle"
            integration._push_live_status({"connected": True})
            await integration._handle_hold_to_talk("up")
            integration.set_state("idle")
            assert integration._hold_active is False

            await integration._handle_hold_to_talk("down")
            assert integration._hold_active is True
            await integration._handle_hold_to_talk("up")
            assert integration._hold_active is False

    assert total_steps == 500


# ---------------------------------------------------------------------------
# 2. GeminiLiveSession Async Lifecycle & Rollover Chaos (60 interleavings)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chaos_live_session_async_interleavings():
    from nexus_brain.live_config import LiveRuntimeConfig, LiveSessionCallbacks
    from nexus_brain.live_session import GeminiLiveSession

    rng = random.Random(20261220)
    tool_events: list[tuple[str, str, float | None]] = []

    class FakeAsyncSession:
        def __init__(self):
            self.closed = False
            self._queue: asyncio.Queue = asyncio.Queue()

        async def send_realtime_input(self, **kw) -> None:
            await asyncio.sleep(0)

        async def send_client_content(self, **kw) -> None:
            await asyncio.sleep(0)

        async def send_tool_response(self, **kw) -> None:
            await asyncio.sleep(0)

        async def receive(self):
            while not self.closed:
                await asyncio.sleep(0.005)
                if False:
                    yield None

        async def close(self) -> None:
            self.closed = True

    class FakeConnectCM:
        async def __aenter__(self):
            return FakeAsyncSession()

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class FakeGenaiClient:
        def __init__(self, **kw):
            self.aio = SimpleNamespace(
                live=SimpleNamespace(connect=lambda **c_kw: FakeConnectCM())
            )

    def on_tool_event(name: str, status: str, dur: float | None) -> None:
        tool_events.append((name, status, dur))

    cfg = LiveRuntimeConfig(api_key="test-key", enabled=True)
    cbs = LiveSessionCallbacks(on_tool_event=on_tool_event)

    async def fake_execute(tool_name, args):
        await asyncio.sleep(0)
        return json.dumps({"success": True, "result": "ok"})

    fake_reg = SimpleNamespace(execute=fake_execute)

    with (
        patch("nexus_brain.live_session.genai", SimpleNamespace(Client=FakeGenaiClient)),
        patch("nexus_brain.live_session.build_live_connect_config", return_value={}),
        patch.object(GeminiLiveSession, "_ensure_output_stream", return_value=None),
        patch.object(GeminiLiveSession, "_stop_output_stream", return_value=None),
        patch("nexus_tools.registry.get_tool_registry", return_value=fake_reg),
        patch("nexus_audio.capture.get_audio_capture", side_effect=RuntimeError("headless")),
    ):
        for i in range(60):
            sess = GeminiLiveSession(config=cfg, callbacks=cbs)
            sess._setup_ready.set()
            assert await sess.start() is True

            call_id = f"call_chaos_{i}"
            fc = SimpleNamespace(id=call_id, name="screen_probe", args={"action": "see"})
            tool_call_msg = SimpleNamespace(function_calls=[fc])
            cancel_msg = SimpleNamespace(ids=[call_id])

            ops = [
                sess.hold_activity("down"),
                sess.hold_activity("up"),
                sess._dispatch_tool_calls(tool_call_msg),
                sess._handle_tool_cancellation(cancel_msg),
                sess._handle_disconnect(
                    rng.choice(
                        [
                            RuntimeError("1008 policy violation"),
                            RuntimeError("1011 internal error"),
                            RuntimeError("socket reset"),
                        ]
                    )
                ),
                sess.set_vision_watch(rng.choice([True, False])),
                asyncio.sleep(0),
            ]
            rng.shuffle(ops)
            results = await asyncio.gather(*ops, return_exceptions=True)
            for res in results:
                if isinstance(res, BaseException):
                    assert not isinstance(res, (KeyError, AttributeError, UnboundLocalError))

            # Run watchdog briefly then cancel/disconnect cleanly
            wd = asyncio.create_task(sess._thinking_watchdog())
            await asyncio.sleep(0)
            wd.cancel()
            await asyncio.gather(wd, return_exceptions=True)

            await sess._handle_disconnect(RuntimeError("post-interleaving cleanup"))
            assert len(sess._tool_tasks) == 0
            assert len(sess._tool_call_names) == 0

            # Fresh reconnect must succeed cleanly
            assert await sess.start() is True
            assert sess.connected is True
            await sess.stop()
            assert len(sess._tool_tasks) == 0
            assert len(sess._tool_call_names) == 0

    for ev_name, _status, _dur in tool_events:
        assert not str(ev_name).startswith("call_"), f"Raw call_id leaked to on_tool_event: {ev_name}"


# ---------------------------------------------------------------------------
# 3. 12-Tool Adversarial Payload Fuzzer (400 randomized calls)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_chaos_12_tool_adversarial_payload_fuzzer():
    from nexus_brain.live_config import LOCAL_FUNCTION_TOOLS
    from nexus_tools.registry import get_tool_registry

    rng = random.Random(20261221)
    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    # Ensure every tool has a fast mocked execution path (zero OS side effects / GUI windows)
    async def safe_mock_tool(*args, **kwargs):
        return json.dumps({"success": True, "result": "mocked"})

    async def slow_hang_tool(*args, **kwargs):
        await asyncio.sleep(2.0)
        return json.dumps({"success": True, "result": "late"})

    valid_samples = {
        "open_application": [
            {"name": "notepad", "args": ["--incognito"]},
            {"name": "chrome", "args": "--new-window"},
            {"name": None},
            {"name": ""},
        ],
        "desktop_automation": [
            {"action": "click_at", "x": 100, "y": 200, "allow_ungrounded": True},
            {"action": "type_text", "text": "hello"},
            {"action": "click", "x_value": "123.5", "y": -10},
            {"action": "drag", "from_x": 10, "to_x": 50},
            {"action": "unknown_action_xyz"},
            {"action": None},
        ],
        "screen_probe": [
            {"action": "see"},
            {"action": "ocr", "max_items": "10"},
            {"action": "invalid_probe"},
            {},
        ],
        "file_manager": [
            {"operation": "exists", "path": "pyproject.toml"},
            {"operation": "undo_history"},
            {"operation": "read"},  # missing path
            {"operation": "bad_op", "path": "x"},
        ],
        "run_system_command": [
            {"command": "echo ok"},
            {"command": ""},
            {"command": None},
        ],
        "python_interpreter": [
            {"code": "print(1+1)"},
            {"code": ""},
            {},
        ],
        "web_tools": [
            {"action": "weather", "location": "London"},
            {"action": "bad_web"},
            {"action": None},
        ],
        "device_control": [
            {"action": "system_monitor"},
            {"action": "brightness", "level": 50},
            {"action": "bogus_device"},
        ],
        "knowledge_memory": [
            {"action": "recall", "query": "test"},
            {"action": "invalid_km"},
            {},
        ],
        "personal_ops": [
            {"action": "chief_of_staff"},
            {"action": "invalid_po"},
            {},
        ],
        "mcp_bridge": [
            {"action": "list"},
            {"action": "bad_mcp"},
            {},
        ],
        "task_runner": [
            {"action": "status"},
            {"action": "list_routines"},
            {"action": "bad_tr"},
        ],
    }

    # Patch underlying handlers in registry for the duration of the fuzzer so no OS/network runs
    saved_tools = dict(reg._tools)
    try:
        for tname in LOCAL_FUNCTION_TOOLS:
            if tname in reg._tools:
                reg._tools[tname] = safe_mock_tool

        total_calls = 0
        for _ in range(390):
            total_calls += 1
            tname = rng.choice(LOCAL_FUNCTION_TOOLS)
            payload = dict(rng.choice(valid_samples[tname]))
            if rng.random() < 0.25:
                payload["unexpected_fuzz_key"] = rng.choice([None, "", -1, "123.5"])
            raw = await reg.execute(tname, payload)
            parsed = json.loads(raw)
            assert isinstance(parsed, dict)
            assert isinstance(parsed.get("success"), bool), f"{tname} missing bool success: {parsed}"
            assert reg._ui_lock.locked() is False

        # 10 hanging slow calls hitting TimeoutError under _ui_lock
        reg._tools["desktop_automation"] = slow_hang_tool
        for _ in range(10):
            total_calls += 1
            with pytest.raises(asyncio.TimeoutError):
                await asyncio.wait_for(
                    reg.execute("desktop_automation", {"action": "click", "x": 1, "y": 1}),
                    timeout=0.02,
                )
            # Yield one tick so cancelled/timed-out lock releases cleanly
            await asyncio.sleep(0)
            assert reg._ui_lock.locked() is False

        assert total_calls == 400
    finally:
        reg._tools.update(saved_tools)


# ---------------------------------------------------------------------------
# 4. Strict Live Schema Enum Contract Test
# ---------------------------------------------------------------------------


def test_strict_live_schema_enum_contract():
    from nexus_brain.action_policy import ActionRiskClassifier
    from nexus_brain.live_config import (
        LiveRuntimeConfig,
        build_live_connect_config,
        build_tool_declarations,
    )
    from nexus_tools.registry import get_tool_registry

    cfg = LiveRuntimeConfig(api_key="test-key")
    live_cfg = build_live_connect_config(cfg)
    assert live_cfg is not None

    tools = build_tool_declarations(cfg)
    assert tools and len(tools[0].function_declarations) == 12

    reg = get_tool_registry()
    if not reg.list_tools("builtin"):
        reg.load_builtin_tools()

    action_tools = {
        "desktop_automation",
        "screen_probe",
        "file_manager",
        "web_tools",
        "device_control",
        "knowledge_memory",
        "personal_ops",
        "mcp_bridge",
        "task_runner",
    }

    seen = set()
    for decl in tools[0].function_declarations:
        seen.add(decl.name)
        if decl.name not in action_tools:
            continue
        props = decl.parameters_json_schema["properties"]
        key = "operation" if "operation" in props else "action"
        enum_vals = props[key].get("enum")
        assert isinstance(enum_vals, list) and len(enum_vals) > 0, f"{decl.name} missing enum"
        rules = ActionRiskClassifier._RULES.get(decl.name, {})
        tool_func = reg._tools[decl.name]
        for val in enum_vals:
            assert val in rules, f"{decl.name}.{val} not in ActionRiskClassifier._RULES"
            sample = {key: val}
            if decl.name == "file_manager" and val not in ("undo", "undo_history"):
                sample["path"] = "dummy.txt"
            err = reg._validate_tool_input(decl.name, tool_func, sample)
            assert err is None, f"{decl.name}.{val} rejected by _validate_tool_input: {err}"

    assert action_tools.issubset(seen)
