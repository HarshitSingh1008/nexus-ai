"""Live telemetry and subtitle callbacks for the sovereign cockpit."""

import ctypes
import logging
import os
import time
from typing import Any, Dict

logger = logging.getLogger("nexus.overlay.cockpit")


class OverlayCockpitMixin:
    def _maybe_publish_system_telemetry(self, ticks: int) -> None:
        if ticks % 2 == 0 and self._ws_server.connected_clients:
            self._ws_server.send_json(self._collect_system_telemetry())

    def _send_final_subtitle(self, text: str) -> None:
        self._ws_server.send_subtitle_update(
            "nexus", text, action_badge="NEXUS // VOICE", is_final=True
        )

    def _on_live_user_transcript(self, text: str) -> None:
        self._ws_server.send_subtitle_update(
            "user", text, action_badge="YOU", is_final=True
        )

    def _on_live_subtitle_delta(self, text: str, reset: bool) -> None:
        thinking = str(getattr(self._live_session, "_last_engine", "")).lower() == "thinking"
        self._ws_server.send_subtitle_update(
            "nexus",
            text,
            action_badge="THINKING" if thinking else "NEXUS // VOICE",
            is_final=thinking,
            reset=bool(reset),
        )

    def _collect_system_telemetry(self) -> Dict[str, Any]:
        """Collect bounded cockpit metrics without exposing credentials or tool arguments."""
        state = str(getattr(self, "_current_state", "idle") or "idle").lower()
        if bool(getattr(self, "_hold_active", False)):
            brain_state = "SAFETY_HOLD"
        else:
            brain_state = {
                "idle": "STANDBY",
                "listening": "LISTENING",
                "speaking": "SPEAKING",
                "thinking": "THINKING",
                "processing": "THINKING",
                "ink_tutor": "INK_TUTOR",
                "safety_hold": "SAFETY_HOLD",
            }.get(state, "STANDBY")

        live = getattr(self, "_live_session", None)
        verifier = getattr(live, "_verifier_task", None)
        verifier_active = verifier is not None and not verifier.done()
        live_model = (
            getattr(live, "_active_model", None)
            or getattr(getattr(live, "config", None), "model", None)
            or "gemini-live-1"
        )
        active_engine = (
            "thinking_executor"
            if verifier_active or str(getattr(live, "_last_engine", "")).lower() == "thinking"
            else str(live_model)
        )

        key_pool_data: Dict[str, Any] = {
            "active_slot": 0,
            "total_slots": 0,
            "healthy_slots": 0,
            "slots": [],
        }
        try:
            from nexus_brain.api_key_pool import get_api_key_pool

            pool = get_api_key_pool()
            total = pool.slot_count()
            slots = [
                {
                    "slot": slot,
                    "state": "healthy" if pool.is_slot_model_available(slot) else "cooldown",
                }
                for slot in range(1, total + 1)
            ]
            active_slot, _secret = pool.get_active_key()
            key_pool_data = {
                "active_slot": active_slot,
                "total_slots": total,
                "healthy_slots": sum(slot["state"] == "healthy" for slot in slots),
                "slots": slots,
            }
        except Exception as exc:
            logger.warning("API key pool telemetry collection failed: %s", exc)

        runtime: Dict[str, Any] = {"rss_mb": 0.0, "eye_rollover_pct": 0.0, "cpu_pct": 0.0, "ram_pct": 0.0}
        try:
            import psutil

            proc = psutil.Process(os.getpid())
            runtime["rss_mb"] = round(proc.memory_info().rss / (1024 * 1024), 1)
            runtime["cpu_pct"] = round(float(psutil.cpu_percent(interval=None) or 0.0), 1)
            runtime["ram_pct"] = round(float(psutil.virtual_memory().percent or 0.0), 1)
        except Exception as exc:
            logger.debug("psutil telemetry fallback: %s", exc)
            if os.name == "nt":
                try:
                    class _PMC(ctypes.Structure):
                        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
                    pmc = _PMC()
                    pmc.cb = ctypes.sizeof(pmc)
                    if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                        runtime["rss_mb"] = round(pmc.WorkingSetSize / (1024 * 1024), 1)
                except Exception:
                    pass

        started_at = getattr(live, "_video_session_started_at", None)
        if started_at:
            runtime["eye_rollover_pct"] = round(
                max(0.0, min(100.0, (time.monotonic() - float(started_at)) / 110.0 * 100.0)),
                1,
            )
        runtime["eye_enabled"] = bool(getattr(live, "_vision_watch_enabled", False))
        runtime["phone_remote_active"] = bool(getattr(self, "_phone_remote", None))
        runtime["active_window_title"] = ""
        runtime["cursor_xy"] = [0, 0]
        if os.name == "nt":
            try:
                user32 = ctypes.windll.user32
                hwnd = user32.GetForegroundWindow()
                if hwnd:
                    title = ctypes.create_unicode_buffer(512)
                    user32.GetWindowTextW(hwnd, title, len(title))
                    runtime["active_window_title"] = title.value[:160]

                class _Point(ctypes.Structure):
                    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

                point = _Point()
                if user32.GetCursorPos(ctypes.byref(point)):
                    runtime["cursor_xy"] = [int(point.x), int(point.y)]
            except Exception as exc:
                logger.debug("Window/cursor telemetry unavailable: %s", exc)
        try:
            from nexus_tools.security_guard import redact_secrets

            runtime["active_window_title"] = redact_secrets(runtime["active_window_title"])
        except Exception as exc:
            logger.debug("Window-title redaction unavailable: %s", exc)

        tool_data = self._ws_server.telemetry_snapshot()
        tp = dict(getattr(live, "_task_progress", None) or {})
        now_m = time.monotonic()
        if not tp.get("active") and tp.get("phase") in ("VERIFIED", "FAILED") and now_m > float(tp.get("hold_until", 0.0)):
            tp["phase"] = "IDLE"
            tp["label"] = "READY"
        recent = list(tool_data.get("recent_tools", []))[-12:]
        if not tp:
            running = next((t for t in reversed(recent) if t.get("status") == "running"), None)
            if running:
                tp = {"active": True, "phase": "EXECUTING", "step_current": len(recent), "step_total": max(len(recent), 1), "current_tool": str(running.get("name") or ""), "label": str(running.get("name") or "EXECUTING").upper(), "can_abort": True}
            else:
                tp = {"active": False, "phase": "IDLE", "step_current": 0, "step_total": 0, "current_tool": "", "label": "READY", "can_abort": False}
        tp.pop("hold_until", None)
        tp["cpu_pct"] = runtime.get("cpu_pct", 0.0)
        tp["ram_pct"] = runtime.get("ram_pct", 0.0)
        return {
            "type": "system_telemetry",
            "brain_state": brain_state,
            "active_engine": active_engine,
            "key_pool": key_pool_data,
            "tools_armed": 12,
            "tools_run_count": int(tool_data.get("tools_run_count", 0)),
            "mcp_calls_count": int(tool_data.get("mcp_calls_count", 0)),
            "recent_tools": recent,
            "task_progress": tp,
            "runtime": runtime,
            "audio_rms": {
                "mic": max(0.0, min(1.0, float(tool_data.get("audio_rms", {}).get("mic", 0.0)))),
                "speaker": max(0.0, min(1.0, float(tool_data.get("audio_rms", {}).get("speaker", 0.0)))),
            },
        }
