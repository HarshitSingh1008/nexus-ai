"""Full-screen click-through annotation & interactive canvas overlay controller."""

from __future__ import annotations

import logging
import sys
from typing import Any, Dict, List, Literal, Optional

logger = logging.getLogger("nexus.ui.canvas_overlay")

CanvasMode = Literal["click_through", "interactive", "hidden"]

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008


def apply_click_through(hwnd: Optional[int], click_through: bool = True) -> bool:
    """Toggle WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST on a Win32 HWND."""
    if sys.platform != "win32" or not hwnd:
        return False
    try:
        import ctypes

        user32 = ctypes.windll.user32
        ex_style = user32.GetWindowLongW(int(hwnd), GWL_EXSTYLE)
        if click_through:
            new_style = ex_style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST
        else:
            new_style = (ex_style | WS_EX_LAYERED | WS_EX_TOPMOST) & ~WS_EX_TRANSPARENT
        user32.SetWindowLongW(int(hwnd), GWL_EXSTYLE, new_style)
        return True
    except Exception as exc:
        logger.debug("apply_click_through failed: %s", exc)
        return False


class CanvasOverlayController:
    """Manages annotation/interactive canvas mode and broadcasts WS commands."""

    def __init__(self, ws_server: Any = None) -> None:
        self._ws_server = ws_server
        self._mode: CanvasMode = "click_through"
        self._preset: Optional[str] = None
        self._hwnd: Optional[int] = None

    def _get_ws(self):
        if self._ws_server is not None:
            return self._ws_server
        try:
            from nexus_overlay.websocket_server import get_ws_server
            return get_ws_server()
        except Exception:
            return None

    def set_hwnd(self, hwnd: Optional[int]) -> None:
        self._hwnd = hwnd
        if hwnd:
            apply_click_through(hwnd, click_through=(self._mode == "click_through"))

    def set_mode(self, mode: CanvasMode, *, preset: Optional[str] = None) -> Dict[str, Any]:
        if mode not in ("click_through", "interactive", "hidden"):
            return {"success": False, "error": f"Invalid canvas mode: {mode}"}
        self._mode = mode
        self._preset = preset
        win32_applied = apply_click_through(self._hwnd, click_through=(mode == "click_through"))
        ws = self._get_ws()
        payload = {"type": "canvas_mode", "mode": mode, "preset": preset}
        if ws is not None and hasattr(ws, "send_json"):
            try:
                ws.send_json(payload)
            except Exception as exc:
                logger.debug("WS canvas_mode send failed: %s", exc)
        return {"success": True, "mode": mode, "preset": preset, "win32_applied": win32_applied}

    def annotate(self, shapes: List[Dict[str, Any]]) -> Dict[str, Any]:
        ws = self._get_ws()
        payload = {"type": "canvas_draw", "shapes": list(shapes or [])}
        if ws is not None and hasattr(ws, "send_json"):
            try:
                ws.send_json(payload)
            except Exception as exc:
                logger.debug("WS canvas_draw send failed: %s", exc)
        return {"success": True, "count": len(shapes or []), "mode": self._mode}

    def clear(self) -> Dict[str, Any]:
        ws = self._get_ws()
        payload = {"type": "canvas_clear"}
        if ws is not None and hasattr(ws, "send_json"):
            try:
                ws.send_json(payload)
            except Exception as exc:
                logger.debug("WS canvas_clear send failed: %s", exc)
        return {"success": True}


_CONTROLLER: Optional[CanvasOverlayController] = None


def get_canvas_overlay() -> CanvasOverlayController:
    global _CONTROLLER
    if _CONTROLLER is None:
        _CONTROLLER = CanvasOverlayController()
    return _CONTROLLER
