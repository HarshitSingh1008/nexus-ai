"""Unit tests for the 6-item integration fix pass."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest


def test_app_tracker_summary_and_ws_get_app_usage(tmp_path, monkeypatch):
    from nexus_brain.app_tracker import AppTracker, get_app_tracker, record_sample
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    db_file = tmp_path / "app_usage.db"
    tracker = AppTracker(db_path=db_file)
    record_sample("Code.exe", seconds=60, db_path=db_file)
    record_sample("chrome.exe", seconds=30, db_path=db_file)

    summary = tracker.summary(days=1)
    assert len(summary) == 2
    assert summary[0]["app"] == "Code.exe"
    assert summary[0]["seconds"] == 60

    assert callable(getattr(get_app_tracker(), "start", None))
    assert callable(getattr(get_app_tracker(), "stop", None))
    assert callable(getattr(get_app_tracker(), "summary", None))

    monkeypatch.setattr("nexus_brain.app_tracker.get_app_tracker", lambda: tracker)
    integ = OverlayIntegration.__new__(OverlayIntegration)
    ws = OverlayWebSocketServer()
    sent = []

    async def _capture(websocket, payload):
        sent.append(payload)

    ws._send_to_client = _capture
    ws.set_control_callback(integ._handle_control)

    asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "get_app_usage"})))
    assert sent[-1]["type"] == "app_usage"
    assert len(sent[-1]["summary"]) == 2
    assert sent[-1]["summary"][0]["app"] == "Code.exe"


def test_get_knowledge_graph_combines_due_buckets(monkeypatch):
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    fake_kg = SimpleNamespace(
        snapshot=lambda limit=40: {
            "entities": [{"id": "n1", "name": "Q4 Launch", "type": "milestone"}],
            "relations": [],
        }
    )
    fake_cos = SimpleNamespace(
        get_due=lambda days_ahead=14: {
            "date": "2026-12-13",
            "overdue": [{"title": "Overdue item", "due": "2026-12-10"}],
            "today": [{"title": "Today item", "due": "2026-12-13"}],
            "upcoming": [{"title": "Upcoming item", "due": "2026-12-15"}],
        }
    )

    monkeypatch.setattr("nexus_memory.knowledge_graph.get_knowledge_graph", lambda: fake_kg)
    monkeypatch.setattr("nexus_brain.chief_of_staff.get_chief_of_staff", lambda: fake_cos)

    integ = OverlayIntegration.__new__(OverlayIntegration)
    ws = OverlayWebSocketServer()
    sent = []

    async def _capture(websocket, payload):
        sent.append(payload)

    ws._send_to_client = _capture
    ws.set_control_callback(integ._handle_control)

    asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "get_knowledge_graph"})))
    kg_evt = sent[-1]
    assert kg_evt["type"] == "knowledge_graph"
    titles = [d["title"] for d in kg_evt["due_items"]]
    assert titles == ["Overdue item", "Today item", "Upcoming item"]


@pytest.mark.asyncio
async def test_extra_cloud_providers_scrub_secrets_and_gate_vision(monkeypatch):
    from nexus_brain.llm_router import LLMRouter

    router = LLMRouter.__new__(LLMRouter)
    router._settings = None
    router._check_and_prepare_cloud_payload = LLMRouter._check_and_prepare_cloud_payload.__get__(router, LLMRouter)

    captured_payloads = []

    class _FakeResp:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "content": [{"type": "text", "text": "ok"}],
                "candidates": [{"content": {"parts": [{"text": "ok"}]}}],
            }

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers=None, json=None, **kwargs):
            captured_payloads.append((url, json))
            return _FakeResp()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")

    with patch("httpx.AsyncClient", _FakeClient):
        secret_msg = [{"role": "user", "content": "My key is sk-proj-1234567890abcdef1234567890abcdef"}]
        res_anth = await router._call_extra_cloud_httpx("anthropic", "claude-3-5-haiku", secret_msg, 0.2, 128)
        res_goog = await router._call_extra_cloud_httpx("google", "gemini-2.5-flash", secret_msg, 0.2, 128)

    assert res_anth.content == "ok"
    assert res_goog.content == "ok"
    assert len(captured_payloads) == 2
    assert "sk-proj-1234567890abcdef" not in json.dumps(captured_payloads[0][1])
    assert "sk-proj-1234567890abcdef" not in json.dumps(captured_payloads[1][1])

    # Vision payload should be blocked before leaving localhost for both anthropic and google
    monkeypatch.setattr(
        "nexus_tools.security_guard.evaluate_vision_privacy",
        lambda *_a, **_kw: SimpleNamespace(allowed=False, reason="cloud vision blocked by policy"),
    )
    vision_msg = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Inspect this"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
            ],
        }
    ]
    with pytest.raises(PermissionError):
        await router._call_extra_cloud_httpx("anthropic", "claude-3-5-haiku", vision_msg, 0.2, 128)
    with pytest.raises(PermissionError):
        await router._call_extra_cloud_httpx("google", "gemini-2.5-flash", vision_msg, 0.2, 128)


def test_stealth_mode_helper_and_ws_toggle(monkeypatch):
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer
    from nexus_ui import webview_app

    # No active window -> graceful False
    monkeypatch.setattr(webview_app, "_ACTIVE_WINDOW", None)
    assert webview_app.set_stealth_mode(True) is False

    # Active window + mocked set_window_stealth -> True
    fake_win = object()
    calls = []
    monkeypatch.setattr(webview_app, "_ACTIVE_WINDOW", fake_win)
    monkeypatch.setattr(webview_app, "_resolve_window_hwnd", lambda win: 12345 if win is fake_win else None)
    monkeypatch.setattr(
        webview_app,
        "set_window_stealth",
        lambda hwnd, enabled: calls.append((hwnd, enabled)) or {"supported": True, "enabled": bool(enabled)},
    )
    assert webview_app.set_stealth_mode(True) is True
    assert calls == [(12345, True)]

    integ = OverlayIntegration.__new__(OverlayIntegration)
    ws = OverlayWebSocketServer()
    sent = []

    async def _capture(websocket, payload):
        sent.append(payload)

    ws._send_to_client = _capture
    ws.set_control_callback(integ._handle_control)

    asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "toggle_stealth", "enabled": False})))
    assert sent[-1]["type"] == "stealth_status"
    assert sent[-1]["enabled"] is False
    assert sent[-1]["applied"] is True


def test_approval_store_update_payload_returns_bool_and_persists(tmp_path):
    from nexus_brain.approval_store import ApprovalStore

    store = ApprovalStore(db_path=str(tmp_path / "approvals.db"))
    act = store.queue_action(
        action_type="shell_command",
        description="Run command",
        payload={"cmd": "echo old"},
        permission_key="shell.echo",
        tier="high",
    )

    assert store.update_payload(act.id, {"cmd": "echo new"}) is True
    assert store.update_payload("nonexistent-id", {"cmd": "x"}) is False
    fetched = store.get_action(act.id)
    assert fetched is not None
    assert fetched.payload == {"cmd": "echo new"}
    store.close()
