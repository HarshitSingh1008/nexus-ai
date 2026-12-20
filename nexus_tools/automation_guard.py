"""
NEXUS AI v4.0 — Automation Guard (Double-Escape Kill Switch + Mouse Always Wins)
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides two critical safety mechanisms for desktop automation:
1. Double-Escape Kill Switch: Two Escape presses within 450ms halts all automation
2. Mouse Always Wins: User mouse movement >25px from expected yields control immediately

Pure Win32 ctypes implementation with graceful no-op on non-Windows.
"""

from __future__ import annotations

import logging
import sys
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("nexus.automation_guard")

# Windows virtual key codes
VK_ESCAPE = 0x1B

# Guard configuration
DOUBLE_ESCAPE_WINDOW_MS = 450
MOUSE_YIELD_THRESHOLD_PX = 25
MOUSE_TAKEOVER_THRESHOLD_PX = 45


@dataclass
class GuardState:
    """Internal state of the automation guard."""
    armed: bool = False                    # Guard is actively monitoring
    abort_event: threading.Event = None    # Set when double-escape detected
    last_escape_time: float = 0.0          # Timestamp of last Escape press
    expected_mouse_pos: Optional[Tuple[int, int]] = None  # Expected cursor position during drive-mode actions
    action_active: bool = False            # True when a guarded action is in progress


