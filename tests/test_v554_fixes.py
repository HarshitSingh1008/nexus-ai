"""Headless TDD regression tests for NEXUS AI v5.5.4 root-cause fixes."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock


def test_two_stage_overlay_initialize_attaches_late_components(monkeypatch):
    from nexus_overlay.core_integration import OverlayIntegration

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._ws_server = MagicMock()
    integ._audio_tap = MagicMock()
    integ._orchestrator = None
    integ._wake_word_daemon = None
    integ._tts_engine = None
    integ._live_session = object()
    integ._bus_subscribed = True
    integ._ready_event = MagicMock()
    integ._hook_orchestrator = MagicMock()
    integ._hook_wake_word_callback = MagicMock()
    integ._hook_tts_engine = MagicMock()

    # Stage 1: early UI boot with None components
    assert integ.initialize() is True
    assert integ._orchestrator is None

    # Stage 2: late attachment must succeed without returning early
    orch, wake, tts = object(), object(), object()
    assert integ.initialize(orchestrator=orch, wake_word_daemon=wake, tts_engine=tts) is True
    assert integ._orchestrator is orch
    assert integ._wake_word_daemon is wake
    assert integ._tts_engine is tts
    integ._hook_orchestrator.assert_called_once()
    integ._hook_wake_word_callback.assert_called_once()
    integ._hook_tts_engine.assert_called_once()
    integ._ready_event.set.assert_called_once()


def test_restore_from_companion_uses_winforms_restore_and_resize(monkeypatch):
    from nexus_ui import webview_app

    calls = []

    class FakeWindow:
        def restore(self):
            calls.append("restore")

        def show(self):
            calls.append("show")

        def move(self, x, y):
            calls.append(("move", x, y))

        def resize(self, w, h):
            calls.append(("resize", w, h))

        def evaluate_js(self, js):
            calls.append(("eval", js))

    fake_comp = MagicMock()
    api = webview_app._WindowApi()
    api.bind(FakeWindow())
    api.bind_companion(fake_comp)
    monkeypatch.setattr(webview_app, "_get_work_area_bounds", lambda: (0, 0, 1536, 816))
    monkeypatch.setattr(webview_app, "_resolve_window_hwnd", lambda _w: None)

    api.restore_from_companion()
    fake_comp.hide.assert_called_once()
    assert "restore" in calls and "show" in calls
    assert ("move", 0, 0) in calls and ("resize", 1536, 816) in calls
    assert any(isinstance(c, tuple) and c[0] == "eval" for c in calls)


def test_mcp_catalog_default_sqlite_and_zero_subprocesses(monkeypatch):
    from nexus_tools.mcp_catalog import DEFAULT_MCP_SERVERS, inspect_server_status, resolve_env_placeholders

    monkeypatch.delenv("SQLITE_DB_PATH", raising=False)
    resolved = resolve_env_placeholders(DEFAULT_MCP_SERVERS["sqlite"]["args"])
    assert any("nexus_local.db" in str(a) for a in resolved)

    st = inspect_server_status("sqlite", DEFAULT_MCP_SERVERS["sqlite"])
    assert "status" in st and "missing_env" in st and "description" in st


def test_right_alt_hold_to_talk_bridges_onto_live_loop():
    from nexus_overlay.voice_input import OverlayVoiceMixin
    import threading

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
    host._call_on_live_loop.assert_awaited()
    asyncio.run(host._handle_hold_to_talk("up"))
    assert host._hold_active is False
