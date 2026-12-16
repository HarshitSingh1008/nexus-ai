"""Upgrade #3A tests for the native Gemini Live full-duplex spine."""

import asyncio
import json
import queue
import struct
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from google.genai import types
from pydantic import ValidationError

from nexus_brain.live_session import (
    BLOCKING_TOOLS,
    LOCAL_FUNCTION_TOOLS,
    NON_BLOCKING_TOOLS,
    GeminiLiveSession,
    LiveRuntimeConfig,
    LiveSessionCallbacks,
    build_live_connect_config,
    build_tool_declarations,
)
from nexus_config.runtime_spec import LiveSpec, NexusRuntimeSpec
from nexus_tools.tools.t01_system_command import run_system_command


def test_fresh_tool_registry_lists_exact_canonical_surface():
    from nexus_tools.registry import ToolRegistry

    assert len(ToolRegistry().list_tools()) == 12


class _FakeStream:
    def __init__(self):
        self.aborts = 0
        self.starts = 0
        self.writes = []
        self.stopped = False
        self.closed = False

    def abort(self):
        self.aborts += 1

    def start(self):
        self.starts += 1

    def write(self, samples):
        self.writes.append(bytes(samples))

    def stop(self):
        self.stopped = True

    def close(self):
        self.closed = True


class _FakeCapture:
    def ensure_started(self):
        return True

    def get_frame(self, timeout=1.0):
        return None


class _FakeSession:
    def __init__(self):
        self.inbox = asyncio.Queue()
        self.realtime = []
        self.tool_responses = []
        self.closed = False

    async def receive(self):
        while True:
            message = await self.inbox.get()
            if message is None:
                break
            yield message

    async def send_realtime_input(self, **kwargs):
        self.realtime.append(kwargs)

    async def send_tool_response(self, **kwargs):
        self.tool_responses.append(kwargs)

    async def close(self):
        self.closed = True


class _TurnScopedSession(_FakeSession):
    """Model the SDK iterator ending normally after each completed turn."""

    def __init__(self):
        super().__init__()
        self.receive_calls = 0

    async def receive(self):
        self.receive_calls += 1
        while True:
            message = await self.inbox.get()
            if message is None:
                return
            yield message
            content = getattr(message, "server_content", None)
            if getattr(content, "turn_complete", False):
                return


class _QueuedCapture(_FakeCapture):
    def __init__(self):
        self.live_queue = None

    def subscribe_live_frames(self, loop, frame_queue):
        self.live_queue = frame_queue

    def unsubscribe_live_frames(self, frame_queue):
        assert frame_queue is self.live_queue
        self.live_queue = None


class _FakeConnectCM:
    def __init__(self, session, error=None):
        self._session = session
        self._error = error
        self.exited = False

    async def __aenter__(self):
        if self._error:
            raise self._error
        return self._session

    async def __aexit__(self, *args):
        self.exited = True


class _FakeConnect:
    def __init__(self, session, fail_models=()):
        self.session = session
        self.fail_models = set(fail_models)
        self.models = []
        self.configs = []
        self.contexts = []

    def __call__(self, *, model, config):
        self.models.append(model)
        self.configs.append(config)
        context = _FakeConnectCM(
            self.session,
            RuntimeError(f"404 model {model} not found") if model in self.fail_models else None,
        )
        self.contexts.append(context)
        return context


def _make_session(
    *,
    cfg=None,
    session=None,
    fail_models=(),
    callbacks=None,
    stream=None,
    capture=None,
):
    cfg = cfg or LiveRuntimeConfig(api_key="test-key", vision_enabled=True)
    session = session or _FakeSession()
    connect = _FakeConnect(session, fail_models)
    client = SimpleNamespace(
        aio=SimpleNamespace(live=SimpleNamespace(connect=connect))
    )
    live = GeminiLiveSession(
        cfg,
        callbacks=callbacks or LiveSessionCallbacks(),
        client_factory=lambda **kwargs: client,
        audio_capture=capture or _FakeCapture(),
        output_stream=stream or _FakeStream(),
    )
    return live, session, connect, client


# ── 1. Setup frame + fallback model ───────────────────────────────────────────


