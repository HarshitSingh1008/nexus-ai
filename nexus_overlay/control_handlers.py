"""NEXUS AI v4.0 — Modular overlay control-plane handlers (OverlayControlMixin)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
from typing import Any, Dict

logger = logging.getLogger("nexus.overlay.integration")


class OverlayControlMixin:
    """Domain-grouped control handlers for OverlayIntegration._handle_control."""

    async def _ctrl_knowledge_and_stats(self, action: str) -> Any:
        if action == "get_models":
            def _load_models() -> Dict[str, Any]:
                models = []
                try:
                    import json as _json
                    import urllib.request
                    from nexus_brain.complexity import is_embed_only_model
                    from nexus_config.settings import get_settings

                    settings = get_settings()
                    try:
                        with urllib.request.urlopen(
                            f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=1.5
                        ) as response:
                            data = _json.loads(response.read().decode("utf-8"))
                            for model in data.get("models", []):
                                name = model.get("name")
                                if name and not is_embed_only_model(name):
                                    models.append({"id": name, "provider": "ollama"})
                    except Exception:
                        pass
                    for fallback, provider in (
                        (getattr(settings, "GROQ_MODEL", ""), "groq"),
                        (settings.OLLAMA_MODEL, "configured"),
                        (settings.OLLAMA_INTENT_MODEL, "configured"),
                        (settings.PLANNER_MODEL, "configured"),
                    ):
                        if (
                            fallback
                            and not is_embed_only_model(fallback)
                            and not any(model["id"] == fallback for model in models)
                        ):
                            models.append({"id": fallback, "provider": provider})
                    current = (
                        getattr(settings, "GROQ_MODEL", "")
                        if getattr(settings, "GROQ_API_KEY", "")
                        else settings.OLLAMA_MODEL
                    )
                    return {"type": "models", "models": models, "current": current}
                except Exception:
                    return {"type": "models", "models": [], "current": ""}

            return await asyncio.to_thread(_load_models)

        if action.startswith("set_model:"):
            model = action[len("set_model:"):].strip()
            if model:
                try:
                    os.environ["OLLAMA_MODEL"] = model
                    if self._orchestrator and getattr(self._orchestrator, "_llm_router", None):
                        router = self._orchestrator._llm_router
                        if hasattr(router, "_settings"):
                            router._settings.OLLAMA_MODEL = model
                    self._ws_server.send_message("system", f"Active local model set to: {model}")
                    return {"type": "model_changed", "model": model}
                except Exception as e:
                    logger.debug("Model switch failed: %s", e)
            return None

        if action == "get_actions":
            def _load_actions() -> Dict[str, Any]:
                try:
                    from nexus_tools.security_guard import recent_actions

                    return {"type": "actions_log", "actions": recent_actions(limit=30)}
                except Exception:
                    return {"type": "actions_log", "actions": []}

            return await asyncio.to_thread(_load_actions)

        if action == "get_app_usage":
            def _load_app_usage() -> Dict[str, Any]:
                try:
                    from nexus_brain.app_tracker import get_app_tracker

                    return {"type": "app_usage", "summary": get_app_tracker().summary(days=1)}
                except Exception:
                    return {"type": "app_usage", "summary": []}

            return await asyncio.to_thread(_load_app_usage)

        if action == "get_knowledge_graph":
            def _load_knowledge_graph() -> Dict[str, Any]:
                entities, relations, due_items = [], [], []
                try:
                    from nexus_memory.knowledge_graph import get_knowledge_graph

                    snapshot = get_knowledge_graph().snapshot(limit=40)
                    entities = snapshot.get("entities", [])
                    relations = snapshot.get("relations", [])
                except Exception:
                    pass
                try:
                    from nexus_brain.chief_of_staff import get_chief_of_staff

                    due = get_chief_of_staff().get_due(days_ahead=14)
                    if isinstance(due, dict):
                        due_items = (
                            list(due.get("overdue", []))
                            + list(due.get("today", []))
                            + list(due.get("upcoming", []))
                        ) or list(due.get("items", []))
                except Exception:
                    pass
                return {
                    "type": "knowledge_graph",
                    "entities": entities,
                    "relations": relations,
                    "due_items": due_items,
                }

            return await asyncio.to_thread(_load_knowledge_graph)

        return ...

    async def _ctrl_approvals(self, action: str) -> Any:
        if action == "get_approvals":
            def _load_approvals() -> Dict[str, Any]:
                try:
                    from dataclasses import asdict
                    from nexus_brain.action_policy import ActionRiskClassifier
                    from nexus_brain.approval_store import get_approval_store
                    from nexus_config.runtime_spec import load_runtime_spec

                    store = get_approval_store()
                    mode = "delete_only"
                    try:
                        mode = load_runtime_spec().agents.approval_mode
                    except Exception:
                        pass
                    rows = store.list_pending()
                    if mode in ("delete_only", "auto"):
                        filtered = []
                        for item in rows:
                            atype = str(getattr(item, "action_type", "") or "")
                            tname, _, act = atype.partition(":")
                            if ActionRiskClassifier.requires_approval(
                                tname, act, mode, tool_input=getattr(item, "payload", None)
                            ):
                                filtered.append(asdict(item))
                            else:
                                try:
                                    store.decide(item.id, "auto_expired_non_delete")
                                except Exception:
                                    pass
                        pending = filtered
                    else:
                        pending = [asdict(item) for item in rows]
                    return {"type": "approval_requests", "actions": pending}
                except Exception:
                    return {"type": "approval_requests", "actions": []}

            return await asyncio.to_thread(_load_approvals)

        if action.startswith("approval_decision:"):
            raw_json = action[len("approval_decision:"):].strip()

            def _record_approval() -> Dict[str, Any]:
                try:
                    from dataclasses import asdict
                    from nexus_brain.approval_store import get_approval_store

                    data = json.loads(raw_json) if raw_json else {}
                    action_id = str(data.get("action_id") or "").strip()
                    decision = str(data.get("decision") or "").strip().lower()
                    edited_payload = data.get("payload")
                    store = get_approval_store()
                    if isinstance(edited_payload, dict) and action_id:
                        store.update_payload(action_id, edited_payload)
                    if decision in ("approve", "approved", "yes", "always_allow", "always_approve"):
                        approved, remember = True, decision in ("always_allow", "always_approve")
                    elif decision in ("deny", "denied", "no", "reject"):
                        approved, remember = False, False
                    else:
                        return {"type": "error", "message": f"Invalid approval decision: {decision}"}
                    updated = store.record_decision(action_id, approved, remember=remember)
                    pending = [asdict(item) for item in store.list_pending()]
                    return {
                        "type": "approval_updated",
                        "action_id": action_id,
                        "decision": decision,
                        "action": asdict(updated) if updated else None,
                        "pending": pending,
                    }
                except Exception as exc:
                    logger.warning("approval_decision failed: %s", exc)
                    return {"type": "error", "message": str(exc)}

            return await asyncio.to_thread(_record_approval)

        return ...

    async def _ctrl_live_and_vision(self, action: str, live: Any) -> Any:
        if action == "get_live_status":
            status = self._current_live_status()
            self._push_live_status(status)
            return status

        if action in ("toggle_private_mode", "set_private_mode") or action.startswith("set_private_mode:"):
            if live is None:
                status = {
                    "type": "live_status", "enabled": False, "connected": False,
                    "private_mode": True, "model": "", "vision_enabled": False,
                    "vision_watch": False, "active": False,
                }
                self._private_mode = True
                self._push_live_status(status)
                return status
            raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
            enabled = (
                (raw in ("1", "true", "yes", "on"))
                if raw
                else (not bool(live.private_mode) if action == "toggle_private_mode" else True)
            )
            status = await live.set_private_mode(enabled)
            self._private_mode = bool(status.get("private_mode", enabled))
            self._push_live_status(status)
            self._push_vision_status(False)
            return status

        if action == "toggle_live":
            if live is None:
                return {"type": "live_status", "enabled": False, "connected": False}
            if live.private_mode:
                status = await live.set_private_mode(False)
            elif live.connected:
                await live.stop()
                status = live._status()
            else:
                await live.start()
                status = live._status()
            self._private_mode = bool(status.get("private_mode", False))
            self._push_live_status(status)
            return status

        if action == "screen_vision" or action.startswith("screen_vision:"):
            mode = action.split(":", 1)[1].strip().lower() if ":" in action else "single"
            if live is None or live.private_mode:
                self._push_vision_status(False)
                return {"type": "vision_status", "enabled": False, "reason": "private_mode"}
            if mode == "toggle":
                enabled = await live.set_vision_watch(not bool(getattr(live, "_vision_watch", False)))
            elif mode == "watch":
                enabled = await live.set_vision_watch(True)
            else:
                enabled = await live.send_screen_frame(watch=False)
            self._push_vision_status(bool(enabled))
            return {"type": "vision_status", "enabled": bool(enabled)}

        return ...

    async def _ctrl_routines_and_tasks(self, action: str, live: Any) -> Any:
        if action == "get_routines":
            try:
                from nexus_memory.memory_store import get_memory_store

                rows = get_memory_store().list_routines()
            except Exception:
                rows = []
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_routines_snapshot"):
                ws.send_routines_snapshot(rows)
            return {"type": "routines_snapshot", "routines": rows}

        if action.startswith("run_routine:"):
            raw_payload = action[len("run_routine:"):].strip()
            routine_params: dict = {}
            if raw_payload.startswith("{"):
                parsed = json.loads(raw_payload)
                rname = parsed.get("name", "")
                routine_params = parsed.get("params") or {}
            else:
                rname = raw_payload
            try:
                from nexus_brain.routine_compiler import RoutineRunner

                res = await RoutineRunner().run_routine(rname, **routine_params)
            except Exception as exc:
                res = {"success": False, "error": str(exc)}
            return {"type": "routine_result", "name": rname, **res}

        if action == "get_clocks":
            try:
                from nexus_brain.six_clocks import get_six_clocks

                sc = get_six_clocks()
                summary = sc.summarize(limit=100)
                recent = sc.get_recent(limit=5)
            except Exception:
                summary, recent = {"count": 0, "zero_llm_ratio": 0.0, "verified_ratio": 0.0, "clocks": {}}, []
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_clocks_snapshot"):
                ws.send_clocks_snapshot(summary, recent)
            return {"type": "clocks_snapshot", "summary": summary, "recent": recent}

        if action.startswith("canvas_user_input:"):
            raw_json = action[len("canvas_user_input:"):].strip()
            try:
                parsed = json.loads(raw_json) if raw_json else {}
            except Exception:
                parsed = {}
            if live is not None and live.connected and hasattr(live, "send_text_turn"):
                try:
                    await live.send_text_turn(f"[Canvas User Input] {json.dumps(parsed)}")
                except Exception:
                    pass
            return {"type": "canvas_user_input_ack", "received": parsed}

        return ...

    async def _ctrl_overlay_modes(self, action: str) -> Any:
        if action.startswith("toggle_hands_free"):
            raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
            enabled = raw in ("1", "true", "yes", "on")
            if self._wake_word_daemon:
                fn = getattr(self._wake_word_daemon, "resume" if enabled else "pause", None)
                if callable(fn):
                    fn()
            self._ws_server._enqueue(json.dumps({"type": "hands_free_status", "enabled": enabled}))
            return {"type": "hands_free_status", "enabled": enabled}

        if action == "enroll_voiceprint":
            try:
                from nexus_audio.capture import get_audio_capture

                capture = get_audio_capture()
                if not hasattr(capture, "capture_once"):
                    return {"type": "voiceprint_status", "success": False, "error": "Audio capture unavailable"}
                captured_chunks: list[bytes] = []
                done = threading.Event()
                capture.capture_once(callback=lambda chunk: (captured_chunks.append(chunk), done.set()))
                done.wait(timeout=2.5)
                return {"type": "voiceprint_status", "success": bool(b"".join(captured_chunks))}
            except Exception as exc:
                return {"type": "voiceprint_status", "success": False, "error": str(exc)}

        if action.startswith("toggle_stealth") or action.startswith("set_stealth"):
            raw_flag = action.split(":", 1)[1].strip().lower() if ":" in action else "true"
            enabled = raw_flag in ("1", "true", "yes", "on")
            try:
                from nexus_ui.webview_app import set_stealth_mode

                applied = bool(set_stealth_mode(enabled))
            except Exception:
                applied = False
            broadcast = False
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_stealth_command"):
                try:
                    broadcast = bool(ws.send_stealth_command(enabled))
                except Exception:
                    broadcast = False
            return {"type": "stealth_status", "enabled": enabled, "applied": applied, "broadcast": broadcast}

        if action.startswith("stealth_result:"):
            raw_json = action[len("stealth_result:"):].strip()
            try:
                parsed = json.loads(raw_json) if raw_json else {}
            except Exception:
                parsed = {}
            supported = bool(parsed.get("supported", False))
            enabled = bool(parsed.get("enabled", False))
            reason = parsed.get("reason")
            self._stealth_status = {"supported": supported, "enabled": enabled, "reason": reason}
            return {
                "type": "stealth_status",
                "supported": supported,
                "enabled": enabled,
                "applied": bool(supported and enabled) if enabled else bool(supported),
                "reason": reason,
            }

        return ...

    async def _handle_control(self, action: str) -> Any:
        """Handle overlay control actions (stop TTS, replay TTS, models, Live)."""
        live = getattr(self, "_live_session", None)

        if action == "stop_speaking":
            if live is not None and live.connected:
                live.flush_playback()
                self.set_state("idle")
                return None
            if self._tts_engine:
                try:
                    await self._tts_engine.stop()
                except Exception:
                    pass
            self.set_state("idle")
            return None

        if action.startswith("speak_text:"):
            text = action[len("speak_text:"):].strip()
            if text and self._tts_engine:
                try:
                    ok = await self._tts_engine.say(text)
                    if ok is False:
                        logger.warning("TTS replay did not speak (no audio backend)")
                except Exception as e:
                    logger.warning("TTS replay failed: %s", e)
            return None

        for fn, args in (
            (self._ctrl_knowledge_and_stats, (action,)),
            (self._ctrl_approvals, (action,)),
            (self._ctrl_live_and_vision, (action, live)),
            (self._ctrl_routines_and_tasks, (action, live)),
            (self._ctrl_overlay_modes, (action,)),
        ):
            res = await fn(*args)
            if res is not ...:
                return res
        return None
