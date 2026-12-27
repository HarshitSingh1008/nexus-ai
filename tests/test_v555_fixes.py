"""Headless TDD regression tests for NEXUS AI v5.5.5 (no green border, silent minimized Right-Alt, instant companion)."""

from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock


def test_right_alt_hold_to_talk_does_not_summon_minimized_cockpit():
    from nexus_overlay.voice_input import OverlayVoiceMixin

    class _Host(OverlayVoiceMixin):
        def __init__(self):
            self._hold_lock = threading.Lock()
            self._hold_active = False
            self._hold_started_at = 0.0
            self._live_session = SimpleNamespace(
                private_mode=False,
                connected=True,
                activity_active=False,
                hold_activity=AsyncMock(),
            )
            self._live_enabled = lambda: True
            self._wake_word_daemon = None
            self._tts_engine = None
            self.summon_overlay = MagicMock()
            self.on_user_turn_start = MagicMock()
            self._call_on_live_loop = AsyncMock(side_effect=lambda fn: fn())

    host = _Host()
    asyncio.run(host._handle_hold_to_talk("down"))
    assert host._hold_active is True
    host.summon_overlay.assert_not_called()
    asyncio.run(host._handle_hold_to_talk("up"))
    assert host._hold_active is False


def test_agent_cursor_perimeter_border_is_disabled_by_default(monkeypatch):
    from nexus_ui.agent_cursor import AgentCursor

    monkeypatch.setenv("NEXUS_AGENT_CURSOR", "0")
    cur = AgentCursor()
    assert cur._border_enabled_by_config is False
    cur.set_mode_border("ink")
    assert cur._active_border is False
    cur.set_active_border(True)
    assert cur._active_border is False
    cur.set_active_border(False)
    assert cur._active_border is False


def test_corner_companion_applies_instant_state_and_audio_ws_payloads():
    from nexus_ui.corner_companion import CornerCompanion

    cc = CornerCompanion()
    cc.apply_ws_payload({"type": "state", "value": "listening"})
    assert cc.state.brain_state == "LISTENING"

    cc.apply_ws_payload({"type": "audio", "source": "mic", "level": 0.72})
    assert cc.state.mic_rms == 0.72

    cc.apply_ws_payload({"type": "state", "value": "speaking"})
    cc.apply_ws_payload({"type": "audio", "source": "speaker", "level": 0.88})
    assert cc.state.brain_state == "SPEAKING"
    assert cc.state.speaker_rms == 0.88

    cc.apply_ws_payload({"type": "state", "value": "idle"})
    assert cc.state.brain_state == "STANDBY"