def test_live_config_is_schema_clean():
    spec = LiveSpec()
    assert spec.model == "gemini-4-live"
    assert spec.voice == "Puck"
    assert spec.thinking_level == "MINIMAL"
    assert spec.affective_dialog is False
    assert spec.vision_enabled is False
    assert spec.silence_stop_s == 0.8
    assert spec.no_speech_timeout_s == 6.0
    with pytest.raises(ValidationError):
        LiveSpec(unknown_field=True)

    cfg = LiveRuntimeConfig.from_spec(spec, api_key="test-key")
    assert cfg.silence_stop_s == 0.8
    assert cfg.no_speech_timeout_s == 6.0
    frame = build_live_connect_config(cfg).model_dump(exclude_none=True)

    assert frame["response_modalities"] == ["AUDIO"]
    assert frame["input_audio_transcription"] == {}
    assert frame["output_audio_transcription"] == {}
    assert frame["speech_config"]["voice_config"]["prebuilt_voice_config"]["voice_name"] == "Puck"
    assert all(tool != {"google_search": {}} for tool in frame["tools"])
    assert "session_resumption" in frame
    assert "context_window_compression" in frame
    # Strict schema-clean setup frame: neither key may appear for MINIMAL/default.
    assert "thinking_config" not in frame
    assert "enable_affective_dialog" not in frame

    verbose = LiveRuntimeConfig(
        api_key="test-key", thinking_level="LOW", affective_dialog=True
    )
    verbose_frame = build_live_connect_config(verbose).model_dump(exclude_none=True)
    assert verbose_frame["thinking_config"]["thinking_level"] == "LOW"
    assert verbose_frame["enable_affective_dialog"] is True

    runtime = NexusRuntimeSpec()
    assert runtime.live.model == "gemini-4-live"
    assert runtime.live.google_search_grounding is False

    grounded = build_live_connect_config(
        LiveRuntimeConfig(api_key="test-key", google_search_grounding=True)
    ).model_dump(exclude_none=True)
    assert grounded["tools"][-1] == {"google_search": {}}

    declarations = {
        declaration.name: declaration
        for declaration in build_tool_declarations()[0].function_declarations
    }
    assert set(declarations).issuperset(LOCAL_FUNCTION_TOOLS)
    assert "web_search" not in declarations
    assert declarations["web_tools"].behavior == types.Behavior.NON_BLOCKING


async def test_live_connects_with_primary_then_fallback_model():
    live, _session, connect, client = _make_session(fail_models=("gemini-4-live",))
    seen_kwargs = {}
    live._client_factory = lambda **kwargs: seen_kwargs.update(kwargs) or client
    live._resumption_handle = "stale-primary-handle"

    assert await live.start() is True
    assert connect.models == ["gemini-4-live", "gemini-3.8-live"]
    assert connect.configs[0].session_resumption.handle == "stale-primary-handle"
    assert connect.configs[1].session_resumption.handle is None
    assert live._active_model == "gemini-3.8-live"
    assert live._resumption_handle is None
    assert seen_kwargs["api_key"] == "test-key"
    assert seen_kwargs["http_options"] == {"api_version": "v1beta"}

    await live.stop()


async def test_live_audio_uses_subscribed_queue_and_emits_fresh_mic_frames():
    class QueuedCapture(_FakeCapture):
        def __init__(self):
            self.live_queue = None
            self.unsubscribed = False

        def subscribe_live_frames(self, loop, frame_queue):
            self.live_queue = frame_queue

        def unsubscribe_live_frames(self, frame_queue):
            assert frame_queue is self.live_queue
            self.unsubscribed = True
            self.live_queue = None

    capture = QueuedCapture()
    mic_frames = []
    live, fake, _connect, _client = _make_session(
        capture=capture,
        callbacks=LiveSessionCallbacks(on_mic_frame=mic_frames.append),
    )
    assert await live.start() is True
    live._setup_ready.set()
    for _ in range(50):
        if capture.live_queue is not None:
            break
        await asyncio.sleep(0.01)
    assert capture.live_queue is not None

    await live.hold_activity("down")
    capture.live_queue.put_nowait(b"\x01\x00" * 480)
    for _ in range(50):
        if any("audio" in call for call in fake.realtime):
            break
        await asyncio.sleep(0.01)
    audio_call = next(call for call in fake.realtime if "audio" in call)
    assert audio_call["audio"].data == b"\x01\x00" * 480
    assert mic_frames == [b"\x01\x00" * 480]

    await live.hold_activity("up")
    await live.stop()
    assert capture.unsubscribed is True


# ── 2. Non-blocking tool dispatch + cancellation ──────────────────────────────


