"""
NEXUS AI v4.0 - Web UI (pywebview) entry
Serves the Vite-built frontend or connects to dev server.
"""

import argparse
import ctypes
import logging
import sys
from pathlib import Path
from typing import Optional, Tuple

try:
    import webview  # type: ignore
except Exception:
    webview = None  # type: ignore

logger = logging.getLogger("nexus.ui.webview")

DEFAULT_WS_URL = "ws://127.0.0.1:8765/nexus/overlay"
DEFAULT_BG_COLOR = "#050a14"


def _get_frontend_dist() -> Path:
    """Locate the built frontend/dist directory across dev and PyInstaller builds."""
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "frontend" / "dist")
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.append(exe_dir / "frontend" / "dist")
        candidates.append(exe_dir / "_internal" / "frontend" / "dist")
    candidates.append(Path(__file__).resolve().parent.parent / "frontend" / "dist")

    for candidate in candidates:
        if (candidate / "index.html").exists():
            return candidate
    return candidates[-1]


def _load_overlay_config():
    """Load OverlayConfig safely, returning None on import/config error."""
    try:
        from nexus_overlay.config import get_overlay_config

        return get_overlay_config()
    except Exception as e:
        logger.debug("Using default window settings (config unavailable): %s", e)
        return None


def _get_screen_bounds() -> Tuple[int, int]:
    """Return primary screen (width, height) with fallback."""
    try:
        import screeninfo

        monitors = screeninfo.get_monitors()
        if monitors:
            primary = next((m for m in monitors if getattr(m, "is_primary", False)), monitors[0])
            return int(primary.width), int(primary.height)
    except Exception:
        pass

    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32
            return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
        except Exception:
            pass
    return 1280, 720


def _calculate_window_position(
    width: int, height: int, cfg_x: Optional[int], cfg_y: Optional[int]
) -> Tuple[int, int]:
    """Resolve initial window position (saved config clamped on-screen, else bottom-right)."""
    screen_w, screen_h = _get_screen_bounds()
    if cfg_x is not None and cfg_y is not None:
        clamped_x = max(0, min(int(cfg_x), max(0, screen_w - width)))
        clamped_y = max(0, min(int(cfg_y), max(0, screen_h - height)))
        return clamped_x, clamped_y

    x = max(0, screen_w - width - 24)
    y = max(0, screen_h - height - 64)
    return x, y


class _WindowApi:
    """JS-callable window controls exposed via window.pywebview.api."""

    def __init__(self) -> None:
        self._window = None

    def bind(self, window) -> None:
        self._window = window

    def minimize(self) -> None:
        if self._window is not None:
            self._window.minimize()

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()


def run_webui(dev: bool = False, debug: bool = False) -> int:
    if webview is None:
        raise RuntimeError("pywebview is required")

    cfg = _load_overlay_config()
    width = int(getattr(cfg, "window_width", 380) or 380)
    height = int(getattr(cfg, "window_height", 560) or 560)
    frameless = bool(getattr(cfg, "frameless", True))
    on_top = bool(getattr(cfg, "always_on_top", True))
    win_x, win_y = _calculate_window_position(
        width,
        height,
        getattr(cfg, "window_x", None),
        getattr(cfg, "window_y", None),
    )

    api = _WindowApi()
    dist = _get_frontend_dist()

    if dev:
        url = "http://localhost:5173"
        use_http_server = False
    else:
        index = dist / "index.html"
        if not index.exists():
            raise FileNotFoundError(
                f"Frontend build not found at {index}. Run 'npm run build' in frontend/"
            )
        # Pass filesystem path (not file:///) so pywebview's local BottleServer
        # serves the Vite ES-module bundle over HTTP without CORS/file-origin blocks.
        url = str(index)
        use_http_server = True

    # Note: Keep transparent=False and easy_drag=False on Windows WinForms/WebView2.
    # WinForms transparent=True uses TransparencyKey color-keying, which makes
    # transparent/translucent regions click-through at the OS hit-test level,
    # and easy_drag=True intercepts mousedown across the whole window.
    window = webview.create_window(
        "NEXUS",
        url,
        js_api=api,
        width=width,
        height=height,
        x=win_x,
        y=win_y,
        frameless=frameless,
        easy_drag=False,
        transparent=False,
        background_color=DEFAULT_BG_COLOR,
        on_top=on_top,
        resizable=True,
        min_size=(320, 440),
        text_select=True,
        focus=True,
    )
    api.bind(window)

    if cfg is not None:
        def _on_moved(x: int, y: int) -> None:
            try:
                cfg.window_x = int(x)
                cfg.window_y = int(y)
                cfg.save()
            except Exception:
                pass

        try:
            window.events.moved += _on_moved
        except Exception:
            pass

    storage_dir = Path.home() / ".nexus_ai" / "overlay_storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    webview.start(
        debug=debug,
        http_server=use_http_server,
        private_mode=False,
        storage_path=str(storage_dir),
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NEXUS Web UI (pywebview)")
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Run in dev mode (connect to Vite dev server)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable pywebview devtools/debug mode",
    )
    args = parser.parse_args()
    try:
        return run_webui(dev=args.dev, debug=args.debug)
    except Exception as e:
        print(f"Failed to start web UI: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
