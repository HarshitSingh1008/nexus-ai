"""
NEXUS AI v4.0 - Web UI (pywebview) entry
Serves the Vite-built frontend or connects to dev server.
"""

import argparse
import ctypes
import hashlib
import logging
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Optional, Tuple

try:
    import webview  # type: ignore
except Exception:
    webview = None  # type: ignore

logger = logging.getLogger("nexus.ui.webview")

WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011

DEFAULT_WS_URL = "ws://127.0.0.1:8765/nexus/overlay"
DEFAULT_BG_COLOR = "#050a14"

_ACTIVE_WINDOW = None
_STEALTH_ENABLED = False


_PRIVATE_USER32: Any = None


def _get_user32() -> Any:
    """Return a private WinDLL('user32') so argtypes never pollute pywebview's global windll.user32."""
    import ctypes

    global_u32 = getattr(ctypes.windll, "user32", None)
    if global_u32 is not None and type(global_u32).__name__ == "MagicMock":
        return global_u32
    global _PRIVATE_USER32
    if _PRIVATE_USER32 is None:
        _PRIVATE_USER32 = ctypes.WinDLL("user32")
    _configure_user32_ctypes(_PRIVATE_USER32)
    return _PRIVATE_USER32


def _configure_user32_ctypes(user32: Any) -> None:
    """Ensure 64-bit safe HWND/HANDLE argtypes/restype on real Win32 user32 functions."""
    try:
        import ctypes.wintypes as w

        if type(user32).__name__ == "MagicMock":
            return
        for name, argtypes, restype in (
            ("SetWindowPos", [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT], w.BOOL),
            ("ShowWindow", [w.HWND, ctypes.c_int], w.BOOL),
            ("IsIconic", [w.HWND], w.BOOL),
            ("IsWindowVisible", [w.HWND], w.BOOL),
            ("SetWindowDisplayAffinity", [w.HWND, w.DWORD], w.BOOL),
            ("FindWindowW", [w.LPCWSTR, w.LPCWSTR], w.HWND),
        ):
            fn = getattr(user32, name, None)
            if fn is not None and hasattr(fn, "argtypes"):
                fn.argtypes = argtypes
                fn.restype = restype
    except Exception:
        pass


def summon_overlay(hwnd: Optional[int] = None) -> dict:
    """Promote the overlay window to HWND_TOPMOST without stealing keyboard focus."""
    if sys.platform != "win32":
        return {"supported": False, "summoned": False, "reason": "win32_only"}
    target_hwnd = hwnd if hwnd is not None else _resolve_window_hwnd(_ACTIVE_WINDOW)
    if not target_hwnd:
        return {"supported": True, "summoned": False, "reason": "hwnd_not_found"}
    try:
        user32 = _get_user32()
        SW_SHOWNOACTIVATE = 4
        HWND_TOPMOST = -1
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010
        SWP_SHOWWINDOW = 0x0040

        if user32.IsIconic(int(target_hwnd)) or not user32.IsWindowVisible(int(target_hwnd)):
            user32.ShowWindow(int(target_hwnd), SW_SHOWNOACTIVATE)
        ok = bool(
            user32.SetWindowPos(
                int(target_hwnd),
                HWND_TOPMOST,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
            )
        )
        return {"supported": True, "summoned": ok, "hwnd": int(target_hwnd)}
    except Exception as exc:
        return {"supported": False, "summoned": False, "reason": str(exc)}


def demote_overlay(hwnd: Optional[int] = None, always_on_top: Optional[bool] = None) -> dict:
    """Drop the overlay window behind active apps unless always_on_top is locked True."""
    if always_on_top is None:
        cfg = _load_overlay_config()
        always_on_top = bool(getattr(cfg, "always_on_top", False))
    if always_on_top:
        return {"supported": True, "demoted": False, "reason": "always_on_top_locked"}
    if sys.platform != "win32":
        return {"supported": False, "demoted": False, "reason": "win32_only"}
    target_hwnd = hwnd if hwnd is not None else _resolve_window_hwnd(_ACTIVE_WINDOW)
    if not target_hwnd:
        return {"supported": True, "demoted": False, "reason": "hwnd_not_found"}
    try:
        user32 = _get_user32()
        HWND_NOTOPMOST = -2
        HWND_BOTTOM = 1
        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOACTIVATE = 0x0010

        user32.SetWindowPos(
            int(target_hwnd),
            HWND_NOTOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
        )
        ok = bool(
            user32.SetWindowPos(
                int(target_hwnd),
                HWND_BOTTOM,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
            )
        )
        return {"supported": True, "demoted": ok, "hwnd": int(target_hwnd)}
    except Exception as exc:
        return {"supported": False, "demoted": False, "reason": str(exc)}


