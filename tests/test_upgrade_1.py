"""Unit tests for Upgrade #1 (5 targeted bug fixes)."""

import asyncio
import json
import threading
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest


# ── 1. Headless & HUD Event Loop Hang Fix ────────────────────────────────────


def test_headless_ui_runs_event_loop_and_completes_input(monkeypatch):
    import main as nexus_main

    ran = []

    class _FakeOrch:
        async def run(self, text: str):
            await asyncio.sleep(0.01)
            ran.append(text)
            return {"final_response": f"Reply: {text}"}

    inputs = iter(["hello nexus", "exit"])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))

    loop = asyncio.new_event_loop()
    assert not loop.is_running()
    nexus_main._run_headless_ui(_FakeOrch(), loop)
    assert ran == ["hello nexus"]
    assert not loop.is_running()
    assert loop.is_closed()




# ── 2. Audit Log Schema & Frontend Alignment ─────────────────────────────────


def test_action_audit_schema_matches_frontend_expectations(tmp_path):
    from nexus_tools.security_guard import ActionAuditDB

    db = ActionAuditDB(db_path=tmp_path / "audit.db")
    db.log("registry", "file_manager", {"operation": "exists", "path": "nexus.toml"}, '{"success": true}')
    rows = db.recent(limit=5)
    assert len(rows) == 1
    assert set(rows[0].keys()) == {"ts", "channel", "tool", "args", "result"}
    assert rows[0]["tool"] == "file_manager"


# ── 3. Cross-Process Stealth Mode Toggle ─────────────────────────────────────


def test_cross_process_stealth_broadcast_and_result_roundtrip():
    from nexus_overlay.core_integration import OverlayIntegration
    from nexus_overlay.websocket_server import OverlayWebSocketServer

    ws = OverlayWebSocketServer()
    enqueued = []
    ws._enqueue = lambda raw: enqueued.append(json.loads(raw)) or True

    integ = OverlayIntegration.__new__(OverlayIntegration)
    integ._ws_server = ws

    sent_frames = []

    async def _capture(_ws_conn, payload):
        sent_frames.append(payload)

    ws._send_to_client = _capture
    ws.set_control_callback(integ._handle_control)

    asyncio.run(ws._handle_incoming_message(None, json.dumps({"type": "toggle_stealth", "enabled": True})))
    assert any(f.get("type") == "set_stealth" and f.get("enabled") is True for f in enqueued)
    assert sent_frames[-1]["type"] == "stealth_status"
    assert sent_frames[-1]["broadcast"] is True

    asyncio.run(
        ws._handle_incoming_message(
            None,
            json.dumps({"type": "stealth_result", "supported": True, "enabled": True}),
        )
    )
    assert sent_frames[-1] == {
        "type": "stealth_status",
        "supported": True,
        "enabled": True,
        "applied": True,
        "reason": None,
    }


# ── 4. Unified Cross-Thread/Cross-Loop UI Serialization Lock ─────────────────




# ── 5. Honor nexus.toml routing_policy & fallback_order + Repo Cleanup ──────


@pytest.mark.asyncio
async def test_llm_router_honors_runtime_spec_routing_policy_and_fallback_order(monkeypatch):
    from nexus_brain.llm_router import LLMResponse, LLMRouter
    from nexus_config.runtime_spec import NexusRuntimeSpec

    # Case A: local_only blocks cloud even if _is_online_fast is True
    local_spec = NexusRuntimeSpec.model_validate(
        {
            "intelligence": {
                "routing_policy": "local_only",
                "fallback_order": ["llamacpp", "ollama", "groq"],
            }
        }
    )
    router = LLMRouter()
    monkeypatch.setattr("nexus_config.runtime_spec.load_runtime_spec", lambda *a, **k: local_spec)
    with (
        patch.object(router, "_is_online_fast", return_value=True),
        patch.object(router, "_call_groq", AsyncMock(side_effect=AssertionError("should not call groq"))),
        patch.object(
            router,
            "_call_ollama",
            AsyncMock(return_value=LLMResponse(content="local ok", provider="ollama", model="m")),
        ),
    ):
        assert all(not router._is_groq_model(m) for m in router._get_model_order("planner"))
        res = await router.generate([{"role": "user", "content": "hi"}], role="planner")
        assert res.success is True
        assert res.provider == "ollama"

    # Case B: fallback_order governs extra cloud providers (nvidia_nim before openrouter)
    cloud_order_spec = NexusRuntimeSpec.model_validate(
        {
            "intelligence": {
                "routing_policy": "cloud_first",
                "fallback_order": ["nvidia_nim", "openrouter", "ollama"],
            }
        }
    )
    monkeypatch.setattr("nexus_config.runtime_spec.load_runtime_spec", lambda *a, **k: cloud_order_spec)
    monkeypatch.setenv("NVIDIA_API_KEY", "nv-test")
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-test")
    tried = []

    async def _fake_extra(prov, mdl, *_a):
        tried.append(prov)
        return LLMResponse(content="nv ok", provider=prov, model=mdl)

    with patch.object(router, "_call_extra_cloud_httpx", side_effect=_fake_extra):
        extra = await router._try_extra_cloud_fallback([{"role": "user", "content": "test"}], 0.1, 100)
        assert extra is not None
        assert tried == ["nvidia"]


def test_stale_part2_deleted_and_gitignored():
    root = Path(__file__).resolve().parent.parent
    assert not (root / "nexus-ai-part2.md").exists()
    gi = (root / ".gitignore").read_text(encoding="utf-8")
    assert "nexus-ai-part*.md" in gi
    assert "part*_test_output.txt" in gi