async def test_non_blocking_tool_dispatch_and_cancellation(monkeypatch):
    started = asyncio.Event()
    cancelled = asyncio.Event()
    completed = asyncio.Event()

    async def fake_execute(name, args):
        if name == "open_application":
            started.set()
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                cancelled.set()
                raise
        completed.set()
        return {"success": True, "result": "done"}

    import nexus_tools.registry as registry_module

    monkeypatch.setattr(
        registry_module,
        "get_tool_registry",
        lambda: SimpleNamespace(execute=fake_execute),
    )

    events = []
    callbacks = LiveSessionCallbacks(
        on_tool_event=lambda tool, status, duration_ms: events.append((tool, status))
    )
    live, fake, _connect, _client = _make_session(callbacks=callbacks)
    assert await live.start() is True

    assert "open_application" in NON_BLOCKING_TOOLS
    assert "run_system_command" in BLOCKING_TOOLS

    fake.inbox.put_nowait(
        types.LiveServerMessage(
            tool_call=types.LiveServerToolCall(
                function_calls=[
                    types.FunctionCall(id="call-1", name="open_application", args={})
                ]
            )
        )
    )
    await asyncio.wait_for(started.wait(), timeout=2)
    assert ("open_application", "running") in events

    fake.inbox.put_nowait(
        types.LiveServerMessage(
            tool_call_cancellation=types.LiveServerToolCallCancellation(ids=["call-1"])
        )
    )
    await asyncio.wait_for(cancelled.wait(), timeout=2)
    assert ("open_application", "cancelled") in events

    fake.inbox.put_nowait(
        types.LiveServerMessage(
            tool_call=types.LiveServerToolCall(
                function_calls=[
                    types.FunctionCall(id="call-2", name="run_system_command", args={})
                ]
            )
        )
    )
    await asyncio.wait_for(completed.wait(), timeout=2)
    await asyncio.sleep(0.05)

    assert len(fake.tool_responses) == 1
    response = fake.tool_responses[0]["function_responses"][0]
    assert response.name == "run_system_command"
    assert response.scheduling == types.FunctionResponseScheduling.INTERRUPT

    await live.stop()


async def test_audio_tap_receives_pcm_only_when_callback_plays_it_at_16khz():
    tapped = []
    live, _fake, _connect, _client = _make_session(
        callbacks=LiveSessionCallbacks(on_audio_output=tapped.append)
    )
    assert await live.start() is True

    live.enqueue_audio(b"\x01\x00" * 960)
    live.enqueue_audio(b"\x02\x00" * 960)
    assert tapped == []

    output = bytearray(960 * 2)
    live._audio_output_callback(output, 960, None, None)
    assert len(tapped) == 1
    assert len(tapped[0]) == 640 * 2
    await live.stop()


async def test_live_subtitles_preserve_delta_spaces_and_do_not_duplicate_part_text():
    deltas = []
    live, _fake, _connect, _client = _make_session(
        callbacks=LiveSessionCallbacks(
            on_subtitle_delta=lambda text, reset: deltas.append((text, reset))
        )
    )
    live._handle_transcriptions(
        SimpleNamespace(
            input_transcription=types.Transcription(text="Hello "),
            output_transcription=types.Transcription(text="Good to"),
        )
    )
    live._handle_transcriptions(
        SimpleNamespace(
            input_transcription=types.Transcription(text="world"),
            output_transcription=types.Transcription(text=" hear"),
        )
    )

    assert live._user_text == "Hello world"
    assert live._assistant_text == "Good to hear"
    assert deltas == [("Good to", True), (" hear", False)]


async def test_start_is_serialized_and_invalid_resumption_errors_clear_handle():
    live, _fake, connect, _client = _make_session()
    results = await asyncio.gather(live.start(), live.start())
    assert results == [True, True]
    assert connect.models == ["gemini-4-live"]

    live._resumption_handle = "stale"
    await live._handle_disconnect(RuntimeError("websocket closed with status 1008"))
    assert live._resumption_handle is None
    await live.stop()


# ── 3. Callback playback prebuffer + lock-only barge-in ────────────────────────


