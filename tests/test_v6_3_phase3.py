"""NEXUS AI v6.3 (Phase 3) — Mid-Turn Voice Steering, Duplex Peer Mode & Rolling Dual Captions."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock


def test_v6_3_voice_steering_queue_and_executor_consume():
    """VoiceSteeringController queues Right-Alt mid-turn steers when task is active and consumes cleanly."""
    from nexus_overlay.voice_steering import VoiceSteeringController

    ctl = VoiceSteeringController()
    assert ctl.is_task_active() is False
    assert ctl.route_utterance("open notepad") is False

    ctl.set_task_active(True, "task-99")
    assert ctl.is_task_active() is True
    assert ctl.route_utterance("make it concise", source="right_alt") is True
    assert ctl.route_utterance("use dark mode", source="right_alt") is True

    steers = ctl.consume_pending_steers()
    assert len(steers) == 2
    assert steers[0]["instruction"] == "make it concise"
    assert steers[1]["instruction"] == "use dark mode"
    assert ctl.consume_pending_steers() == []


def test_v6_3_duplex_config_and_stale_tool_gate():
    """DuplexSessionConfig coerces minimal->low, throttles 1 FPS, gates stale tool results, and calls complete()."""
    from nexus_brain.duplex_session import DuplexSession, DuplexSessionConfig

    cfg = DuplexSessionConfig(thinking_level="minimal")
    assert cfg.thinking_level == "low"
    assert cfg.api_version == "v1beta"
    assert cfg.duplex_mode is False

    sess = DuplexSession(config=cfg)
    assert sess.should_send_video_frame(now=10.0) is True
    assert sess.should_send_video_frame(now=10.4) is False
    assert sess.should_send_video_frame(now=11.1) is True

    ep1 = sess.begin_tool_epoch()
    assert sess.is_tool_epoch_valid(ep1) is True
    sess.bump_cancel_epoch()
    assert sess.is_tool_epoch_valid(ep1) is False

    fake_live = MagicMock()
    fake_live.complete = AsyncMock()
    sess._interaction = fake_live
    asyncio.run(sess.close())
    fake_live.complete.assert_awaited_once()


def test_v6_3_rolling_dual_speaker_captions_and_badge():
    """AgentCursor.set_rolling_caption preserves simultaneous YOU + NEXUS lines and action badge."""
    from nexus_ui.agent_cursor import AgentCursor
    from nexus_ui.overlay_renderer import render_fullscreen_overlay_bgra

    cursor = AgentCursor()
    cursor.set_rolling_caption("user", "Check my PRs", badge="STEER", reset=True)
    cursor.set_rolling_caption("nexus", "Opening GitHub now", badge="CHROME MCP", reset=True)

    captions = cursor.get_rolling_captions()
    assert len(captions) == 2
    assert captions["user"]["text"] == "Check my PRs"
    assert captions["nexus"]["text"] == "Opening GitHub now"
    assert captions["nexus"]["badge"] == "CHROME MCP"

    buf = render_fullscreen_overlay_bgra(1280, 720, rolling_captions=captions)
    assert buf is not None and len(buf) == 1280 * 720 * 4
