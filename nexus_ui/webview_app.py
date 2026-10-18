"""
NEXUS AI v4.0 - Web UI (pywebview) entry
Serves the Vite-built frontend or connects to dev server.
"""

import argparse
import os
import sys
import webbrowser
from pathlib import Path

try:
    import webview  # type: ignore
except Exception as e:
    webview = None  # type: ignore

DEFAULT_WS_URL = "ws://127.0.0.1:8765/nexus/overlay"


def _get_frontend_dist() -> Path:
    base = Path(__file__).resolve().parent.parent
    return base / "frontend" / "dist"


def run_webui(dev: bool = False) -> int:
    if webview is None:
        raise RuntimeError("pywebview is required")

    dist = _get_frontend_dist()
    if dev:
        url = "http://localhost:5173"
        webview.create_window(
            "NEXUS", url, frameless=True, transparent=True, on_top=True, resizable=True
        )
    else:
        index = dist / "index.html"
        if not index.exists():
            raise FileNotFoundError(
                f"Frontend build not found at {index}. Run 'npm run build' in frontend/"
            )
        webview.create_window(
            "NEXUS",
            f"file:///{index.as_posix()}",
            frameless=True,
            transparent=True,
            on_top=True,
            resizable=True,
        )
    webview.start()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS Web UI (pywebview)")
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Run in dev mode (connect to Vite dev server)",
    )
    args = parser.parse_args()
    try:
        return run_webui(dev=args.dev)
    except Exception as e:
        print(f"Failed to start web UI: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
