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


def test_hud_ui_starts_background_loop_for_input_callback(monkeypatch):
    import main as nexus_main

    captured = {}

    class _FakeHud:
        def set_input_callback(self, cb):
            captured["cb"] = cb

        def set_status(self, _s):
            pass

    class _FakeOrch:
        def set_queues(self, _oq, _pq):
            pass

        async def run(self, text: str):
            await asyncio.sleep(0.01)
            captured["ran"] = text
            return {"final_response": "ok"}

    def _fake_run_hud(_hud, headless=False):
        captured["cb"]("hud test message")

    loop = asyncio.new_event_loop()
    with (
        patch("nexus_ui.custom_hud.build_hud", return_value=_FakeHud()),
        patch("nexus_ui.custom_hud.run_hud", side_effect=_fake_run_hud),
    ):
        nexus_main._run_hud_ui(_FakeOrch(), loop)

    assert captured["ran"] == "hud test message"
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


def test_unified_ui_lock_serializes_across_distinct_loops_and_allows_nested():
    from nexus_brain.task_planner import UI_AUTOMATION_LOCK
    from nexus_tools.registry import SHARED_UI_LOCK, ToolRegistry

    reg = ToolRegistry()
    assert UI_AUTOMATION_LOCK is SHARED_UI_LOCK
    assert reg._ui_lock is SHARED_UI_LOCK

    active = 0
    max_concurrent = 0
    errors = []

    def _worker(tag: str) -> None:
        nonlocal active, max_concurrent
        loop = asyncio.new_event_loop()
        try:
            async def _task():
                nonlocal active, max_concurrent
                async with UI_AUTOMATION_LOCK:
                    # Nested acquisition (TaskPlanner -> ToolRegistry) in same task must not deadlock
                    async with reg._ui_lock:
                        active += 1
                        max_concurrent = max(max_concurrent, active)
                        await asyncio.sleep(0.03)
                        active -= 1

            loop.run_until_complete(_task())
        except Exception as exc:
            errors.append((tag, exc))
        finally:
            loop.close()

    t1 = threading.Thread(target=_worker, args=("loop1",))
    t2 = threading.Thread(target=_worker, args=("loop2",))
    t1.start()
    t2.start()
    t1.join(timeout=5.0)
    t2.join(timeout=5.0)

    assert not errors
    assert max_concurrent == 1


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