def set_stealth_mode(enabled: bool) -> bool:
    """
    Apply or clear Windows screen-share concealment (`SetWindowDisplayAffinity`)
    on the active HUD window. Gracefully returns False (no-op) on non-Windows.
    """
    global _STEALTH_ENABLED
    hwnd = _resolve_window_hwnd(_ACTIVE_WINDOW)
    res = set_window_stealth(hwnd, bool(enabled))
    _STEALTH_ENABLED = bool(res.get("enabled", False))
    return bool(res.get("supported") and res.get("enabled") == bool(enabled))


def set_window_stealth(hwnd: Optional[int], enabled: bool) -> dict:
    """
    Toggle Windows screen-share concealment (`WDA_EXCLUDEFROMCAPTURE = 0x00000011`).
    Gracefully returns a non-supported no-op dict on non-Windows platforms.
    """
    if sys.platform != "win32":
        return {
            "supported": False,
            "enabled": False,
            "platform": sys.platform,
            "reason": "SetWindowDisplayAffinity is Windows-only",
        }
    if not hwnd:
        return {
            "supported": True,
            "enabled": False,
            "platform": "win32",
            "reason": "Window handle unavailable",
        }
    try:
        user32 = ctypes.windll.user32
        _configure_user32_ctypes(user32)
        affinity = WDA_EXCLUDEFROMCAPTURE if enabled else WDA_NONE
        ok = bool(user32.SetWindowDisplayAffinity(int(hwnd), affinity))
        return {
            "supported": True,
            "enabled": bool(enabled and ok),
            "platform": "win32",
            "hwnd": int(hwnd),
        }
    except Exception as exc:
        logger.debug("SetWindowDisplayAffinity failed: %s", exc)
        return {
            "supported": False,
            "enabled": False,
            "platform": "win32",
            "reason": str(exc),
        }


def _resolve_window_hwnd(window) -> Optional[int]:
    """Best-effort native HWND resolution for WinForms/WebView2 windows."""
    if sys.platform != "win32" or window is None:
        return None
    try:
        native = getattr(window, "native", None)
        handle = getattr(native, "Handle", None)
        if handle is not None:
            to_int = getattr(handle, "ToInt64", None)
            return int(to_int()) if callable(to_int) else int(handle)
    except Exception:
        pass
    try:
        title = str(getattr(window, "title", "NEXUS") or "NEXUS")
        user32 = ctypes.windll.user32
        _configure_user32_ctypes(user32)
        hwnd = user32.FindWindowW(None, title)
        return int(hwnd) if hwnd else None
    except Exception:
        return None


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


