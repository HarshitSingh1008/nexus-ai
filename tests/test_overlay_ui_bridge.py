"""Tests for overlay UI, pywebview launch configuration, mic/WS bridge, and packaging."""

import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch



def test_webview_dist_resolution_dev_and_meipass(tmp_path, monkeypatch):
    from nexus_ui import webview_app

    dist_dir = webview_app._get_frontend_dist()
    assert dist_dir.name == "dist"
    assert (dist_dir / "index.html").exists()

    meipass_dist = tmp_path / "frontend" / "dist"
    meipass_dist.mkdir(parents=True)
    (meipass_dist / "index.html").write_text("<html></html>", encoding="utf-8")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert webview_app._get_frontend_dist() == meipass_dist


def test_webview_create_window_disables_clickthrough_and_uses_http_server(tmp_path, monkeypatch):
    from nexus_ui import webview_app

    dist_dir = tmp_path / "frontend" / "dist"
    dist_dir.mkdir(parents=True)
    index_html = dist_dir / "index.html"
    index_html.write_text("<html></html>", encoding="utf-8")

    mock_window = MagicMock()
    mock_window.events = MagicMock()
    mock_window.events.moved = MagicMock()

    mock_webview = MagicMock()
    mock_webview.create_window.return_value = mock_window

    monkeypatch.setattr(webview_app, "webview", mock_webview)
    monkeypatch.setattr(webview_app, "_get_frontend_dist", lambda: dist_dir)
    monkeypatch.setattr(webview_app, "_load_overlay_config", lambda: None)

    rc = webview_app.run_webui(dev=False, debug=False)
    assert rc == 0

    _, kwargs = mock_webview.create_window.call_args
    args, _ = mock_webview.create_window.call_args
    assert not str(args[1]).startswith("file://")
    assert Path(args[1]) == index_html
    assert kwargs["transparent"] is False
    assert kwargs["easy_drag"] is False
    assert kwargs["text_select"] is True
    assert kwargs["background_color"] == webview_app.DEFAULT_BG_COLOR

    _, start_kwargs = mock_webview.start.call_args
    assert start_kwargs["http_server"] is True


def test_ws_server_handles_mic_control_and_terminal_states():
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    server = OverlayWebSocketServer()
    mic_cb = AsyncMock()
    ctrl_cb = AsyncMock()
    voice_cb = AsyncMock(return_value="ok")
    server.set_mic_callback(mic_cb)
    server.set_control_callback(ctrl_cb)
    server.set_voice_input_callback(voice_cb)

    async def exercise():
        ws = MagicMock()
        await server._handle_incoming_message(ws, json.dumps({"type": "mic_toggle"}))
        await server._handle_incoming_message(ws, json.dumps({"type": "stop_speaking"}))
        await server._handle_incoming_message(
            ws, json.dumps({"type": "voice_input", "audio": "AQID", "format": "webm"})
        )

    asyncio.run(exercise())
    mic_cb.assert_awaited_once_with("mic_toggle")
    ctrl_cb.assert_awaited_once_with("stop_speaking")
    voice_cb.assert_awaited_once_with("AQID", "webm")

    # Terminal states ("idle"/"error") must not be swallowed by debounce window
    enqueued = []
    server._enqueue = enqueued.append
    server.send_state("listening")
    server.send_state("idle")
    assert json.loads(enqueued[0]) == {"type": "state", "value": "listening"}
    assert json.loads(enqueued[1]) == {"type": "state", "value": "idle"}


def test_core_integration_tts_hook_and_mic_toggle():
    from nexus_audio import tts_engine as tts_mod
    from nexus_overlay.core_integration import OverlayIntegration

    integration = OverlayIntegration()
    mock_tts = MagicMock()
    mock_tts.is_speaking.return_value = False
    mock_tts.stop = AsyncMock()
    mock_audio_tap = MagicMock()
    integration._audio_tap = mock_audio_tap
    integration._tts_engine = mock_tts
    integration._hook_tts_engine()

    assert tts_mod._tts_audio_tap_callback is not None
    tts_mod._tts_audio_tap_callback(b"\x01\x02\x03\x04")
    mock_audio_tap.push_tts_data.assert_called_once_with(b"\x01\x02\x03\x04")

    # Mic toggle falls back to AudioCapture when wake word is absent
    mock_capture = MagicMock()
    mock_capture.is_capturing.return_value = False
    mock_capture.ensure_started.return_value = True

    with patch("nexus_audio.capture.get_audio_capture", return_value=mock_capture):
        asyncio.run(integration._handle_mic_toggle("mic_toggle"))

    assert integration._current_state == "listening"
    mock_capture.capture_once.assert_called_once()

    # Stop speaking control
    asyncio.run(integration._handle_control("stop_speaking"))
    mock_tts.stop.assert_awaited_once()
    assert integration._current_state == "idle"


