"""NEXUS AI v4.0 — Modular overlay control-plane handlers (OverlayControlMixin)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
from typing import Any, Dict

logger = logging.getLogger("nexus.overlay.integration")

_HUD_THEME_BORDER_COLORS = {
    "cyber_cobalt": "#38BDF8",
    "crimson_sovereign": "#F43F5E",
    "stealth_obsidian": "#E4E4E7",
}


_HUD_THEME_ALIASES = {
    "cyber_cobalt": "cyber_cobalt",
    "crimson_sovereign": "crimson_sovereign",
    "stealth_obsidian": "stealth_obsidian",
    "obsidian_crimson": "crimson_sovereign",
    "stealth_monochrome": "stealth_obsidian",
    "tinted_frost": "cyber_cobalt",
}


def normalize_hud_theme(theme: Any) -> str:
    return _HUD_THEME_ALIASES.get(str(theme or "").strip().lower(), "cyber_cobalt")


def build_mcp_catalog_payload(hub: Any) -> Dict[str, Any]:
    """Summarize lazy MCP readiness without connecting to any server."""
    catalog = hub.list_catalog()
    servers = catalog.get("servers", []) if isinstance(catalog, dict) else []
    safe_servers = []
    for server in servers:
        if not isinstance(server, dict):
            continue
        name = str(server.get("name") or server.get("id") or "unknown")
        safe_servers.append(
            {
                "id": str(server.get("id") or name),
                "name": name,
                "status": str(server.get("status") or "unknown"),
                "transport": str(server.get("transport") or "unknown"),
            }
        )
    return {
        "ready_count": sum(server["status"] in ("ready", "running") for server in safe_servers),
        "total_count": len(safe_servers),
        "servers": safe_servers,
    }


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
        async def _on_live_loop(coro_factory) -> Any:
            live_loop = getattr(live, "_running_loop", None) or getattr(self, "_main_loop", None)
            cur_loop = asyncio.get_running_loop()
            if live_loop is not None and live_loop.is_running() and live_loop is not cur_loop:
                return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro_factory(), live_loop))
            return await coro_factory()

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
            status = await _on_live_loop(lambda: live.set_private_mode(enabled))
            self._private_mode = bool(status.get("private_mode", enabled))
            self._push_live_status(status)
            self._push_vision_status(False)
            return status

        if action == "toggle_live":
            if live is None:
                return {"type": "live_status", "enabled": False, "connected": False}
            if live.private_mode:
                status = await _on_live_loop(lambda: live.set_private_mode(False))
            elif live.connected:
                await _on_live_loop(live.stop)
                status = live._status()
            else:
                await _on_live_loop(live.start)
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
                enabled = await _on_live_loop(lambda: live.set_vision_watch(not bool(getattr(live, "_vision_watch", False))))
            elif mode == "watch":
                enabled = await _on_live_loop(lambda: live.set_vision_watch(True))
            else:
                enabled = await _on_live_loop(lambda: live.send_screen_frame(watch=False))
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

    async def _ctrl_sovereign_hud(self, action: str, live: Any) -> Any:
        from pathlib import Path
        from nexus_brain.live_audio_output import LiveAudioOutput, list_output_devices, select_best_output_device

        cfg_path = Path.home() / ".nexus_ai" / "overlay_config.json"
        def _read_cfg() -> Dict[str, Any]:
            try:
                return json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("HUD config read failed: %s", exc)
                return {}

        def _write_cfg(patch: Dict[str, Any]) -> Dict[str, Any]:
            cur = _read_cfg()
            cur.update(patch)
            try:
                cfg_path.write_text(json.dumps(cur, indent=2), encoding="utf-8")
            except OSError as exc:
                logger.error("HUD config persistence failed: %s", exc)
                raise
            return cur

        audio_out = getattr(live, "_audio_out", None) if live is not None else None

        if action.startswith("set_subtitles_enabled:"):
            raw_enabled = action.split(":", 1)[1].strip().lower()
            enabled = raw_enabled in ("1", "true", "yes", "on")
            self._ws_server.set_subtitles_enabled(enabled)
            return {"type": "subtitle_preference", "enabled": enabled}

        if action in ("get_hud_telemetry", "request_status"):
            def _collect() -> Dict[str, Any]:
                cfg = _read_cfg()
                devs = list_output_devices()
                idx, name, api, sr, _ch = select_best_output_device(cfg.get("audio_output_device"))
                key_info = {
                    "slot_count": 0, "active_slot": 0, "env_names": [],
                    "total_slots": 0, "healthy_slots": 0, "slots": [],
                }
                try:
                    from nexus_brain.api_key_pool import get_api_key_pool
                    pool = get_api_key_pool()
                    slot, _ = pool.get_active_key()
                    total_slots = pool.slot_count()
                    slots = [
                        {
                            "slot": current_slot,
                            "state": "healthy" if pool.is_slot_model_available(current_slot) else "cooldown",
                        }
                        for current_slot in range(1, total_slots + 1)
                    ]
                    key_info = {
                        "slot_count": total_slots,
                        "active_slot": slot,
                        "env_names": pool.detected_env_names(),
                        "total_slots": total_slots,
                        "healthy_slots": sum(item["state"] == "healthy" for item in slots),
                        "slots": slots,
                    }
                except Exception as exc:
                    logger.warning("API key pool telemetry unavailable: %s", exc)
                mcp_info = {"ready": 0, "total": 0, "ready_count": 0, "total_count": 0, "servers": [], "error": "catalog_unavailable"}
                try:
                    from nexus_tools.mcp_hub import get_mcp_hub
                    mcp_info = build_mcp_catalog_payload(get_mcp_hub())
                    mcp_info.update(ready=mcp_info["ready_count"], total=mcp_info["total_count"])
                except Exception as exc:
                    logger.warning("MCP catalog telemetry unavailable: %s", exc)
                return {
                    "type": "hud_telemetry",
                    "audio_devices": devs,
                    "active_audio_device": {"index": idx, "name": name, "hostapi": api, "sample_rate": sr},
                    "speaker_muted": bool(getattr(audio_out, "muted", False) or getattr(live, "_speaker_muted", False)),
                    "mic_muted": bool(getattr(live, "_mic_muted", False)),
                    "key_pool": key_info,
                    "mcp_hub": mcp_info,
                    "hud_config": {
                        "theme": normalize_hud_theme(cfg.get("hud_theme")),
                        "cursor_mode": cfg.get("cursor_mode", "agent_cursor"),
                        "cursor_speed": cfg.get("cursor_speed", "balanced"),
                        "cursor_accent": cfg.get("cursor_accent", "sovereign_crimson"),
                    },
                    "phone_remote": bool(getattr(self, "_phone_remote", None)),
                }
            return await asyncio.to_thread(_collect)

        if action.startswith("set_audio_device:"):
            dev_id = action[len("set_audio_device:"):].strip()
            target = audio_out or LiveAudioOutput()
            res = await asyncio.to_thread(target.set_output_device, int(dev_id) if dev_id.isdigit() else dev_id)
            return {"type": "audio_device_updated", **res}

        if action == "test_voice":
            target = audio_out or LiveAudioOutput()
            ok = await asyncio.to_thread(target.play_test_chime)
            return {"type": "voice_test_result", "ok": bool(ok)}

        if action == "toggle_speaker_mute" or action.startswith("set_speaker_mute:"):
            cur = bool(getattr(audio_out, "muted", False) or getattr(live, "_speaker_muted", False))
            muted = (action.split(":", 1)[1].strip().lower() in ("1", "true", "yes")) if ":" in action else (not cur)
            if audio_out is not None:
                audio_out.muted = muted
                if muted:
                    audio_out.flush()
            if live is not None:
                live._speaker_muted = muted
            return {"type": "speaker_mute_status", "muted": muted}

        if action == "toggle_mic_mute" or action.startswith("set_mic_mute:"):
            if live is not None and hasattr(live, "set_mic_muted"):
                cur = bool(getattr(live, "_mic_muted", False))
                muted = (action.split(":", 1)[1].strip().lower() in ("1", "true", "yes")) if ":" in action else (not cur)
                res = live.set_mic_muted(muted)
                return {"type": "mic_mute_status", "muted": bool(res.get("mic_muted", muted))}
            return {"type": "mic_mute_status", "muted": False}

        if action.startswith("set_hud_config:"):
            raw = action[len("set_hud_config:"):].strip()
            try:
                patch = json.loads(raw) if raw else {}
            except Exception:
                patch = {}
            cfg_patch: Dict[str, Any] = {}
            if "theme" in patch:
                cfg_patch["hud_theme"] = normalize_hud_theme(patch["theme"])
            if "cursor_mode" in patch:
                cfg_patch["cursor_mode"] = str(patch["cursor_mode"])
            if "cursor_speed" in patch:
                sp = str(patch["cursor_speed"]).lower()
                cfg_patch["cursor_speed"] = "deliberate" if sp == "slow" else sp
            if "cursor_accent" in patch:
                cfg_patch["cursor_accent"] = str(patch["cursor_accent"])
            saved = _write_cfg(cfg_patch)
            try:
                from nexus_ui.agent_cursor import get_agent_cursor
                cursor = get_agent_cursor()
                cursor.apply_hud_config(
                    cursor_mode=saved.get("cursor_mode"),
                    cursor_speed=saved.get("cursor_speed"),
                    cursor_accent=saved.get("cursor_accent"),
                )
                if "theme" in patch:
                    cursor.update_caption_style(border_color=_HUD_THEME_BORDER_COLORS[saved["hud_theme"]])
            except Exception as exc:
                logger.warning("HUD cursor config update failed: %s", exc)
            return {
                "type": "hud_config_updated",
                "hud_config": {
                    "theme": normalize_hud_theme(saved.get("hud_theme")),
                    "cursor_mode": saved.get("cursor_mode", "agent_cursor"),
                    "cursor_speed": saved.get("cursor_speed", "balanced"),
                    "cursor_accent": saved.get("cursor_accent", "sovereign_crimson"),
                },
            }

        if action.startswith("steer_turn:"):
            steer_txt = action[len("steer_turn:"):].strip()
            if steer_txt:
                try:
                    from nexus_tools.brain_steer import push_steer_interrupt
                    push_steer_interrupt(steer_txt)
                except Exception:
                    pass
            return {"type": "steer_ack", "text": steer_txt}

        if action in ("toggle_listen", "start_listening", "stop_listening"):
            mic_fn = getattr(self, "_handle_mic_toggle", None)
            if callable(mic_fn):
                cmd = "mic_stop" if action == "stop_listening" else ("mic_start" if action == "start_listening" else "mic_toggle")
                await mic_fn(cmd)
            return {"type": "listen_toggled", "state": getattr(self, "_current_state", "idle")}

        if action == "toggle_delete_gate":
            cfg = _read_cfg()
            next_enabled = not bool(cfg.get("delete_gate_enabled", True))
            _write_cfg({"delete_gate_enabled": next_enabled})
            try:
                from nexus_config.runtime_spec import load_runtime_spec
                load_runtime_spec().agents.approval_mode = "delete_only" if next_enabled else "auto"
            except Exception:
                pass
            return {"type": "delete_gate_status", "enabled": next_enabled}

        if action == "ink_guide":
            try:
                from nexus_ui.agent_cursor import get_agent_cursor
                cur = get_agent_cursor()
                cur.set_mode_border("ink")
                cur.show_thought_pill("Ink Tutor Active — Ask me to circle or guide", duration_s=3.5)
            except Exception:
                pass
            return {"type": "ink_guide_status", "active": True}

        if action == "checkpoint_save":
            cp_id = "ready"
            try:
                from nexus_memory.undo_journal import get_undo_journal
                cp_id = str(get_undo_journal().record("checkpoint", {"source": "sovereign_cockpit"}))
            except Exception:
                pass
            ws = getattr(self, "_ws_server", None)
            if ws is not None and hasattr(ws, "send_tool_event"):
                ws.send_tool_event("checkpoint", "success", 1.0, action=f"saved:{cp_id}")
            return {"type": "checkpoint_saved", "id": cp_id}

        if action == "emergency_stop":
            try:
                from nexus_tools.automation_guard import request_abort
                request_abort()
            except Exception:
                pass
            if live is not None:
                live.flush_playback()
            try:
                from nexus_ui.agent_cursor import get_agent_cursor
                get_agent_cursor().hard_stop()
            except Exception:
                pass
            self.set_state("idle")
            return {"type": "emergency_stop_ack"}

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
            (self._ctrl_sovereign_hud, (action, live)),
        ):
            res = await fn(*args)
            if res is not ...:
                return res
        return None