async def test_callback_output_prebuffers_and_zero_pads_until_turn_drains():
    stream = _FakeStream()
    states = []
    live, _fake, _connect, _client = _make_session(
        stream=stream,
        callbacks=LiveSessionCallbacks(on_state=states.append),
    )
    assert await live.start() is True

    def render_block():
        outdata = bytearray(960 * 2)
        live._audio_output_callback(outdata, 960, None, None)
        return bytes(outdata)

    first = b"\x01\x00" * 960
    second = b"\x02\x00" * 960
    tail = b"\x03\x00" * 240

    live.enqueue_audio(first)
    assert render_block() == b"\x00" * (960 * 2)
    assert live._priming is True
    assert bytes(live._pcm_buf) == first

    live.enqueue_audio(second)
    assert render_block() == first
    assert live._priming is False
    live.enqueue_audio(tail)
    live._mark_output_turn_complete()

    assert render_block() == second
    padded_tail = render_block()
    assert padded_tail[: len(tail)] == tail
    assert padded_tail[len(tail) :] == b"\x00" * (960 * 2 - len(tail))
    assert live.is_playing()

    assert render_block() == b"\x00" * (960 * 2)
    assert not live.is_playing()
    assert states[-1] == "idle"
    assert stream.aborts == 0
    assert stream.writes == []

    await live.stop()


async def test_flush_playback_is_lock_only_and_under_50ms():
    stream = _FakeStream()
    live, fake, _connect, _client = _make_session(stream=stream)
    assert await live.start() is True

    live.enqueue_audio(b"\x01\x00" * 2048)
    assert live._pcm_buf
    elapsed = live.flush_playback()
    assert elapsed < 50.0
    assert live._pcm_buf == bytearray()
    assert live._priming is True
    assert live._turn_audio_done is False
    assert stream.aborts == 0
    assert stream.starts == 0
    assert not live.is_playing()

    # Server-side interruption must use the same immediate flush path.
    live.enqueue_audio(b"\x02\x00" * 2048)
    fake.inbox.put_nowait(
        types.LiveServerMessage(
            server_content=types.LiveServerContent(interrupted=True)
        )
    )
    await asyncio.sleep(0.05)
    assert live._pcm_buf == bytearray()
    assert stream.aborts == 0
    assert live._last_barge_ms < 50.0

    await live.stop()


async def test_live_output_resamples_24khz_pcm_for_48khz_device():
    live, _fake, _connect, _client = _make_session()
    live._output_sample_rate = 48000

    live.enqueue_audio(struct.pack("<hhh", 0, 1000, 2000))

    assert struct.unpack("<hhhhhh", bytes(live._pcm_buf)) == (
        0,
        500,
        1000,
        1500,
        2000,
        2000,
    )
    await live.stop()


# ── 4. LOCAL / private mode disconnect and screen egress block ────────────────


async def test_private_mode_disconnects_and_blocks_screen_frames(monkeypatch):
    called = {"jpeg": 0}

    def fake_jpeg():
        called["jpeg"] += 1
        return b"\xff\xd8fake-jpeg\xff\xd9"

    monkeypatch.setattr(GeminiLiveSession, "_capture_screen_jpeg", staticmethod(fake_jpeg))

    live, fake, _connect, _client = _make_session()
    assert await live.start() is True
    assert live.connected is True

    status = await live.set_private_mode(True)
    assert status["private_mode"] is True
    assert status["connected"] is False
    assert live.connected is False
    assert fake.closed is True

    before = len(fake.realtime)
    assert await live.send_screen_frame(watch=False) is False
    assert await live.send_screen_frame(watch=True) is False
    assert len(fake.realtime) == before
    assert called["jpeg"] == 0

    await live.stop()


async def test_connected_requires_live_receive_and_audio_tasks():
    live, fake, _connect, _client = _make_session()
    assert await live.start() is True
    assert live.connected is True
    await asyncio.sleep(0.01)

    receive_task = live._receive_task
    receive_task.cancel()
    await asyncio.gather(receive_task, return_exceptions=True)

    assert live.connected is False
    assert fake.closed is True
    await live.stop()


# ── 5. Windows PowerShell command parsing regression ──────────────────────────


