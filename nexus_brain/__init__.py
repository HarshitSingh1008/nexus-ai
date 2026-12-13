"""NEXUS AI v4.0 — Brain package public exports."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

__all__ = [
    "AgentOrchestrator",
    "DAGNode",
    "EventBus",
    "EventType",
    "LLMRouter",
    "MiddlewarePipeline",
    "NexusState",
    "RetryMiddleware",
    "SkillEngine",
    "SkillExecutionResult",
    "SkillSpec",
    "SkillStepSpec",
    "TaskPlanner",
    "UIState",
    "UI_AUTOMATION_LOCK",
    "get_event_bus",
    "get_llm_router",
    "get_orchestrator",
    "get_registered_singleton",
    "get_singleton",
    "get_skill_engine",
    "get_task_planner",
    "make_initial_state",
    "parse_skill_md",
    "render_skill_md",
]

_EXPORT_MAP = {
    "AgentOrchestrator": ("nexus_brain.orchestrator", "AgentOrchestrator"),
    "get_orchestrator": ("nexus_brain.orchestrator", "get_orchestrator"),
    "DAGNode": ("nexus_brain.agent_state", "DAGNode"),
    "NexusState": ("nexus_brain.agent_state", "NexusState"),
    "make_initial_state": ("nexus_brain.agent_state", "make_initial_state"),
    "EventBus": ("nexus_brain.events", "EventBus"),
    "EventType": ("nexus_brain.events", "EventType"),
    "UIState": ("nexus_brain.events", "UIState"),
    "get_event_bus": ("nexus_brain.events", "get_event_bus"),
    "LLMRouter": ("nexus_brain.llm_router", "LLMRouter"),
    "get_llm_router": ("nexus_brain.llm_router", "get_llm_router"),
    "MiddlewarePipeline": ("nexus_brain.middleware", "MiddlewarePipeline"),
    "RetryMiddleware": ("nexus_brain.middleware", "RetryMiddleware"),
    "TaskPlanner": ("nexus_brain.task_planner", "TaskPlanner"),
    "UI_AUTOMATION_LOCK": ("nexus_brain.task_planner", "UI_AUTOMATION_LOCK"),
    "get_task_planner": ("nexus_brain.task_planner", "get_task_planner"),
    "get_registered_singleton": ("nexus_brain.testable_singleton", "get_registered_singleton"),
    "get_singleton": ("nexus_brain.testable_singleton", "get_singleton"),
    "SkillEngine": ("nexus_brain.skill_engine", "SkillEngine"),
    "SkillExecutionResult": ("nexus_brain.skill_engine", "SkillExecutionResult"),
    "SkillSpec": ("nexus_brain.skill_engine", "SkillSpec"),
    "SkillStepSpec": ("nexus_brain.skill_engine", "SkillStepSpec"),
    "get_skill_engine": ("nexus_brain.skill_engine", "get_skill_engine"),
    "parse_skill_md": ("nexus_brain.skill_engine", "parse_skill_md"),
    "render_skill_md": ("nexus_brain.skill_engine", "render_skill_md"),
}

if TYPE_CHECKING:
    from nexus_brain.agent_state import DAGNode, NexusState, make_initial_state
    from nexus_brain.events import EventBus, EventType, UIState, get_event_bus
    from nexus_brain.llm_router import LLMRouter, get_llm_router
    from nexus_brain.middleware import MiddlewarePipeline, RetryMiddleware
    from nexus_brain.orchestrator import AgentOrchestrator, get_orchestrator
    from nexus_brain.skill_engine import (
        SkillEngine,
        SkillExecutionResult,
        SkillSpec,
        SkillStepSpec,
        get_skill_engine,
        parse_skill_md,
        render_skill_md,
    )
    from nexus_brain.task_planner import TaskPlanner, UI_AUTOMATION_LOCK, get_task_planner
    from nexus_brain.testable_singleton import get_registered_singleton, get_singleton


def __getattr__(name: str) -> Any:
    target = _EXPORT_MAP.get(name)
    if target is None:
        raise AttributeError(f"module 'nexus_brain' has no attribute {name!r}")
    module_name, attr_name = target
    import importlib

    module = importlib.import_module(module_name)
    value = getattr(module, attr_name)
    globals()[name] = value
    return value
