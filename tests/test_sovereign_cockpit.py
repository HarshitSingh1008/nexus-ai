import json
import time
import asyncio
from types import SimpleNamespace

from nexus_overlay.control_handlers import build_mcp_catalog_payload, normalize_hud_theme


def test_mcp_catalog_payload_uses_read_only_catalog_statuses():
    class CatalogOnlyHub:
        def __init__(self):
            self._conns = {}

        def list_catalog(self):
            return {
                "servers": [
                    {"name": "github", "status": "ready", "transport": "http"},
                    {"name": "local", "status": "missing_runtime", "transport": "stdio"},
                ]
            }

    hub = CatalogOnlyHub()

    result = build_mcp_catalog_payload(hub)

    assert result == {
        "ready_count": 1,
        "total_count": 2,
        "servers": [
            {"id": "github", "name": "github", "status": "ready", "transport": "http"},
            {"id": "local", "name": "local", "status": "missing_runtime", "transport": "stdio"},
        ],
    }
    assert hub._conns == {}


def test_request_status_returns_read_only_mcp_catalog(monkeypatch):
    from nexus_brain import live_audio_output
    from nexus_overlay.control_handlers import OverlayControlMixin
    from nexus_tools.mcp_hub import MCPHub
    from nexus_tools import mcp_hub as mcp_module

    hub = MCPHub()
    monkeypatch.setattr(mcp_module, "get_mcp_hub", lambda: hub)
    monkeypatch.setattr(live_audio_output, "list_output_devices", lambda: [])
    monkeypatch.setattr(live_audio_output, "select_best_output_device", lambda _device: (None, "Default", "", 48000, 2))

    class Handler(OverlayControlMixin):
        pass

    handler = object.__new__(Handler)
    handler._phone_remote = None
    result = asyncio.run(handler._ctrl_sovereign_hud("request_status", None))

    assert result["type"] == "hud_telemetry"
    assert result["mcp_hub"]["total_count"] == 8
    assert all({"id", "name", "status", "transport"} <= server.keys() for server in result["mcp_hub"]["servers"])
    assert hub._conns == {}


def test_hud_theme_config_migrates_legacy_values_and_rejects_unknown_values():
    assert normalize_hud_theme("obsidian_crimson") == "crimson_sovereign"
    assert normalize_hud_theme("stealth_monochrome") == "stealth_obsidian"
    assert normalize_hud_theme("invalid") == "cyber_cobalt"


def test_system_telemetry_contains_live_fields_without_secret_values(monkeypatch):
    from nexus_brain import api_key_pool
    from nexus_overlay.core_integration import OverlayIntegration

    class KeyPool:
        def slot_count(self):
            return 2

        def get_active_key(self):
            return 2, "never-send-this-key"

        def is_slot_model_available(self, slot):
            return slot == 2

    monkeypatch.setattr(api_key_pool, "get_api_key_pool", lambda: KeyPool())
    integration = object.__new__(OverlayIntegration)
    integration._current_state = "thinking"
    integration._live_session = SimpleNamespace(
        connected=True,
        _verifier_task=None,
        _vision_watch_enabled=True,
        _video_session_started_at=None,
    )
    integration._phone_remote = None
    integration._hold_active = False
    integration._ws_server = SimpleNamespace(
        telemetry_snapshot=lambda: {
            "tools_run_count": 3,
            "mcp_calls_count": 1,
            "recent_tools": [{"name": "desktop_automation", "action": "click", "duration_ms": 42, "status": "success", "ts": 1.0}],
            "audio_rms": {"mic": 0.2, "speaker": 0.4},
        }
    )

    result = integration._collect_system_telemetry()

    assert result["type"] == "system_telemetry"
    assert result["brain_state"] == "THINKING"
    assert result["active_engine"] == "gemini-4-live"
    assert result["key_pool"] == {
        "active_slot": 2,
        "total_slots": 2,
        "healthy_slots": 1,
        "slots": [{"slot": 1, "state": "cooldown"}, {"slot": 2, "state": "healthy"}],
    }
    assert result["tools_armed"] == 12
    assert result["tools_run_count"] == 3
    assert result["mcp_calls_count"] == 1
    assert result["runtime"]["eye_enabled"] is True
    assert result["audio_rms"] == {"mic": 0.2, "speaker": 0.4}
    assert "never-send-this-key" not in json.dumps(result)


def test_tool_telemetry_tracks_calls_and_keeps_only_safe_metadata():
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    server = OverlayWebSocketServer()
    server.send_tool_event("mcp_bridge", "running", action="list_catalog")
    server.send_tool_event("mcp_bridge", "success", duration_ms=18.5)

    result = server.telemetry_snapshot()

    assert result["tools_run_count"] == 1
    assert result["mcp_calls_count"] == 1
    assert result["recent_tools"][-1]["name"] == "mcp_bridge"
    assert result["recent_tools"][-1]["action"] == "list_catalog"
    assert result["recent_tools"][-1]["duration_ms"] == 18.5
    assert result["recent_tools"][-1]["status"] == "success"


def test_tool_action_telemetry_redacts_secret_values():
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    server = OverlayWebSocketServer()
    server.send_tool_event("mcp_bridge", "running", action="api_key=SECRET-VALUE")

    assert "SECRET-VALUE" not in json.dumps(server.telemetry_snapshot())


def test_desktop_tool_calls_demote_the_cockpit():
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    server = OverlayWebSocketServer()
    demotions = []
    server._enqueue = lambda payload: True
    server.send_minimize_command = lambda: demotions.append(True) or True

    server.send_tool_event("desktop_automation", "running")
    server.send_tool_event("web_tools", "running", action="browser_ghost")
    server.send_tool_event("custom_ui_tool", "running", is_ui=True)
    server.send_tool_event("mcp_bridge", "running", action="list_catalog")

    assert demotions == [True, True, True]