def test_powershell_command_string_is_split_and_safe(monkeypatch):
    seen = {}

    def fake_run(cmd_list, **kwargs):
        seen["cmd"] = cmd_list
        return SimpleNamespace(returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr(
        "nexus_tools.tools.t01_system_command.subprocess.run", fake_run
    )

    result = json.loads(run_system_command('powershell -Command "Write-Output ok"'))
    assert result["success"] is True
    assert result["result"].strip() == "ok"
    assert seen["cmd"] == ["powershell", "-Command", "Write-Output ok"]

    blocked = json.loads(
        run_system_command('powershell -Command "Write-Output ok; Remove-Item x"')
    )
    assert blocked["success"] is False
    assert "metacharacter" in blocked["error"]


# ── 6. Receive loop survives multiple turns after turn_complete ───────────────


async def test_receive_loop_survives_turn_complete_across_turns():
    deltas = []
    callbacks = LiveSessionCallbacks(
        on_subtitle_delta=lambda text, reset: deltas.append((text, reset))
    )
    live, fake, _connect, _client = _make_session(callbacks=callbacks)
    live._schedule_memory_extraction = lambda: None  # keep test offline
    assert await live.start() is True

    for text in ("first turn reply", "second turn reply"):
        fake.inbox.put_nowait(
            types.LiveServerMessage(
                server_content=types.LiveServerContent(
                    output_transcription=types.Transcription(text=text),
                    turn_complete=True,
                )
            )
        )

    await asyncio.sleep(0.25)
    assert [text for text, _ in deltas] == ["first turn reply", "second turn reply"]
    # The receive task must NOT terminate after the first turn_complete.
    assert live._receive_task is not None
    assert not live._receive_task.done()
    assert live.connected is True

    await live.stop()


async def test_turn_scoped_receive_iterator_keeps_the_same_live_session():
    session = _TurnScopedSession()
    live, fake, connect, _client = _make_session(session=session)
    live._schedule_memory_extraction = lambda: None
    assert await live.start() is True
    assert await live.toggle_activity() is True
    await live.hold_activity("up")

    session.inbox.put_nowait(
        types.LiveServerMessage(
            server_content=types.LiveServerContent(
                output_transcription=types.Transcription(text="Turn one."),
                turn_complete=True,
            )
        )
    )
    for _ in range(50):
        if session.receive_calls >= 2:
            break
        await asyncio.sleep(0.01)

    assert live.connected is True
    assert len(connect.models) == 1
    assert await live.toggle_activity() is True
    starts = [call for call in fake.realtime if "activity_start" in call]
    assert len(starts) == 2
    assert live._session is session
    assert len(connect.models) == 1

    await live.hold_activity("up")
    await live.stop()


# ── 7. Explicit activity detection + no audio_stream_end on release ───────────


async def test_activity_detection_disabled_and_hold_release_has_no_stream_end():
    cfg = LiveRuntimeConfig(api_key="test-key")
    frame = build_live_connect_config(cfg).model_dump(exclude_none=True)
    realtime = frame["realtime_input_config"]
    assert realtime["automatic_activity_detection"]["disabled"] is True

    live, fake, _connect, _client = _make_session(cfg=cfg)
    assert await live.start() is True
    live._setup_ready.set()

    await live.hold_activity("down")
    assert any("activity_start" in call for call in fake.realtime)

    await live.hold_activity("up")
    ends = [call for call in fake.realtime if "activity_end" in call]
    assert len(ends) == 1
    assert "audio_stream_end" not in ends[0]
    assert ends[0]["activity_end"] is not None

    await live.stop()


async def test_setup_is_ready_immediately_after_connect():
    errors = []
    live, fake, _connect, _client = _make_session(
        callbacks=LiveSessionCallbacks(on_error=errors.append)
    )
    assert await live.start() is True
    assert live._setup_ready.is_set()

    started_at = time.perf_counter()
    await asyncio.wait_for(live.hold_activity("down"), timeout=0.05)
    elapsed = time.perf_counter() - started_at
    assert elapsed < 0.05
    assert any("activity_start" in call for call in fake.realtime)
    assert not any("setup_complete timed out" in error for error in errors)
    await live._handle_message(SimpleNamespace(setup_complete=True))
    await live.hold_activity("up")
    await live.stop()


async def test_hold_to_talk_drains_stale_capture_frames_before_activity():
    capture = _FakeCapture()
    capture._frame_queue = queue.Queue()
    capture._frame_queue.put_nowait(b"stale-before-keydown")
    live, _fake, _connect, _client = _make_session(capture=capture)
    assert await live.start() is True
    live._setup_ready.set()

    await live.hold_activity("down")
    assert live.activity_active is True
    assert capture._frame_queue.empty()
    await live.hold_activity("up")
    await live.stop()


async def test_click_to_talk_auto_stops_after_speech_then_silence():
    capture = _QueuedCapture()
    cfg = LiveRuntimeConfig(
        api_key="test-key",
        silence_stop_s=0.09,
        no_speech_timeout_s=1.0,
    )
    live, fake, _connect, _client = _make_session(cfg=cfg, capture=capture)
    speech = b"\x01\x00" * 480
    silence = b"\x00" * 960
    live._is_speech_frame = lambda frame: frame == speech
    assert await live.start() is True
    for _ in range(50):
        if capture.live_queue is not None:
            break
        await asyncio.sleep(0.01)
    assert capture.live_queue is not None

    assert await live.toggle_activity() is True
    for frame in [speech] * 5 + [silence] * 3:
        capture.live_queue.put_nowait(frame)
        await asyncio.sleep(0.005)

    for _ in range(50):
        if not live.activity_active:
            break
        await asyncio.sleep(0.01)
    assert live.activity_active is False
    assert len([call for call in fake.realtime if "activity_end" in call]) == 1
    await live.stop()


async def test_right_alt_hold_does_not_auto_stop_during_silence():
    capture = _QueuedCapture()
    cfg = LiveRuntimeConfig(
        api_key="test-key",
        silence_stop_s=0.06,
        no_speech_timeout_s=0.06,
    )
    live, fake, _connect, _client = _make_session(cfg=cfg, capture=capture)
    live._is_speech_frame = lambda _frame: False
    assert await live.start() is True
    for _ in range(50):
        if capture.live_queue is not None:
            break
        await asyncio.sleep(0.01)
    assert capture.live_queue is not None

    await live.hold_activity("down", auto_stop=False)
    for _ in range(8):
        capture.live_queue.put_nowait(b"\x00" * 960)
        await asyncio.sleep(0.005)
    await asyncio.sleep(0.1)
    assert live.activity_active is True
    assert not any("activity_end" in call for call in fake.realtime)

    await live.hold_activity("up")
    assert any("activity_end" in call for call in fake.realtime)
    await live.stop()


async def test_click_to_talk_no_speech_timeout_returns_to_idle():
    capture = _QueuedCapture()
    cfg = LiveRuntimeConfig(api_key="test-key", no_speech_timeout_s=0.06)
    states = []
    live, fake, _connect, _client = _make_session(
        cfg=cfg,
        capture=capture,
        callbacks=LiveSessionCallbacks(on_state=states.append),
    )
    assert await live.start() is True
    for _ in range(50):
        if capture.live_queue is not None:
            break
        await asyncio.sleep(0.01)
    assert capture.live_queue is not None

    assert await live.toggle_activity() is True
    for _ in range(50):
        if not live.activity_active:
            break
        await asyncio.sleep(0.01)
    assert live.activity_active is False
    assert states[-1] == "idle"
    assert any("activity_end" in call for call in fake.realtime)
    await live.stop()


async def test_click_to_talk_max_listen_time_ends_stuck_listening():
    capture = _QueuedCapture()
    cfg = LiveRuntimeConfig(api_key="test-key", no_speech_timeout_s=60.0)
    states = []
    live, fake, _connect, _client = _make_session(
        cfg=cfg,
        capture=capture,
        callbacks=LiveSessionCallbacks(on_state=states.append),
    )
    live.max_listen_s = 0.06
    assert await live.start() is True
    for _ in range(50):
        if capture.live_queue is not None:
            break
        await asyncio.sleep(0.01)
    assert capture.live_queue is not None

    assert await live.toggle_activity() is True
    for _ in range(50):
        if not live.activity_active:
            break
        await asyncio.sleep(0.01)

    assert live.activity_active is False
    assert states[-1] == "idle"
    assert any("activity_end" in call for call in fake.realtime)
    await live.stop()


async def test_thinking_watchdog_resets_state_and_drops_unresponsive_session(caplog):
    states = []
    live, fake, _connect, _client = _make_session(
        callbacks=LiveSessionCallbacks(on_state=states.append)
    )
    live.thinking_timeout_s = 0.2
    assert await live.start() is True

    await live.hold_activity("down")
    await live.hold_activity("up")
    assert states[-1] == "thinking"
    await asyncio.sleep(0.25)

    assert states[-1] == "idle"
    assert fake.closed is True
    assert live.connected is False
    assert "Gemini Live produced no response" in caplog.text
    await live.stop()


# ── 8. System instruction + typed tool schemas ────────────────────────────────


def test_system_instruction_and_typed_tool_schemas(monkeypatch):
    monkeypatch.setattr(
        "nexus_memory.user_profile.get_user_profile",
        lambda: SimpleNamespace(recall=lambda limit=8: ["User likes tea"]),
    )
    monkeypatch.setattr(
        "nexus_memory.knowledge_graph.get_knowledge_graph",
        lambda: SimpleNamespace(
            snapshot=lambda limit=8: {"entities": [{"name": "Asha"}], "relations": []}
        ),
    )
    cfg = LiveRuntimeConfig(api_key="test-key")
    frame = build_live_connect_config(cfg).model_dump(exclude_none=True)

    instruction = frame["system_instruction"]
    assert isinstance(instruction, str)
    assert "NEXUS" in instruction
    assert "LOCAL DATE/TIME/TIMEZONE" in instruction
    assert "COMPACT PERSISTENT MEMORY" in instruction

    declarations = frame["tools"][0]["function_declarations"]
    by_name = {declaration["name"]: declaration for declaration in declarations}
    assert declarations
    for declaration in declarations:
        schema = declaration["parameters_json_schema"]
        assert "properties" in schema
        assert "additionalProperties" not in schema
        assert schema["type"] == "object"

    non_blocking = [d for d in declarations if d["name"] in NON_BLOCKING_TOOLS]
    assert non_blocking
    for declaration in non_blocking:
        behavior = declaration.get("behavior")
        assert getattr(behavior, "value", behavior) == "NON_BLOCKING"

    device = by_name["device_control"]["parameters_json_schema"]["properties"]
    assert device["level"] == {"type": "integer", "default": 50}
    assert device["confirm"] == {"type": "boolean", "default": False}
    assert set(by_name) == set(LOCAL_FUNCTION_TOOLS)
    assert by_name["web_tools"]["parameters_json_schema"]["properties"]["action"]["type"] == "string"


async def test_screen_and_browser_tools_execute_locally(monkeypatch):
    live, fake, _connect, _client = _make_session()
    assert await live.start() is True

    import nexus_tools.registry as registry_module

    def unexpected_registry_lookup():
        raise AssertionError("Local Live tools must not use ToolRegistry")

    monkeypatch.setattr(registry_module, "get_tool_registry", unexpected_registry_lookup)
    captured_urls = []
    monkeypatch.setattr(
        "webbrowser.open", lambda url: captured_urls.append(url) or True
    )

    async def screen_sent():
        return True

    live._send_one_screen_frame = screen_sent
    await live._execute_tool("screen-1", "screen_vision", {})
    await live._execute_tool(
        "browser-1", "browser_open_url", {"url": "https://example.com"}
    )
    await live._execute_tool(
        "browser-2", "browser_open_url", {"url": "file:///private.txt"}
    )

    results = [
        item["function_responses"][0].response["result"]
        for item in fake.tool_responses
    ]
    assert results[0] == {
        "success": True,
        "result": "Screenshot captured and sent to live vision stream.",
    }
    assert results[1] == {
        "success": True,
        "result": "Opened https://example.com",
    }
    assert results[2]["success"] is False
    assert captured_urls == ["https://example.com"]

    await live.stop()


async def test_quota_error_sets_cooldown_and_reports_fallback():
    errors = []
    live, fake, _connect, _client = _make_session(
        callbacks=LiveSessionCallbacks(on_error=errors.append)
    )
    calls = []

    def quota_connect(*, model, config):
        calls.append(model)
        return _FakeConnectCM(
            fake, RuntimeError("1011 You exceeded your current quota")
        )

    client = SimpleNamespace(
        aio=SimpleNamespace(live=SimpleNamespace(connect=quota_connect))
    )
    live._client_factory = lambda **kwargs: client

    assert await live.start() is False
    assert errors == ["Gemini Live quota exceeded — using local/Groq fallback"]
    first_call_count = len(calls)
    assert first_call_count > 0
    assert live.quota_cooldown_active is True
    assert await live.start() is False
    assert len(calls) == first_call_count
    assert live._quota_cooldown_until > time.monotonic()


async def test_quota_status_is_not_overwritten_by_generic_fallback_note():
    from nexus_overlay.core_integration import OverlayIntegration

    async def failed_start():
        return False

    live = SimpleNamespace(
        private_mode=False,
        connected=False,
        quota_cooldown_active=True,
        start=failed_start,
    )
    ws = MagicMock()
    integration = OverlayIntegration.__new__(OverlayIntegration)
    integration._live_session = live
    integration._live_spec = SimpleNamespace(enabled=True)
    integration._private_mode = False
    integration._ws_server = ws

    assert await integration._ensure_live_for_voice() is False
    ws.send_message.assert_not_called()


# ── 9. Double initialize() must preserve an active Live session ───────────────


def test_double_initialize_does_not_overwrite_active_live_session():
    from nexus_overlay.core_integration import OverlayIntegration

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._live_session = object()  # active/connecting sentinel
    integ._live_spec = None
    integ._private_mode = False
    integ._orchestrator = None
    integ._wake_word_daemon = None
    integ._tts_engine = None
    integ._bus_subscribed = True
    integ._ws_server = MagicMock()
    integ._audio_tap = MagicMock()

    sentinel = integ._live_session
    assert integ.initialize() is True
    assert integ._live_session is sentinel

    # A second initialize (main.py does this) must still keep the same object.
    assert integ.initialize() is True
    assert integ._live_session is sentinel
    integ._ws_server.set_live_status_provider.assert_called()
    integ._ws_server.set_control_callback.assert_called()


def test_passive_capture_vad_does_not_interrupt_live_playback():
    from nexus_audio.capture import AudioCapture
    from nexus_overlay.core_integration import OverlayIntegration

    live = SimpleNamespace(
        connected=True,
        is_playing=lambda: True,
        flush_playback=MagicMock(),
    )
    integration = OverlayIntegration.__new__(OverlayIntegration)
    integration._live_session = live
    integration._tts_engine = SimpleNamespace(is_speaking=lambda: True)

    capture = AudioCapture()
    capture._barge_grace_s = 0.0
    capture._live_barge_min_frames = 1
    capture._vad = SimpleNamespace(is_speech=lambda _frame: True)
    capture.set_barge_in_handler(
        integration._dispatch_barge_in,
        integration._barge_in_is_speaking,
    )

    assert capture.check_frame_for_barge_in(b"\x01\x00", min_frames=1) is False
    assert integration._barge_in_is_speaking() is False
    live.flush_playback.assert_not_called()


def test_monitor_keeps_live_speaking_state_until_pcm_drains(monkeypatch):
    import threading
    import nexus_overlay.core_integration as integration_module
    from nexus_overlay.core_integration import OverlayIntegration

    integration = OverlayIntegration.__new__(OverlayIntegration)
    integration._state_lock = threading.Lock()
    integration._current_state = "speaking"
    integration._live_session = SimpleNamespace(is_playing=lambda: True)
    integration._tts_engine = SimpleNamespace(is_speaking=lambda: False)
    integration._ws_server = MagicMock()
    integration._monitor_running = True
    integration.set_state = MagicMock()

    def stop_after_first_tick(_delay):
        integration._monitor_running = False

    monkeypatch.setattr(integration_module.time, "sleep", stop_after_first_tick)
    integration._monitor_loop()
    integration.set_state.assert_not_called()


# ── 10. EYE is explicit opt-in; LOCAL mode still blocks screen frames ─────────


async def test_eye_explicit_opt_in_but_private_mode_blocks(monkeypatch):
    monkeypatch.setattr(
        GeminiLiveSession,
        "_capture_screen_jpeg",
        staticmethod(lambda: b"\xff\xd8fake-jpeg\xff\xd9"),
    )

    cfg = LiveRuntimeConfig(api_key="test-key", vision_enabled=False)
    live, fake, _connect, _client = _make_session(cfg=cfg)
    assert await live.start() is True
    assert live.config.vision_enabled is False

    # EYE click is an explicit opt-in even though auto-vision is off in config.
    assert await live.send_screen_frame(watch=False) is True
    assert len(fake.realtime) == 1
    call = fake.realtime[0]
    assert "video" in call and "media" not in call
    assert call["video"].mime_type == "image/jpeg"

    assert await live.set_vision_watch(True) is True
    await asyncio.sleep(0.05)
    assert await live.set_vision_watch(False) is False

    # LOCAL mode immediately disconnects and blocks every outbound frame.
    await live.set_private_mode(True)
    before = len(fake.realtime)
    assert await live.send_screen_frame(watch=False) is False
    assert await live.set_vision_watch(True) is False
    assert len(fake.realtime) == before

    await live.stop()
