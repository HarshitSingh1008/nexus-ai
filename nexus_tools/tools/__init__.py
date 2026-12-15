"""
NEXUS AI - Canonical Tool Package

Only the 12 canonical built-in tools are registered at boot. Internal helper
modules remain importable for direct use by those canonical spines.
"""

CANONICAL_TOOLS = [
    "open_application",
    "window_manager",
    "desktop_automation",
    "screen_probe",
    "file_manager",
    "run_system_command",
    "python_interpreter",
    "web_tools",
    "device_control",
    "knowledge_memory",
    "personal_ops",
    "mcp_bridge",
]

__all__ = ["CANONICAL_TOOLS"]
