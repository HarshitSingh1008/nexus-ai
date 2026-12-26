"""Headless control-dispatch tests for Sovereign Cockpit buttons & listening toggle."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from nexus_overlay.control_handlers import OverlayControlMixin


class _DummyHost(OverlayControlMixin):
    def __init__(self):
        self._live_session = SimpleNamespace(
            private_mode=False,
            connected=True,
            _vision_watch=False,
            _mic_muted=False,
            _speaker_muted=False,
            _audio_out=SimpleNamespace(muted=False, flush=lambda: 0.0),
            set_vision_watch=AsyncMock(return_value=True),
            flush_playback=lambda: 0.0,
        )
        self._ws_server = SimpleNamespace(
            send_vision_status=lambda _v: None,
            send_tool_event=lambda *_a, **_kw: None,
            set_subtitles_enabled=lambda _v: None,
        )
        self._current_state = "idle"
        self._tts_engine = None
        self._handle_mic_toggle = AsyncMock()
        self._push_vision_status = lambda _v: None
        self.set_state = lambda s: setattr(self, "_current_state", s)


def test_all_bottom_left_buttons_and_listen_toggle_dispatch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    host = _DummyHost()

    r_listen = asyncio.run(host._handle_control("toggle_listen"))
    assert r_listen["type"] == "listen_toggled"
    host._handle_mic_toggle.assert_awaited_once_with("mic_toggle")

    r_cfg = asyncio.run(host._handle_control('set_hud_config:{"cursor_mode":"system_cursor","cursor_speed":"slow","cursor_accent":"skydive_cobalt"}'))
    assert r_cfg["hud_config"]["cursor_mode"] == "system_cursor"
    assert r_cfg["hud_config"]["cursor_speed"] == "deliberate"
    assert r_cfg["hud_config"]["cursor_accent"] == "skydive_cobalt"

    r_vis = asyncio.run(host._handle_control("screen_vision:toggle"))
    assert r_vis["type"] == "vision_status" and r_vis["enabled"] is True

    r_dg = asyncio.run(host._handle_control("toggle_delete_gate"))
    assert r_dg["type"] == "delete_gate_status" and isinstance(r_dg["enabled"], bool)

    r_sub = asyncio.run(host._handle_control("set_subtitles_enabled:false"))
    assert r_sub == {"type": "subtitle_preference", "enabled": False}

    r_ink = asyncio.run(host._handle_control("ink_guide"))
    assert r_ink == {"type": "ink_guide_status", "active": True}

    r_cp = asyncio.run(host._handle_control("checkpoint_save"))
    assert r_cp["type"] == "checkpoint_saved"
