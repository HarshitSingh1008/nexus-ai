"""
NEXUS AI v4.0 — Ring Overlay Subsystem
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

A separate, decoupled overlay process for audio-reactive circular HUD.
Communicates with NEXUS core via local WebSocket.
Render layer: pywebview (native OS webview - WebView2 on Windows).
"""

from typing import Any

# Lazy exports (PEP 562). Eager imports here would import overlay_process as a
# side effect, which triggers a runpy RuntimeWarning when the overlay is launched
# via `python -m nexus_overlay.overlay_process`.
_EXPORTS = {
    "OverlayConfig": "nexus_overlay.config",
    "get_overlay_config": "nexus_overlay.config",
    "OverlayWebSocketServer": "nexus_overlay.websocket_server",
    "get_ws_server": "nexus_overlay.websocket_server",
    "AudioTapManager": "nexus_overlay.audio_tap",
    "get_audio_tap_manager": "nexus_overlay.audio_tap",
    "OverlayProcess": "nexus_overlay.overlay_process",
    "run_overlay": "nexus_overlay.overlay_process",
    "OverlayIntegration": "nexus_overlay.core_integration",
    "get_overlay_integration": "nexus_overlay.core_integration",
    "OverlayState": "nexus_overlay.core_integration",
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    if name in _EXPORTS:
        import importlib

        value = getattr(importlib.import_module(_EXPORTS[name]), name)
        globals()[name] = value  # cache for next access
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