def test_audio_tap_accepts_pvrecorder_list_and_capture_uses_16khz():
    from nexus_overlay.audio_tap import AudioTapManager
    from nexus_audio.capture import AudioCapture

    tap = AudioTapManager()
    tap.push_mic_frame([0, 100, -100, 32767])
    assert len(tap._mic_buffer) == 4

    cap = AudioCapture()
    assert cap._config.sample_rate == 16000


def test_main_run_overlay_ui_uses_webview_only_when_frozen(monkeypatch):
    import main as nexus_main

    mock_proc = MagicMock()
    mock_proc.pid = 1234
    mock_proc.wait.return_value = 0

    with patch("subprocess.Popen", return_value=mock_proc) as popen_mock:
        monkeypatch.setattr(sys, "frozen", True, raising=False)
        nexus_main._run_overlay_ui(None, None)
        assert popen_mock.call_args[0][0] == [sys.executable, "--webview-only"]

        monkeypatch.setattr(sys, "frozen", False, raising=False)
        nexus_main._run_overlay_ui(None, None)
        assert popen_mock.call_args[0][0] == [sys.executable, "-m", "nexus_ui.webview_app"]


def test_bridge_sanitize_for_chat_strips_leaks():
    import json
    from nexus_overlay.core_integration import sanitize_for_chat
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    leaky = (
        "<think>internal chain of thought</think>\n"
        "Thought: I should run a tool.\n"
        "Action: web_search\n"
        "Observation: lots of html\n"
        "```tool\n{\"tool\": \"run_system_command\", \"args\": {\"command\": \"dir\"}}\n```\n"
        "<function=file_manager><parameter=action>list</parameter></function>\n"
        '{"tool": "open_application", "args": {"name": "notepad"}}\n'
        "Here is your clean final answer."
    )
    cleaned = sanitize_for_chat(leaky)
    assert cleaned == "Here is your clean final answer."
    assert sanitize_for_chat('{"tool": "file_manager", "args": {}}') == ""

    ws = OverlayWebSocketServer()
    enqueued = []
    ws._enqueue = lambda raw: enqueued.append(json.loads(raw)) or True
    ws.send_message("assistant", leaky)
    assert len(enqueued) == 1
    assert enqueued[0]["text"] == "Here is your clean final answer."


def test_ws_approval_card_roundtrip_edit_and_decision(tmp_path, monkeypatch):
    import asyncio
    import json
    from nexus_brain.approval_store import ApprovalStore, DECISION_ALWAYS_APPROVE, STATUS_APPROVED
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    store = ApprovalStore(db_path=str(tmp_path / "approvals.db"))
    act = store.queue_action(
        action_type="email_draft",
        description="Send email to alice@acme.org",
        payload={"to": "alice@acme.org", "subject": "Draft"},
        permission_key="email.send.alice@acme.org",
        tier="medium",
    )
    monkeypatch.setattr("nexus_brain.approval_store.get_approval_store", lambda: store)

    integ = OverlayIntegration.__new__(OverlayIntegration)
    ws = OverlayWebSocketServer()
    sent_frames = []

    async def _capture_send(websocket, payload):
        sent_frames.append(payload)

    ws._send_to_client = _capture_send
    ws.set_control_callback(integ._handle_control)

    asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "get_approvals"})))
    assert sent_frames[-1]["type"] == "approval_requests"
    assert len(sent_frames[-1]["actions"]) == 1
    assert sent_frames[-1]["actions"][0]["id"] == act.id

    decision_msg = {
        "type": "approval_decision",
        "action_id": act.id,
        "decision": "always_allow",
        "payload": {"to": "alice@acme.org", "subject": "Edited Subject"},
    }
    asyncio.run(ws._handle_incoming_message(None, json.dumps(decision_msg)))
    updated_evt = sent_frames[-1]
    assert updated_evt["type"] == "approval_updated"
    assert updated_evt["action"]["status"] == STATUS_APPROVED
    assert updated_evt["action"]["payload"]["subject"] == "Edited Subject"
    assert store.get_permission("email.send.alice@acme.org").decision == DECISION_ALWAYS_APPROVE
    store.close()


