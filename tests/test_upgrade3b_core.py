import asyncio
from concurrent.futures import ThreadPoolExecutor
import json

from nexus_tools.registry import CANONICAL_LLM_TOOLS, ToolRegistry


def test_registry_exposes_exactly_twelve_canonical_tools_to_llms():
    registry = ToolRegistry()
    registry.load_builtin_tools()

    exposed = registry.list_llm_tool_names()
    assert len(exposed) == 12
    assert set(exposed) == set(CANONICAL_LLM_TOOLS)
    assert "web_search" not in exposed
    assert "email_client" not in exposed


def test_builtin_tools_load_once_under_concurrent_startup_calls():
    registry = ToolRegistry()
    with ThreadPoolExecutor(max_workers=4) as pool:
        counts = list(pool.map(lambda _index: registry.load_builtin_tools(), range(4)))

    assert len(set(counts)) == 1
    assert len(registry.list_tools("builtin")) == counts[0]


def test_registry_returns_structured_parameter_and_action_errors():
    registry = ToolRegistry()
    registry.load_builtin_tools()

    missing = json.loads(asyncio.run(registry.execute("file_manager", {"operation": "read"})))
    assert missing["success"] is False
    assert "path" in missing["missing_required"]
    assert "expected_parameters" in missing

    invalid_action = json.loads(
        asyncio.run(
            registry.execute(
                "web_tools",
                {"action": "search_the_web", "unrecognized": True},
            )
        )
    )
    assert invalid_action["success"] is False
    assert "action" in invalid_action["expected_parameters"]
    assert "valid_actions" in invalid_action
    assert invalid_action["unexpected_parameters"] == ["unrecognized"]


def test_web_tools_fetch_blocks_private_hosts_before_request():
    registry = ToolRegistry()
    registry.load_builtin_tools()

    result = json.loads(
        asyncio.run(
            registry.execute(
                "web_tools",
                {"action": "fetch", "url": "http://127.0.0.1:8787"},
            )
        )
    )
    assert result["success"] is False
    assert "blocked" in result["error"].lower()


def test_fallback_transcript_filter_rejects_whisper_noise():
    from nexus_overlay.core_integration import OverlayIntegration

    assert OverlayIntegration._filter_fallback_transcript(".") == ""
