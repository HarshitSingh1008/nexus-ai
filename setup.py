"""NEXUS AI v4.0 — Setuptools compatibility shim (configured via pyproject.toml)."""

from setuptools import find_packages, setup

setup(
    name="nexus-ai",
    version="4.0.0",
    packages=find_packages(
        include=[
            "nexus",
            "nexus.*",
            "nexus_audio",
            "nexus_audio.*",
            "nexus_brain",
            "nexus_brain.*",
            "nexus_cli",
            "nexus_cli.*",
            "nexus_config",
            "nexus_config.*",
            "nexus_memory",
            "nexus_memory.*",
            "nexus_overlay",
            "nexus_overlay.*",
            "nexus_plugins",
            "nexus_plugins.*",
            "nexus_tools",
            "nexus_tools.*",
            "nexus_ui",
            "nexus_ui.*",
        ]
    ),
    entry_points={"console_scripts": ["nexus=nexus_cli.cli:cli"]},
)