def test_ws_constellation_kg_and_ui_pointer(tmp_path, monkeypatch):
    import asyncio
    import json
    from types import SimpleNamespace
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    ws = OverlayWebSocketServer()
    frames = []
    ws._enqueue = lambda raw: frames.append(json.loads(raw)) or True

    ws.send_context_constellation([{"kind": "memory", "name": "project_notes"}], query="roadmap")
    ws.send_ui_pointer(420, 310, label="Save", duration_ms=3000)
    assert frames[0]["type"] == "context_constellation"
    assert frames[0]["sources"][0]["name"] == "project_notes"
    assert frames[1]["type"] == "ui_pointer"
    assert (frames[1]["x"], frames[1]["y"], frames[1]["label"]) == (420, 310, "Save")

    fake_kg = SimpleNamespace(snapshot=lambda limit=40: {"entities": [{"id": "e1", "type": "project", "name": "Nexus"}], "relations": []})
    fake_cos = SimpleNamespace(get_due=lambda days_ahead=14: {"items": [{"title": "Demo", "due_date": "2026-12-20"}]})
    monkeypatch.setattr("nexus_memory.knowledge_graph.get_knowledge_graph", lambda: fake_kg)
    monkeypatch.setattr("nexus_brain.chief_of_staff.get_chief_of_staff", lambda: fake_cos)

    integ = OverlayIntegration.__new__(OverlayIntegration)
    res = asyncio.run(integ._handle_control("get_knowledge_graph"))
    assert res["type"] == "knowledge_graph"
    assert res["entities"][0]["name"] == "Nexus"
    assert res["due_items"][0]["title"] == "Demo"


def test_stealth_mode_guard_windows_and_non_windows(monkeypatch):
    from types import SimpleNamespace
    from nexus_ui import webview_app

    # Graceful no-op on non-Windows
    monkeypatch.setattr(webview_app.sys, "platform", "linux")
    noop = webview_app.set_window_stealth(12345, True)
    assert noop["supported"] is False
    assert noop["enabled"] is False

    # Windows SetWindowDisplayAffinity call with WDA_EXCLUDEFROMCAPTURE (0x11)
    calls = []

    class _FakeUser32:
        def SetWindowDisplayAffinity(self, hwnd, affinity):
            calls.append((hwnd, affinity))
            return 1

    monkeypatch.setattr(webview_app.sys, "platform", "win32")
    monkeypatch.setattr(webview_app.ctypes, "windll", SimpleNamespace(user32=_FakeUser32()), raising=False)
    win_on = webview_app.set_window_stealth(999, True)
    assert win_on["supported"] is True
    assert win_on["enabled"] is True
    assert calls == [(999, webview_app.WDA_EXCLUDEFROMCAPTURE)]


def test_zero_oauth_gmail_draft_and_web_default(monkeypatch):
    import json
    import main as nexus_main
    from nexus_tools.tools import t15_email_client

    opened_urls = []
    monkeypatch.setattr(t15_email_client.webbrowser, "open", lambda url: opened_urls.append(url) or True)
    out = json.loads(
        t15_email_client.email_client(
            action="gmail_draft",
            to="team@nexuslabs.ai",
            subject="Weekly Update",
            body="All checks green.",
        )
    )
    assert out["success"] is True
    url = out["result"]["compose_url"]
    assert url.startswith("https://mail.google.com/mail/?")
    assert "view=cm" in url
    assert "team%40nexuslabs.ai" in url
    assert opened_urls == [url]

    # main.py defaults --ui-mode to web
    monkeypatch.setattr(sys, "argv", ["main.py"])
    # Verify default arg in parser source without starting full runtime
    import inspect
    assert 'default="web"' in inspect.getsource(nexus_main.main)

