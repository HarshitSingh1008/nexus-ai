"""
NEXUS AI v4.0 — Tools Subsystem Package Init
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Exports the tool registry, sandbox, synthesizer, and all 22 core tools.
"""

from nexus_tools.registry import ToolRegistry, get_tool_registry
from nexus_tools.secure_sandbox import sandbox_execute, run_in_subprocess, ast_validate
from nexus_tools.capability_synthesizer import CapabilitySynthesizer, get_capability_synthesizer

__all__ = [
    "ToolRegistry",
    "get_tool_registry",
    "sandbox_execute",
    "run_in_subprocess",
    "ast_validate",
    "CapabilitySynthesizer",
    "get_capability_synthesizer",
]