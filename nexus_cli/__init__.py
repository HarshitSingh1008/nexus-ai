"""
NEXUS AI v4.0 — CLI Companion Package Init

CLI tools for running, managing, and configuring NEXUS AI.
"""

from __future__ import annotations

import importlib
from typing import Any

__all__ = ["cli", "PluginInstaller"]


def __getattr__(name: str) -> Any:
    if name == "cli":
        return importlib.import_module("nexus_cli.cli").cli
    if name == "PluginInstaller":
        return importlib.import_module("nexus_cli.installer").PluginInstaller
    raise AttributeError(f"module 'nexus_cli' has no attribute {name!r}")