def compute_work_area_bounds(rc_work: Tuple[int, int, int, int], maximized: bool = True) -> Tuple[int, int, int, int]:
    """Return flush rcWork bounds when maximized, or centered 85% bounds when restored."""
    left, top, right, bottom = rc_work
    ww = max(640, int(right - left))
    wh = max(480, int(bottom - top))
    if maximized:
        return int(left), int(top), ww, wh
    rw = max(640, int(ww * 0.85))
    rh = max(480, int(wh * 0.85))
    return int(left + (ww - rw) // 2), int(top + (wh - rh) // 2), rw, rh


def _get_work_area_bounds() -> Tuple[int, int, int, int]:
    """Return primary monitor work area (x, y, width, height) excluding the Windows taskbar."""
    if sys.platform == "win32":
        try:
            import ctypes.wintypes as w

            rect = w.RECT()
            user32 = _get_user32()
            if user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                return compute_work_area_bounds((rect.left, rect.top, rect.right, rect.bottom), maximized=True)
        except Exception:
            pass
    sw, sh = _get_screen_bounds()
    return 0, 0, max(640, sw), max(480, sh - 48)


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

    def __init__(self, initial_stealth: bool = False) -> None:
        self._window = None
        self._stealth_enabled = initial_stealth
        self._maximized = True
        self._companion = None

    def bind(self, window) -> None:
        self._window = window

    def bind_companion(self, companion) -> None:
        self._companion = companion

    def _apply_bounds(self, maximized: bool) -> None:
        hwnd = _resolve_window_hwnd(self._window)
        if not hwnd or sys.platform != "win32":
            return
        try:
            import ctypes.wintypes as w
            rect = w.RECT()
            u32 = _get_user32()
            if u32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                rx, ry, rw, rh = compute_work_area_bounds((rect.left, rect.top, rect.right, rect.bottom), maximized=maximized)
                u32.SetWindowPos(int(hwnd), 0, rx, ry, rw, rh, 0x0004 | 0x0010)
        except Exception:
            pass

    def minimize(self) -> None:
        if self._companion is not None:
            self._companion.show()
        if self._window is not None:
            try:
                self._window.minimize()
                return
            except Exception:
                pass
        hwnd = _resolve_window_hwnd(self._window)
        if hwnd and sys.platform == "win32":
            try:
                _get_user32().ShowWindow(int(hwnd), 6)
            except Exception:
                pass

    def toggle_maximize(self) -> dict:
        self._maximized = not self._maximized
        self._apply_bounds(self._maximized)
        return {"maximized": self._maximized}

    def restore_from_companion(self) -> None:
        if self._companion is not None:
            self._companion.hide()
        if self._window is not None:
            for fn_name in ("restore", "show"):
                fn = getattr(self._window, fn_name, None)
                if callable(fn):
                    try:
                        fn()
                    except Exception:
                        pass
            if getattr(self._window, "width", 1) is not None and getattr(self._window, "height", 1) is not None:
                rx, ry, rw, rh = _get_work_area_bounds()
                if not self._maximized:
                    rx, ry, rw, rh = compute_work_area_bounds((rx, ry, rx + rw, ry + rh), maximized=False)
                for fn_name, args in (("resize", (int(rw), int(rh))), ("move", (int(rx), int(ry)))):
                    fn = getattr(self._window, fn_name, None)
                    if callable(fn):
                        try:
                            fn(*args)
                        except Exception:
                            pass
            eval_js = getattr(self._window, "evaluate_js", None)
            if callable(eval_js):
                try:
                    eval_js("window.dispatchEvent(new Event('resize'))")
                except Exception:
                    pass
        hwnd = _resolve_window_hwnd(self._window)
        if hwnd and sys.platform == "win32":
            try:
                import ctypes.wintypes as w
                u32 = _get_user32()
                u32.ShowWindow(int(hwnd), 9)
                rect = w.RECT()
                if u32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                    rx, ry, rw, rh = compute_work_area_bounds((rect.left, rect.top, rect.right, rect.bottom), maximized=self._maximized)
                    u32.SetWindowPos(int(hwnd), 0, rx, ry, rw, rh, 0x0020 | 0x0040 | 0x0004)
                u32.SetForegroundWindow(int(hwnd))
            except Exception:
                pass

    def sync_companion(self, brain_state: Optional[str] = None, mic_rms: Optional[float] = None, speaker_rms: Optional[float] = None, theme: Optional[str] = None) -> None:
        if self._companion is not None:
            self._companion.update_telemetry(brain_state=brain_state, mic_rms=mic_rms, speaker_rms=speaker_rms, theme=theme)

    def close(self) -> None:
        if self._companion is not None:
            self._companion.shutdown()
        if self._window is not None:
            self._window.destroy()

    def toggle_stealth(self, enabled: Optional[bool] = None) -> dict:
        """Toggle or explicitly set Windows screen-share concealment."""
        target = (not self._stealth_enabled) if enabled is None else bool(enabled)
        hwnd = _resolve_window_hwnd(self._window)
        res = set_window_stealth(hwnd, target)
        if res.get("supported"):
            self._stealth_enabled = bool(res.get("enabled"))
        else:
            self._stealth_enabled = False
        return res

    def get_stealth_status(self) -> dict:
        return {
            "supported": sys.platform == "win32",
            "enabled": self._stealth_enabled,
            "platform": sys.platform,
        }

    def summon_overlay(self) -> dict:
        if self._companion is not None:
            self._companion.hide()
        hwnd = _resolve_window_hwnd(self._window)
        res = summon_overlay(hwnd=hwnd)
        self._apply_bounds(self._maximized)
        return res

    def demote_overlay(self) -> dict:
        if self._companion is not None:
            self._companion.show()
        hwnd = _resolve_window_hwnd(self._window)
        return demote_overlay(hwnd=hwnd)


def _compute_dist_stamp(dist: Path) -> str:
    """Compute a compact signature of built frontend assets to detect UI updates."""
    h = hashlib.sha256()
    if dist.exists():
        files = sorted(p for p in dist.rglob("*") if p.is_file())
        for p in files[:64]:
            try:
                st = p.stat()
                rel = str(p.relative_to(dist)).replace("\\", "/")
                h.update(f"{rel}:{st.st_size}:{st.st_mtime_ns};".encode("utf-8"))
            except OSError:
                continue
    return h.hexdigest()[:16]


def _bust_stale_webview_cache(dist: Path, storage_dir: Path) -> bool:
    """Clear stale WebView2 cache automatically whenever frontend/dist changes."""
    stamp_file = storage_dir / ".dist_stamp"
    current = _compute_dist_stamp(dist)
    prev = ""
    try:
        if stamp_file.exists():
            prev = stamp_file.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        prev = ""
    if prev == current:
        return False

    cache_subdirs = (
        storage_dir / "EBWebView" / "Default" / "Cache",
        storage_dir / "EBWebView" / "Default" / "Code Cache",
        storage_dir / "EBWebView" / "Default" / "Service Worker",
        storage_dir / "EBWebView" / "Default" / "GPUCache",
    )
    for sub in cache_subdirs:
        if sub.exists():
            shutil.rmtree(sub, ignore_errors=True)
    # Also remove top-level stale cache entries while keeping Preferences/Cookies intact if valid
    for entry in storage_dir.iterdir():
        if entry.name == ".dist_stamp":
            continue
        if entry.is_dir() and "cache" in entry.name.lower():
            shutil.rmtree(entry, ignore_errors=True)
    try:
        stamp_file.write_text(current, encoding="utf-8")
    except OSError:
        pass
    logger.info("Cleared stale WebView2 cache for updated frontend/dist (%s)", current)
    return True


def run_webui(dev: bool = False, debug: bool = False, stealth: Optional[bool] = None) -> int:
    if webview is None:
        raise RuntimeError("pywebview is required")
    try:
        from nexus_tools.win_driver.errors import enable_dpi_awareness
        enable_dpi_awareness()
    except Exception:
        pass

    cfg = _load_overlay_config()
    if stealth is None:
        try:
            from nexus_config.runtime_spec import load_runtime_spec

            stealth = bool(load_runtime_spec().tools_and_memory.ui.stealth_mode)
        except Exception:
            stealth = False
    frameless = bool(getattr(cfg, "frameless", True))
    on_top = bool(getattr(cfg, "always_on_top", False))
    win_x, win_y, width, height = _get_work_area_bounds()

    api = _WindowApi(initial_stealth=bool(stealth))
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
        fullscreen=False,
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
        min_size=(640, 480),
        text_select=True,
        focus=True,
    )
    api.bind(window)
    global _ACTIVE_WINDOW
    _ACTIVE_WINDOW = window
    try:
        from nexus_ui.corner_companion import CornerCompanion, send_ws_action
        comp = CornerCompanion(
            on_left_click=lambda: send_ws_action({"type": "mic_toggle"}),
            on_open_fullscreen=api.restore_from_companion,
            on_test_voice=lambda: send_ws_action({"type": "control", "action": "test_voice"}),
            on_close_app=api.close,
        )
        api.bind_companion(comp)
    except Exception:
        pass

    def _on_shown_flush() -> None:
        api._apply_bounds(True)

    try:
        window.events.shown += _on_shown_flush
    except Exception:
        pass

    if stealth:
        def _apply_initial_stealth() -> None:
            api.toggle_stealth(True)

        try:
            window.events.shown += _apply_initial_stealth
        except Exception:
            pass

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

    custom_storage = os.environ.get("NEXUS_OVERLAY_STORAGE_DIR", "").strip()
    storage_dir = Path(custom_storage) if custom_storage else (Path.home() / ".nexus_ai" / "overlay_storage")
    storage_dir.mkdir(parents=True, exist_ok=True)
    lockfile = storage_dir / "EBWebView" / "Lockfile"
    if lockfile.exists():
        try:
            lockfile.unlink()
        except OSError:
            import tempfile
            storage_dir = Path(tempfile.mkdtemp(prefix="nexus_wv2_"))
    _bust_stale_webview_cache(dist, storage_dir)

    def _on_closing():
        try:
            from nexus_memory.memory_store import get_memory_store
            import concurrent.futures
            import asyncio
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, get_memory_store().distill_and_delete_session())
                future.result(timeout=4.0)
        except Exception:
            pass

    try:
        window.events.closing += _on_closing
    except Exception:
        pass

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
    parser.add_argument(
        "--stealth",
        action="store_true",
        help="Enable screen-share concealment (Windows WDA_EXCLUDEFROMCAPTURE)",
    )
    args = parser.parse_args()
    try:
        return run_webui(dev=args.dev, debug=args.debug, stealth=True if args.stealth else None)
    except Exception as e:
        print(f"Failed to start web UI: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
