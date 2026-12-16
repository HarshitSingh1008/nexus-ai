"""Upgrade #7 verification tests: Hydra lanes, SuperhumanController, ObservationDiffer, ComputerUseFallback, ScreenCanvas, Proactive Video & LiveSandbox."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest


# ── 1. HydraRouter Role-Aware Routing, Multi-Key Rotation, Cooldowns, stream_lines ──


def test_hydra_role_routing_and_safety_net_last(monkeypatch):
    from nexus_brain.llm_router import HydraRouter

    monkeypatch.setenv("NVIDIA_API_KEY", "nv-test")
    monkeypatch.setenv("GEMINI_API_KEY", "g1,g2")
    monkeypatch.setenv("ZAI_API_KEY", "zai-test")
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "cf-tok")
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "cf-acc")
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-test")

    router = HydraRouter()
    short_msgs = [{"role": "user", "content": "click ok"}]

    planner_slots = [s.provider for s, *_ in router._select_hydra_candidates("planner", short_msgs)]
    assert planner_slots[0] == "nvidia"
    assert "google" in planner_slots
    assert "zai" in planner_slots
    assert planner_slots[-1] in ("openrouter", "kilo")
    assert planner_slots.index("openrouter") > planner_slots.index("zai")

    exec_slots = [s.provider for s, *_ in router._select_hydra_candidates("executor", short_msgs)]
    assert exec_slots[0] == "groq"
    assert "cloudflare" in exec_slots
    assert exec_slots[-1] in ("openrouter", "kilo")
    assert exec_slots.index("openrouter") > exec_slots.index("cloudflare")

    # Large payload (>5K tokens) must bypass Groq's 5K cap
    big_msgs = [{"role": "user", "content": "x" * 30_000}]
    big_exec = [s.provider for s, *_ in router._select_hydra_candidates("executor", big_msgs)]
    assert "groq" not in big_exec
    assert big_exec[-1] in ("openrouter", "kilo")
    assert "openrouter" in big_exec

    vision_msgs = [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,AA=="}}]}]
    vision_models = [s.model for s, *_ in router._select_hydra_candidates("vision", vision_msgs)]
    assert any(m.startswith("gemini-") for m in vision_models)
    assert "nvidia/nemotron-3.5-super-vl-120b-a12b" in vision_models
    assert "glm-4.6v-flash" in vision_models
    assert vision_models[-1] == "openrouter/free"


def test_hydra_multi_key_rotation_and_cooldowns(monkeypatch):
    from nexus_brain.llm_router import HydraRouter

    monkeypatch.setenv("GEMINI_API_KEY", "gem-key-0,gem-key-1")
    monkeypatch.setenv("SAMBANOVA_API_KEY", "samba-test")

    router = HydraRouter()
    msgs = [{"role": "user", "content": "hi"}]
    cands = router._select_hydra_candidates("vision", msgs)
    gem_cands = [(cd, ak) for s, cd, ak, _ in cands if s.name == "gemini_3_8_flash"]
    assert len(gem_cands) == 2
    assert gem_cands[0][1] == "gem-key-0"
    assert gem_cands[1][1] == "gem-key-1"

    # 429 on key 0 cools down only key 0, leaving key 1 active
    router._apply_hydra_cooldown(gem_cands[0][0], 429, {"retry-after": "30"}, "rate limit")
    cands_after = router._select_hydra_candidates("vision", msgs)
    gem_after = [ak for s, _, ak, _ in cands_after if s.name == "gemini_3_8_flash"]
    assert gem_after == ["gem-key-1"]

    # 402 on SambaNova triggers 6h cooldown
    router._apply_hydra_cooldown("sambanova_gpt_oss_120b", 402, {}, "billing required")
    assert router._slot_cooldowns["sambanova_gpt_oss_120b"] > 0


@pytest.mark.asyncio
async def test_hydra_stream_lines_yields_line1_before_eof(monkeypatch):
    from nexus_brain.llm_router import HydraRouter

    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    router = HydraRouter()

    class _FakeStreamResp:
        status_code = 200
        headers = {}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_a):
            return False

        async def aiter_lines(self):
            yield 'data: {"choices":[{"delta":{"content":"{\\"tool\\":\\"file_manager\\"}\\n"}}]}'
            yield 'data: {"choices":[{"delta":{"content":"{\\"tool\\":\\"run_system_command\\"}\\n"}}]}'
            yield "data: [DONE]"

    monkeypatch.setattr(router._hydra_client, "stream", lambda *a, **kw: _FakeStreamResp())

    lines = []
    async for ln in router.stream_lines([{"role": "user", "content": "go"}], role="executor"):
        lines.append(ln)
    assert len(lines) == 2
    assert json.loads(lines[0])["tool"] == "file_manager"


# ── 2. SuperhumanController ───────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_superhuman_controller_feasibility_plan_stream_and_decide(tmp_path: Path):
    from nexus_brain.superhuman_controller import Milestone, SuperhumanController

    missing = tmp_path / "does_not_exist.txt"
    ctrl = SuperhumanController()
    ok, reason, _ = await ctrl.check_feasibility("Edit file", metadata={"required_paths": [str(missing)]})
    assert ok is False
    assert "missing" in reason.lower()

    fake_router = SimpleNamespace()
    fake_router.hydra_generate = AsyncMock(
        side_effect=[
            SimpleNamespace(
                success=True,
                content=json.dumps([{"id": "m1", "goal": "List files", "resource_type": "headless", "preferred_tier": 0, "done_when": "listed"}]),
                error=None,
            ),
            SimpleNamespace(success=True, content='{"yes": true, "reason": "done"}', error=None),
        ]
    )

    async def _fake_stream_lines(*_a, **_kw):
        yield json.dumps({"tier": 0, "tool": "file_manager", "args": {"operation": "list", "path": str(tmp_path)}})
        yield json.dumps({"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path)}})

    fake_router.stream_lines = _fake_stream_lines

    dispatched_order = []

    class _FakeRegistry:
        async def execute(self, tool_name, args, is_ui=False):
            dispatched_order.append((tool_name, args.get("operation")))
            if args.get("operation") == "exists":
                return json.dumps({"success": True, "verified": False, "error": "stop_now"})
            return json.dumps({"success": True, "verified": True})

    fake_mem = SimpleNamespace(record_task_step=MagicMock())
    ctrl2 = SuperhumanController(llm_router=fake_router, tool_registry=_FakeRegistry(), memory_store=fake_mem)

    milestones = await ctrl2.plan_milestones("Check tmp dir", task_id="t-1")
    assert len(milestones) == 1
    assert fake_mem.record_task_step.called

    exec_res = await ctrl2.execute_milestone(Milestone(id="m1", goal="List", resource_type="headless"), task_id="t-1")
    assert exec_res["success"] is False
    assert exec_res["actions_dispatched"] == 2
    assert exec_res["stopped_reason"] == "stop_now"
    assert dispatched_order == [("file_manager", "list"), ("file_manager", "exists")]

    yes, why = await ctrl2.decide_bool("Is it done?", evidence="ok")
    assert yes is True
    assert why == "done"


# ── 3. ObservationDiffer ──────────────────────────────────────────────────────


def test_observation_differ_compresses_state():
    from nexus_tools.observation_diff import ObservationDiffer

    differ = ObservationDiffer()
    step1 = differ.diff("task-a", [{"id": "b1", "role": "Button", "name": "Save"}, {"id": "t1", "role": "Edit", "value": "abc"}])
    assert step1["mode"] == "initial"
    assert step1["count"] == 2

    step2 = differ.diff("task-a", [{"id": "b1", "role": "Button", "name": "Save"}, {"id": "t1", "role": "Edit", "value": "xyz"}, {"id": "b2", "role": "Button", "name": "Close"}])
    assert step2["mode"] == "diff"
    assert len(step2["+added"]) == 1 and step2["+added"][0]["key"] == "b2"
    assert step2["-removed"] == []
    assert len(step2["~changed"]) == 1 and step2["~changed"][0]["delta"]["value"] == "xyz"


# ── 4. ComputerUseFallback ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_computer_use_denormalize_and_safety_approval(tmp_path: Path):
    from nexus_brain.approval_store import ApprovalStore
    from nexus_brain.computer_use import ComputerUseFallback, denormalize_coords

    assert denormalize_coords(500, 250, 1920, 1080) == (960, 270)
    assert denormalize_coords(1200, -10, 1000, 800) == (999, 0)

    store = ApprovalStore(db_path=str(tmp_path / "approvals.db"))
    cu = ComputerUseFallback(approval_store=store)
    blocked = cu.handle_safety_decision("click", {"x": 500, "y": 500}, {"decision": "require_confirmation", "explanation": "Confirm purchase"})
    assert blocked is not None
    assert blocked["requires_approval"] is True
    assert blocked["approval_id"]

    # Fallback to Hydra vision when native ComputerUse is unavailable
    fake_router = SimpleNamespace(hydra_generate=AsyncMock(return_value=SimpleNamespace(success=True, content='{"action":"click","x":100,"y":200}', error=None)))
    cu_fb = ComputerUseFallback(llm_router=fake_router, approval_store=store)
    cu_fb.supports_native_computer_use = lambda: False  # type: ignore[method-assign]
    res = await cu_fb.propose_action("Click submit")
    assert res["success"] is True
    assert res["backend"] == "hydra_vision_som"


# ── 5. Canvas Overlay & desktop_automation Canvas Actions ─────────────────────


def test_canvas_overlay_and_desktop_automation_actions(monkeypatch):
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_ui.canvas_overlay import CanvasOverlayController

    sent = []
    fake_ws = SimpleNamespace(send_json=lambda payload: sent.append(payload))
    ctrl = CanvasOverlayController(ws_server=fake_ws)
    monkeypatch.setattr("nexus_ui.canvas_overlay.get_canvas_overlay", lambda: ctrl)

    r1 = json.loads(desktop_automation("canvas_mode", mode="interactive", preset="tictactoe"))
    assert r1["success"] is True
    assert sent[-1] == {"type": "canvas_mode", "mode": "interactive", "preset": "tictactoe"}

    r2 = json.loads(desktop_automation("canvas_annotate", shapes=[{"kind": "circle", "x": 100, "y": 100, "r": 30}]))
    assert r2["success"] is True
    assert sent[-1]["type"] == "canvas_draw"

    r3 = json.loads(desktop_automation("canvas_clear"))
    assert r3["success"] is True
    assert sent[-1] == {"type": "canvas_clear"}


# ── 6. Proactive Video Config & LiveSandbox ───────────────────────────────────


def test_live_proactive_video_and_sandbox(tmp_path: Path, monkeypatch):
    from nexus_brain.live_session import LiveRuntimeConfig, build_live_connect_config
    from nexus_tools.live_sandbox import LiveSandbox

    cfg = LiveRuntimeConfig(vision_enabled=True, proactive_video_enabled=True)
    live_cfg = build_live_connect_config(cfg, vision_watch_enabled=True)
    pro = getattr(live_cfg, "proactivity", None)
    if pro is not None:
        assert getattr(pro, "proactive_audio", True) is True
        if hasattr(pro, "proactive_video"):
            assert pro.proactive_video is True

    monkeypatch.setattr("nexus_tools.live_sandbox.APP_ROOT", tmp_path)
    sb = LiveSandbox()
    info = sb.start("demo3d")
    try:
        assert info["success"] is True
        with urllib.request.urlopen(info["url"], timeout=2) as resp:
            html = resp.read().decode("utf-8")
            assert "EventSource('/events')" in html
        assert sb.notify_reload(info["index_path"]) is True
    finally:
        sb.stop()
