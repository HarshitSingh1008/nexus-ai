"""Stage 1 Verification Gate: security hygiene, bloat quarantine, and core bug fixes."""

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

ROOT = Path(__file__).resolve().parent.parent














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