class AutomationGuard:
    """
    Singleton automation safety guard.
    
    Features:
    - Double-Escape Kill Switch: Press Escape twice within 450ms to abort all automation
    - Mouse Always Wins: In drive mode, if user moves mouse >25px from expected, yield control
    - Thread-safe, pure Win32 ctypes, no-op on non-Windows
    
    Usage:
        guard = AutomationGuard()
        guard.arm()  # Start monitoring (call at start of automation sequence)
        
        # For drive-mode actions:
        guard.begin_action(expected_x, expected_y)
        try:
            # ... perform drive-mode click ...
        finally:
            guard.end_action()
        
        # Check for abort/yield:
        if guard.check_abort():
            return {"success": False, "aborted": True, "error": "Halted by user double-Escape kill switch"}
        
        yielded = guard.check_yield()
        if yielded:
            return {"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse"}
        
        guard.disarm()  # Stop monitoring (call at end of automation sequence)
    """
    
    _instance: Optional["AutomationGuard"] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> "AutomationGuard":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        
        self._state = GuardState()
        self._state.abort_event = threading.Event()
        self._state_lock = threading.Lock()
        self._esc_monitor_thread: Optional[threading.Thread] = None
        self._monitoring = False
        self._windows = sys.platform == "win32"
        
        if self._windows:
            self._init_win32()
    
    def _init_win32(self) -> None:
        """Initialize Win32 function pointers."""
        import ctypes
        import ctypes.wintypes as w
        
        self._user32 = getattr(ctypes.windll, "user32", None)
        self._kernel32 = getattr(ctypes.windll, "kernel32", None)
        
        # GetAsyncKeyState(vKey) -> SHORT (high bit = currently down)
        self._GetAsyncKeyState = self._user32.GetAsyncKeyState
        self._GetAsyncKeyState.argtypes = [w.INT]
        self._GetAsyncKeyState.restype = w.SHORT
        
        # GetCursorPos
        self._GetCursorPos = self._user32.GetCursorPos
        self._GetCursorPos.argtypes = [ctypes.POINTER(w.POINT)]
        self._GetCursorPos.restype = w.BOOL
    
    # ─── Public API ────────────────────────────────────────────────────────────
    
    def arm(self) -> None:
        """Activate the guard (start Escape monitoring)."""
        with self._state_lock:
            if self._state.armed:
                return
            self._state.armed = True
            self._state.abort_event.clear()
            self._state.last_escape_time = 0.0
            self._state.action_active = False
            self._state.expected_mouse_pos = None
        
        if self._windows and not self._monitoring:
            self._monitoring = True
            self._esc_monitor_thread = threading.Thread(
                target=self._escape_monitor_loop,
                name="nexus-esc-monitor",
                daemon=True
            )
            self._esc_monitor_thread.start()
            logger.debug("AutomationGuard armed (Escape monitoring started)")
    
    def disarm(self) -> None:
        """Deactivate the guard (stop Escape monitoring)."""
        with self._state_lock:
            self._state.armed = False
            self._state.action_active = False
            self._state.expected_mouse_pos = None
        
        # Note: monitor thread will exit on next loop iteration when armed=False
        logger.debug("AutomationGuard disarmed")
    
    def reset_abort(self) -> None:
        """Clear the abort event (call at start of each explicit user turn)."""
        with self._state_lock:
            self._state.abort_event.clear()
            self._state.last_escape_time = 0.0
        logger.debug("AutomationGuard abort event reset")
    
    def begin_action(self, expected_x: int, expected_y: int) -> None:
        """
        Mark the start of a drive-mode pointer action.
        Records expected cursor position for Mouse Always Wins checking.
        """
        with self._state_lock:
            self._state.action_active = True
            self._state.expected_mouse_pos = (int(expected_x), int(expected_y))
        logger.debug(f"AutomationGuard: begin_action at ({expected_x}, {expected_y})")
    
    def end_action(self) -> None:
        """Mark the end of a drive-mode pointer action."""
        with self._state_lock:
            self._state.action_active = False
            self._state.expected_mouse_pos = None
        logger.debug("AutomationGuard: end_action")
    
    def check_abort(self) -> bool:
        """
        Check if the double-Escape kill switch was triggered.
        Returns True if automation should be aborted immediately.
        """
        with self._state_lock:
            return self._state.abort_event.is_set()
    
    def check_yield(self, expected_pos: Optional[Tuple[int, int]] = None) -> bool:
        """
        Check if user has moved the mouse significantly (Mouse Always Wins).
        
        Args:
            expected_pos: Optional (x, y) to check against. If None, uses the
                         position recorded by begin_action().
        
        Returns:
            True if user moved mouse >25px from expected position, False otherwise.
        """
        if not self._windows:
            return False
        
        with self._state_lock:
            if not self._state.action_active:
                return False
            check_pos = expected_pos or self._state.expected_mouse_pos
            if not check_pos:
                return False
        
        try:
            position = self.get_cursor_pos()
            if position is None:
                return False

            dx = position[0] - check_pos[0]
            dy = position[1] - check_pos[1]
            dist_sq = dx * dx + dy * dy
            threshold_sq = MOUSE_YIELD_THRESHOLD_PX * MOUSE_YIELD_THRESHOLD_PX
            
            if dist_sq > threshold_sq:
                logger.info(f"AutomationGuard: Mouse yield detected (user moved {dx},{dy}px from expected {check_pos})")
                return True
        except Exception:
            pass
        
        return False

    def check_user_takeover(
        self,
        expected_pos: Optional[Tuple[int, int]] = None,
        threshold_px: int = MOUSE_TAKEOVER_THRESHOLD_PX,
    ) -> bool:
        """
        Detect human physical mouse takeover (>45px from Nexus's last synthetic cursor
        destination) during an armed automation sequence. Calls cancel_active_input() on trigger.
        """
        if not self._windows:
            return False
        with self._state_lock:
            if not self._state.armed:
                return False
        if expected_pos is None:
            from nexus_tools.win_driver.errors import get_last_synthetic_cursor
            expected_pos = get_last_synthetic_cursor()
        if not expected_pos:
            return False
        try:
            pos = self.get_cursor_pos()
            if pos is None:
                return False
            dx = pos[0] - expected_pos[0]
            dy = pos[1] - expected_pos[1]
            if (dx * dx + dy * dy) > (threshold_px * threshold_px):
                from nexus_tools.win_driver.errors import cancel_active_input
                cancel_active_input()
                logger.warning(
                    "AutomationGuard: User mouse takeover detected (%d,%d vs expected %s)",
                    pos[0], pos[1], expected_pos,
                )
                return True
        except Exception:
            pass
        return False

    def get_cursor_pos(self) -> Optional[Tuple[int, int]]:
        """Get the real Win32 cursor position."""
        if not self._windows:
            return None
        try:
            import ctypes
            import ctypes.wintypes as w
            pt = w.POINT()
            if not self._GetCursorPos(ctypes.byref(pt)):
                return None
            return int(pt.x), int(pt.y)
        except Exception:
            return None
    
    def get_status(self) -> Dict[str, Any]:
        """Get current guard status for debugging/HUD."""
        with self._state_lock:
            return {
                "armed": self._state.armed,
                "abort_triggered": self._state.abort_event.is_set(),
                "action_active": self._state.action_active,
                "expected_mouse_pos": self._state.expected_mouse_pos,
            }
    
    # ─── Internal: Escape key monitoring ──────────────────────────────────────
    
    def _escape_monitor_loop(self) -> None:
        """Background thread: polls Escape key state for double-press detection."""
        was_down = False
        try:
            while True:
                with self._state_lock:
                    if not self._state.armed:
                        break

                try:
                    key_state = self._GetAsyncKeyState(VK_ESCAPE)
                    is_down = bool(key_state & 0x8000)
                    if is_down and not was_down:
                        now = time.monotonic()
                        with self._state_lock:
                            if self._state.last_escape_time > 0:
                                elapsed_ms = (now - self._state.last_escape_time) * 1000
                                if elapsed_ms <= DOUBLE_ESCAPE_WINDOW_MS:
                                    self._state.abort_event.set()
                                    logger.warning("AutomationGuard: Double-Escape kill switch triggered!")
                                    self._emit_hud_alert("Automation halted (Double-Escape)")
                            self._state.last_escape_time = now
                    was_down = is_down
                except Exception:
                    pass

                time.sleep(0.02)
        finally:
            self._monitoring = False
    
    def _emit_hud_alert(self, message: str) -> None:
        """Emit status alert to HUD via OverlayIntegration if available."""
        try:
            from nexus_overlay.core_integration import get_overlay_integration
            integration = get_overlay_integration()
            if hasattr(integration, "_ws_server") and integration._ws_server:
                integration._ws_server.send_status_alert(message)
        except Exception:
            # Overlay not available or not initialized - that's fine
            pass


