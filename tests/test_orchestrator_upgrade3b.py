from unittest.mock import AsyncMock

import pytest

from nexus_brain.orchestrator import AgentOrchestrator


@pytest.mark.asyncio
async def test_planner_path_uses_unified_react_loop_without_injected_executor():
    orchestrator = object.__new__(AgentOrchestrator)
    orchestrator._agent_executor_val = None
    expected = {"final_response": "Done.", "intent": "general", "llm_calls": 1}
    orchestrator._run_local_react_path = AsyncMock(return_value=expected)
    tracer = object()

    result = await orchestrator._run_planner_path(
        state={"session_id": "test"},
        request_id="request-test",
        tracer=tracer,
        user_input="Find the latest project status",
    )

    assert result == expected
    orchestrator._run_local_react_path.assert_awaited_once_with(
        {"session_id": "test"},
        "request-test",
        tracer,
        "Find the latest project status",
    )
