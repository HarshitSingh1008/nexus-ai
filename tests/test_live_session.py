"""Upgrade #3A tests for the native Gemini Live full-duplex spine."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from google.genai import types
from pydantic import ValidationError

from nexus_brain.live_session import (
    BLOCKING_TOOLS,
    NON_BLOCKING_TOOLS,
    GeminiLiveSession,
    LiveRuntimeConfig,
    LiveSessionCallbacks,
    build_live_connect_config,
)
from nexus_config.runtime_spec import LiveSpec, NexusRuntimeSpec
from nexus_tools.tools.t01_system_command import run_system_command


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
        self.contexts = []

    def __call__(self, *, model, config):
        self.models.append(model)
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
    with pytest.raises(ValidationError):
        LiveSpec(unknown_field=True)

    cfg = LiveRuntimeConfig.from_spec(spec, api_key="test-key")
    frame = build_live_connect_config(cfg).model_dump(exclude_none=True)

    assert frame["response_modalities"] == ["AUDIO"]
    assert frame["input_audio_transcription"] == {}
    assert frame["output_audio_transcription"] == {}
    assert frame["speech_config"]["voice_config"]["prebuilt_voice_config"]["voice_name"] == "Puck"
    assert frame["tools"][-1] == {"google_search": {}}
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


async def test_live_connects_with_primary_then_fallback_model():
    live, _session, connect, client = _make_session(fail_models=("gemini-4-live",))
    seen_kwargs = {}
    live._client_factory = lambda **kwargs: seen_kwargs.update(kwargs) or client

    assert await live.start() is True
    assert connect.models == ["gemini-4-live", "gemini-3.8-live"]
    assert live._active_model == "gemini-3.8-live"
    assert seen_kwargs["api_key"] == "test-key"
    assert seen_kwargs["http_options"] == {"api_version": "v1beta"}

    await live.stop()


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


# ── 3. Barge-in queue clear <50ms ─────────────────────────────────────────────


async def test_barge_in_clears_playback_queue_in_under_50ms():
    stream = _FakeStream()
    live, fake, _connect, _client = _make_session(stream=stream)
    assert await live.start() is True

    for _ in range(64):
        live.enqueue_audio(b"\x01\x00" * 2048)
    assert not live._playback_queue.empty()

    elapsed = live.flush_playback()
    assert elapsed < 50.0
    assert live._playback_queue.empty()
    assert stream.aborts >= 1
    assert not live.is_playing()

    # Server-side interruption must use the same immediate flush path.
    live.enqueue_audio(b"\x02\x00" * 2048)
    fake.inbox.put_nowait(
        types.LiveServerMessage(
            server_content=types.LiveServerContent(interrupted=True)
        )
    )
    await asyncio.sleep(0.05)
    assert live._playback_queue.empty()
    assert live._last_barge_ms < 50.0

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


# ── 5. Windows PowerShell command parsing regression ──────────────────────────


def test_powershell_command_string_is_split_and_safe(monkeypatch):
    seen = {}

    def fake_run(cmd_list, **kwargs):
        seen["cmd"] = cmd_list
        return SimpleNamespace(returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr(
        "nexus_tools.tools.t01_system_command.subprocess.run", fake_run
    )

    result = json.loads(run_system_command.func('powershell -Command "Write-Output ok"'))
    assert result["success"] is True
    assert result["result"].strip() == "ok"
    assert seen["cmd"] == ["powershell", "-Command", "Write-Output ok"]

    blocked = json.loads(
        run_system_command.func('powershell -Command "Write-Output ok; Remove-Item x"')
    )
    assert blocked["success"] is False
    assert "metacharacter" in blocked["error"]