# Global singleton accessor
def get_automation_guard() -> AutomationGuard:
    """Get the global AutomationGuard singleton."""
    return AutomationGuard()


# Convenience functions
def guard_arm() -> None:
    """Arm the automation guard."""
    get_automation_guard().arm()


def guard_disarm() -> None:
    """Disarm the automation guard."""
    get_automation_guard().disarm()


def guard_reset_abort() -> None:
    """Reset the abort event (call at start of user turn)."""
    get_automation_guard().reset_abort()


def guard_begin_action(x: int, y: int) -> None:
    """Begin a guarded drive-mode action."""
    get_automation_guard().begin_action(x, y)


def guard_end_action() -> None:
    """End a guarded drive-mode action."""
    get_automation_guard().end_action()


def guard_check_abort() -> bool:
    """Check if double-Escape was pressed."""
    return get_automation_guard().check_abort()


def guard_check_yield(expected_x: Optional[int] = None, expected_y: Optional[int] = None) -> bool:
    """Check if user moved mouse (Mouse Always Wins)."""
    pos = (expected_x, expected_y) if expected_x is not None and expected_y is not None else None
    return get_automation_guard().check_yield(pos)


def guard_check_user_takeover(
    expected_x: Optional[int] = None,
    expected_y: Optional[int] = None,
) -> bool:
    """Check if user physically moved mouse >45px from Nexus's last synthetic cursor."""
    if AutomationGuard._instance is None:
        return False
    pos = (expected_x, expected_y) if expected_x is not None and expected_y is not None else None
    return AutomationGuard._instance.check_user_takeover(pos)


def get_cursor_pos() -> Optional[Tuple[int, int]]:
    """Get the real cursor position from the active automation guard."""
    return get_automation_guard().get_cursor_pos()


def guard_status() -> Dict[str, Any]:
    """Get guard status."""
    return get_automation_guard().get_status()