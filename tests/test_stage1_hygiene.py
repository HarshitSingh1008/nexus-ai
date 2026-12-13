"""Stage 1 Verification Gate: security hygiene, bloat quarantine, and core bug fixes."""

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_cloud_saas_quarantined_and_decoupled():
    """Desktop root must not ship cloud SaaS dirs or import billing/FastAPI/Stripe."""
    for removed in ("nexus_cloud_backend", "nexus_enterprise", "nexus_billing"):
        assert not (ROOT / removed).exists(), f"{removed} should be quarantined in extras/cloud_saas/"
        assert (ROOT / "extras" / "cloud_saas" / removed).exists()

    main_src = (ROOT / "main.py").read_text(encoding="utf-8")
    for forbidden in ("nexus_billing", "nexus_enterprise", "nexus_cloud_backend"):
        assert forbidden not in main_src

    spec_src = (ROOT / "NexusAI.spec").read_text(encoding="utf-8")
    for excluded in ("psycopg2", "fastapi", "stripe", "sqlalchemy"):
        assert excluded in spec_src


def test_no_hardcoded_signing_keys_and_fail_closed_cloud_security(monkeypatch):
    """CloudSettings must have no hardcoded private key default and auth/paddle/license fail closed."""
    config_src = (
        ROOT / "extras" / "cloud_saas" / "nexus_cloud_backend" / "core" / "config.py"
    ).read_text(encoding="utf-8")
    assert "erIcYiiBD9v3bxFjvLgf+q94kfmqYBbwRBg0H2ouoQA=" not in config_src

    paddle_src = (
        ROOT / "extras" / "cloud_saas" / "nexus_cloud_backend" / "billing" / "paddle_webhooks.py"
    ).read_text(encoding="utf-8")
    assert "STRIPE_WEBHOOK_SECRET" not in paddle_src
    assert "PADDLE_WEBHOOK_SECRET" in paddle_src

    cloud_root = str(ROOT / "extras" / "cloud_saas")
    if cloud_root not in sys.path:
        sys.path.insert(0, cloud_root)

    from pydantic import ValidationError
    from nexus_cloud_backend.core.config import CloudSettings, get_settings

    monkeypatch.delenv("LICENSE_SIGNING_PRIVATE_KEY", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    get_settings.cache_clear()
    with pytest.raises(ValidationError):
        CloudSettings(_env_file=None)


def test_ui_automation_lock_serializes_concurrent_dag_nodes(mock_settings):
    """Concurrent DAG nodes marked is_ui_operation=True must strictly serialize via UI_AUTOMATION_LOCK."""
    from nexus_brain.agent_state import DAGNode
    from nexus_brain.task_planner import DAGPlan, TaskPlanner, UI_AUTOMATION_LOCK

    planner = TaskPlanner()
    active_ui = 0
    max_concurrent_ui = 0
    events = []

    async def fake_executor(tool_name, tool_input, is_ui):
        nonlocal active_ui, max_concurrent_ui
        if is_ui:
            assert UI_AUTOMATION_LOCK.locked(), "UI_AUTOMATION_LOCK must be held during UI tool call"
            active_ui += 1
            max_concurrent_ui = max(max_concurrent_ui, active_ui)
            events.append(f"start:{tool_name}")
            await asyncio.sleep(0.03)
            events.append(f"end:{tool_name}")
            active_ui -= 1
        else:
            await asyncio.sleep(0.01)
        return json.dumps({"success": True, "result": tool_name})

    plan = DAGPlan(
        description="Concurrent UI test",
        nodes=[
            DAGNode(
                id="n0", description="UI 1", tool="ui_click", tool_input={},
                dependencies=[], status="pending", result=None, error=None,
                is_ui_operation=True, can_fail_safely=False, estimated_duration_ms=50,
            ),
            DAGNode(
                id="n1", description="UI 2", tool="ui_type", tool_input={},
                dependencies=[], status="pending", result=None, error=None,
                is_ui_operation=True, can_fail_safely=False, estimated_duration_ms=50,
            ),
            DAGNode(
                id="n2", description="BG 1", tool="cpu_task", tool_input={},
                dependencies=[], status="pending", result=None, error=None,
                is_ui_operation=False, can_fail_safely=False, estimated_duration_ms=20,
            ),
        ],
        critical_path=["n0"],
        estimated_duration_ms=100,
        parallel_branches=3,
        can_parallelize=True,
    )

    result = asyncio.run(planner.execute(plan, fake_executor))
    assert result.success is True
    assert max_concurrent_ui == 1
    assert len(events) == 4
    assert events[0].startswith("start:") and events[1].startswith("end:")
    assert events[2].startswith("start:") and events[3].startswith("end:")


def test_task_planner_plan_preserves_is_ui_operation(mock_settings):
    """TaskPlanner.plan() must preserve is_ui_operation from LLM DAG JSON."""
    from nexus_brain.task_planner import TaskPlanner

    planner = TaskPlanner()
    fake_json = json.dumps({
        "task_description": "Click and verify",
        "nodes": [
            {
                "id": "n0",
                "description": "Click button",
                "tool": "desktop_automation",
                "tool_input": {"action": "click", "x": 10, "y": 20},
                "dependencies": [],
                "is_ui_operation": True,
                "can_fail_safely": False,
                "estimated_duration_ms": 500,
            },
            {
                "id": "n1",
                "description": "Read file",
                "tool": "file_manager",
                "tool_input": {"operation": "read", "path": "a.txt"},
                "dependencies": ["n0"],
                "is_ui_operation": False,
                "can_fail_safely": True,
                "estimated_duration_ms": 200,
            },
        ],
    })
    mock_router = MagicMock()
    mock_router.generate = AsyncMock(return_value=SimpleNamespace(success=True, content=fake_json))

    with patch("nexus_brain.llm_router.get_llm_router", return_value=mock_router):
        plan = asyncio.run(planner.plan("Click button then read file", "tools"))

    assert plan.nodes[0]["is_ui_operation"] is True
    assert plan.nodes[1]["is_ui_operation"] is False


def test_retry_middleware_executes_exponential_backoff_retries():
    """RetryMiddleware must re-execute failing handlers with exponential backoff."""
    from nexus_brain.middleware import MiddlewarePipeline, RetryMiddleware

    attempts = 0
    sleep_calls = []

    async def flaky_handler(req):
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise ValueError(f"transient failure #{attempts}")
        return {"ok": True, "attempts": attempts, "req": req}

    async def fake_sleep(delay):
        sleep_calls.append(delay)

    pipeline = MiddlewarePipeline()
    pipeline.add_middleware(RetryMiddleware(max_retries=3, base_delay=0.1, max_delay=1.0, retry_exceptions=(ValueError,)))

    with patch("nexus_brain.middleware.asyncio.sleep", side_effect=fake_sleep):
        res = asyncio.run(pipeline.execute("hello", flaky_handler))

    assert res == {"ok": True, "attempts": 3, "req": "hello"}
    assert attempts == 3
    assert sleep_calls == [0.1, 0.2]


def test_retry_middleware_stops_at_max_retries_and_skips_non_retryable():
    """Non-retryable exceptions must not retry, and retries must stop after max_retries."""
    from nexus_brain.middleware import MiddlewarePipeline, RetryMiddleware

    attempts = 0

    async def always_fail(_req):
        nonlocal attempts
        attempts += 1
        raise ValueError("permanent")

    pipeline = MiddlewarePipeline()
    pipeline.add_middleware(RetryMiddleware(max_retries=2, base_delay=0.0, retry_exceptions=(ValueError,)))
    res = asyncio.run(pipeline.execute("x", always_fail))
    assert attempts == 3  # initial + 2 retries
    assert "error" in res

    non_retry_attempts = 0

    async def key_fail(_req):
        nonlocal non_retry_attempts
        non_retry_attempts += 1
        raise KeyError("nope")

    pipeline2 = MiddlewarePipeline()
    pipeline2.add_middleware(RetryMiddleware(max_retries=3, base_delay=0.0, retry_exceptions=(ValueError,)))
    res2 = asyncio.run(pipeline2.execute("x", key_fail))
    assert non_retry_attempts == 1
    assert "error" in res2


def test_testable_singleton_no_shadowing():
    """get_singleton(cls) and get_registered_singleton(name) must both function cleanly."""
    from nexus_brain.testable_singleton import (
        clear_singletons,
        get_registered_singleton,
        get_singleton,
        register_singleton,
        singleton,
    )

    @singleton
    class DemoSvc:
        def __init__(self):
            self.val = 42

    clear_singletons()
    svc = get_singleton(DemoSvc)
    assert svc.val == 42
    assert get_singleton(DemoSvc) is svc

    register_singleton("demo_svc", svc)
    assert get_registered_singleton("demo_svc") is svc
    clear_singletons()
    assert get_registered_singleton("demo_svc") is None


def test_selftest_unsubscribes_event_bus_handlers():
    """SelftestRunner.test_leak_prevention must not leave leaked EventBus subscribers."""
    from nexus.selftest import SelftestRunner
    from nexus_brain.events import EventType, get_event_bus

    bus = get_event_bus()
    before = len(bus._subscribers.get(EventType.ASSISTANT_TEXT_FINAL, []))

    runner = SelftestRunner()
    fake_orch = MagicMock()
    fake_orch.set_queues = MagicMock()
    fake_orch.run = AsyncMock(return_value={"final_response": "All good."})

    with patch("nexus_brain.orchestrator.get_orchestrator", return_value=fake_orch), \
         patch("asyncio.sleep", new=AsyncMock()):
        res = runner.test_leak_prevention()

    assert res.passed is True
    after = len(bus._subscribers.get(EventType.ASSISTANT_TEXT_FINAL, []))
    assert after == before


def test_canonical_document_builder_and_no_duplicate_tools(tmp_path):
    """Merged t08_document_builder handles markdown + pptx slide_data with zero duplicates."""
    from nexus_tools.registry import ToolRegistry
    from nexus_tools.tools.t08_document_builder import document_builder

    assert not (ROOT / "nexus_tools" / "tools" / "t25_document_builder.py").exists()

    reg = ToolRegistry()
    reg.load_builtin_tools()
    tools = reg.list_tools()
    assert len(tools) == len(set(tools))
    assert "document_builder" in tools
    assert "presentation_builder" not in tools

    md_path = tmp_path / "note.md"
    md_res = json.loads(
        document_builder(
            format="markdown",
            title="Test",
            content=[{"type": "paragraph", "text": "Hello"}],
            output_path=str(md_path),
        )
    )
    assert md_res["success"] is True and md_path.exists()

    pptx_path = tmp_path / "deck.pptx"
    pptx_res = json.loads(
        document_builder(
            format="pptx",
            title="Deck",
            slide_data=[{"title": "Intro", "content": "Bullet 1\nBullet 2"}],
            filepath=str(pptx_path),
        )
    )
    assert pptx_res["success"] is True and pptx_path.exists()


def test_nexus_brain_package_exports():
    """nexus_brain.__init__ exposes clean public symbols without circular imports."""
    import nexus_brain

    assert "get_orchestrator" in nexus_brain.__all__
    assert nexus_brain.UI_AUTOMATION_LOCK is not None
    assert nexus_brain.RetryMiddleware is not None