def test_native_overlay_renders_live_subtitles_and_hides_expired_ones():
    from nexus_ui.overlay_renderer import render_fullscreen_overlay_bgra

    subtitle = {
        "speaker": "nexus",
        "text": "The task is complete.",
        "action_badge": "THINKING",
        "is_final": True,
        "expires_at": time.time() + 2.5,
    }
    live = render_fullscreen_overlay_bgra(640, 360, subtitle=subtitle)
    expired = render_fullscreen_overlay_bgra(
        640,
        360,
        subtitle={**subtitle, "expires_at": time.time() - 1},
    )

    assert len(live) == 640 * 360 * 4
    assert any(live)
    assert not any(expired)


def test_system_telemetry_includes_task_progress_and_realtime_rss(monkeypatch):
    import time as _t
    from nexus_overlay.cockpit_mixin import OverlayCockpitMixin

    class _DummyWS:
        def telemetry_snapshot(self):
            return {"tools_run_count": 2, "mcp_calls_count": 1, "recent_tools": [], "audio_rms": {"mic": 0.1, "speaker": 0.2}}

    class _DummyHost(OverlayCockpitMixin):
        def __init__(self):
            self._ws_server = _DummyWS()
            self._current_state = "thinking"
            self._hold_active = False
            self._live_session = SimpleNamespace(
                _verifier_task=None,
                _last_engine="thinking",
                _video_session_started_at=None,
                _vision_watch_enabled=True,
                _task_progress={"active": True, "phase": "EXECUTING", "step_current": 2, "step_total": 4, "current_tool": "desktop_automation", "label": "DESKTOP_AUTOMATION", "can_abort": True},
            )

    host = _DummyHost()
    t1 = host._collect_system_telemetry()
    assert t1["runtime"]["rss_mb"] > 0
    assert t1["task_progress"]["phase"] == "EXECUTING"
    assert t1["task_progress"]["step_current"] == 2
    assert t1["task_progress"]["can_abort"] is True

    # Expired VERIFIED hold settles back to IDLE
    host._live_session._task_progress = {"active": False, "phase": "VERIFIED", "step_current": 2, "step_total": 2, "current_tool": "", "label": "VERIFIED · 2 STEPS", "can_abort": False, "hold_until": _t.monotonic() - 1.0}
    t2 = host._collect_system_telemetry()
    assert t2["task_progress"]["phase"] == "IDLE"
    assert t2["task_progress"]["label"] == "READY"


def test_auto_stop_without_real_speech_does_not_arm_thinking_watchdog():
    import asyncio
    from unittest.mock import AsyncMock
    from nexus_brain.live_session import GeminiLiveSession

    sess = GeminiLiveSession()
    sess._session = SimpleNamespace(send_realtime_input=AsyncMock())
    sess._activity_active = True
    sess._auto_stop_on_silence = True
    sess._speech_seen = False
    sess._speech_ms = 0
    sess._last_input_transcript = ""
    sess._state = "listening"

    asyncio.run(sess.hold_activity("up"))
    assert sess._state == "idle"
    assert sess._thinking_watchdog_task is None


def test_webview_launcher_opens_frameless_fullscreen_without_white_flash(monkeypatch, tmp_path):
    from nexus_ui import webview_app

    class Event:
        def __iadd__(self, callback):
            return self

    created = {}

    def create_window(*args, **kwargs):
        created.update(kwargs)
        return SimpleNamespace(
            events=SimpleNamespace(shown=Event(), closing=Event(), moved=Event())
        )

    monkeypatch.setattr(
        webview_app,
        "webview",
        SimpleNamespace(create_window=create_window, start=lambda **kwargs: None),
    )
    monkeypatch.setattr(webview_app, "_load_overlay_config", lambda: None)
    monkeypatch.setattr(webview_app, "_bust_stale_webview_cache", lambda *args: False)
    monkeypatch.setenv("NEXUS_OVERLAY_STORAGE_DIR", str(tmp_path))

    assert webview_app.run_webui(dev=True) == 0

    assert created["fullscreen"] is False
    assert created["frameless"] is True
    assert created["width"] >= 640 and created["height"] >= 480
    assert created["background_color"] == "#050a14"


def test_global_window_hotkeys_distinguish_focused_cockpit():
    from nexus_overlay.voice_input import OverlayVoiceMixin

    assert OverlayVoiceMixin._is_nexus_window_title("NEXUS")
    assert OverlayVoiceMixin._is_nexus_window_title("NEXUS AI")
    assert not OverlayVoiceMixin._is_nexus_window_title("Visual Studio Code")


def test_subtitle_preference_suppresses_websocket_and_native_updates(monkeypatch):
    from nexus_overlay.websocket_server import OverlayWebSocketServer
    from nexus_ui import agent_cursor

    class CursorOverlay:
        def __init__(self):
            self.updates = []
            self.cleared = 0

        def set_subtitle(self, *args, **kwargs):
            self.updates.append((args, kwargs))

        def clear_subtitle(self):
            self.cleared += 1

    cursor = CursorOverlay()
    monkeypatch.setattr(agent_cursor, "get_agent_cursor", lambda: cursor)
    server = OverlayWebSocketServer()
    sent = []
    monkeypatch.setattr(server, "_enqueue", lambda payload: sent.append(json.loads(payload)) or True)

    server.set_subtitles_enabled(False)
    server.send_subtitle_update("nexus", "Should stay hidden.")

    assert not sent
    assert not cursor.updates
    assert cursor.cleared == 1
