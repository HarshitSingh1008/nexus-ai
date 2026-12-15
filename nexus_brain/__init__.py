"""NEXUS AI v4.0 - Brain package public exports."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

__all__ = [
    "AgentOrchestrator",
    "EventBus",
    "EventType",
    "LLMRouter",
    "NexusState",
    "UIState",
    "get_event_bus",
    "get_llm_router",
    "get_orchestrator",
    "create_initial_state",
]

_EXPORT_MAP = {
    "AgentOrchestrator": ("nexus_brain.orchestrator", "AgentOrchestrator"),
    "get_orchestrator": ("nexus_brain.orchestrator", "get_orchestrator"),
    "NexusState": ("nexus_brain.orchestrator", "NexusState"),
    "create_initial_state": ("nexus_brain.orchestrator", "create_initial_state"),
    "EventBus": ("nexus_brain.events", "EventBus"),
    "EventType": ("nexus_brain.events", "EventType"),
    "UIState": ("nexus_brain.events", "UIState"),
    "get_event_bus": ("nexus_brain.events", "get_event_bus"),
    "LLMRouter": ("nexus_brain.llm_router", "LLMRouter"),
    "get_llm_router": ("nexus_brain.llm_router", "get_llm_router"),
}

if TYPE_CHECKING:
    from nexus_brain.events import EventBus, EventType, UIState, get_event_bus
    from nexus_brain.llm_router import LLMRouter, get_llm_router
    from nexus_brain.orchestrator import AgentOrchestrator, NexusState, create_initial_state, get_orchestrator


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
