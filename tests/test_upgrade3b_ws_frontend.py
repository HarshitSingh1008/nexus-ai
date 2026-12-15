import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


@pytest.mark.asyncio
async def test_mic_voice_and_control_callbacks_run_in_background_and_reply_to_sender(
    monkeypatch,
):
    from nexus_overlay import websocket_server

    monkeypatch.setattr(
        websocket_server,
        "get_overlay_config",
        lambda: SimpleNamespace(
            ws_host="127.0.0.1",
            ws_port=8765,
            ws_path="/nexus/overlay",
            state_debounce_ms=0,
        ),
    )

    server = websocket_server.OverlayWebSocketServer()
    release_callbacks = asyncio.Event()
    started_callbacks = []
    mic_started = asyncio.Event()
    voice_started = asyncio.Event()

    async def mic_callback(action):
        started_callbacks.append(("mic", action))
        mic_started.set()
        await release_callbacks.wait()

    async def voice_callback(audio, audio_format):
        started_callbacks.append(("voice", audio, audio_format))
        voice_started.set()
        await release_callbacks.wait()
        return "ignored existing voice callback result"

    async def control_callback(action):
        started_callbacks.append(("control", action))
        await release_callbacks.wait()
        return {"type": "result", "action": action}

    server.set_mic_callback(mic_callback)
    server.set_voice_input_callback(voice_callback)
    server.set_control_callback(control_callback)

    first_client = AsyncMock()
    second_client = AsyncMock()
    await server._handle_incoming_message(
        first_client, json.dumps({"type": "mic_toggle"})
    )
    await server._handle_incoming_message(
        second_client,
        json.dumps({"type": "voice_input", "audio": "AQID", "format": "webm"}),
    )
    await server._handle_incoming_message(
        first_client, json.dumps({"type": "get_models"})
    )

    await asyncio.wait_for(mic_started.wait(), timeout=1)
    await asyncio.wait_for(voice_started.wait(), timeout=1)
    assert ("control", "get_models") in started_callbacks
    first_client.send.assert_not_awaited()
    second_client.send.assert_not_awaited()

    release_callbacks.set()
    await asyncio.sleep(0)
    await asyncio.sleep(0)

    first_client.send.assert_awaited_once()
    second_client.send.assert_not_awaited()
    response = json.loads(first_client.send.await_args.args[0])
    assert response == {"type": "result", "action": "get_models"}


def test_server_start_reports_bind_failure(monkeypatch):
    from nexus_overlay import websocket_server

    monkeypatch.setattr(
        websocket_server,
        "get_overlay_config",
        lambda: SimpleNamespace(
            ws_host="127.0.0.1",
            ws_port=8765,
            ws_path="/nexus/overlay",
            state_debounce_ms=0,
        ),
    )

    async def fail_to_bind(*args, **kwargs):
        raise OSError("address already in use")

    monkeypatch.setattr(websocket_server, "ws_serve", fail_to_bind)
    server = websocket_server.OverlayWebSocketServer()

    assert server.start() is False
    assert server.is_running is False
