"""Turn routing, orchestrator event handlers, and keep-alive monitor mixin for OverlayIntegration."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Dict, List

from nexus_brain.events import AssistantTextFinal, UserMessage

logger = logging.getLogger("nexus.overlay.integration")


class OverlayTurnRouterMixin:
    """Extracted text/voice turn routing and event-bus handlers for OverlayIntegration."""

    def _monitor_loop(self) -> None:
        """
        Keep-alive monitor for Live PCM and local TTS playback completion.
        Re-broadcasts current state every ~5s for reconnecting overlays.
        """
        ticks = 0
        while self._monitor_running:
            try:
                with self._state_lock:
                    cur = self._current_state
                if cur == "speaking":
                    live = getattr(self, "_live_session", None)
                    live_playing = bool(live and live.is_playing())
                    tts_playing = bool(
                        self._tts_engine and self._tts_engine.is_speaking()
                    )
                    if not live_playing and not tts_playing:
                        self.set_state("idle")
                if ticks % 10 == 0:
                    self._ws_server.send_state(self._current_state)
                self._maybe_publish_system_telemetry(ticks)
            except Exception as e:
                logger.debug("Monitor state push error: %s", e)
            ticks += 1
            time.sleep(0.5)

    async def _process_text_input(self, text: str, input_type: str = "text") -> str:
        """Route transcribed or typed text through Gemini Live (when online) or orchestrator."""
        self.on_user_turn_start()
        if not isinstance(text, str) or not text.strip():
            self.set_state("idle")
            return ""
        from nexus_brain.fast_path_router import maybe_handle_fast_path

        fp_reply = await maybe_handle_fast_path(
            text,
            ws_server=self._ws_server,
            state_cb=self.set_state,
            subtitle_cb=self._send_final_subtitle,
        )
        if fp_reply is not None:
            return fp_reply
        live = getattr(self, "_live_session", None)
        if input_type == "text" and live is not None and not live.private_mode and live.connected and self._live_enabled():
            try:
                ok = await self._call_on_live_loop(lambda: live.send_text_turn(text))
                if ok:
                    return ""
            except Exception as exc:
                logger.debug("Live text turn failed, falling back to orchestrator: %s", exc)
        if not self._orchestrator:
            ready_ev = getattr(self, "_ready_event", None)
            if ready_ev is not None:
                await asyncio.to_thread(ready_ev.wait, 15.0)
        if not self._orchestrator:
            self._ws_server.send_message("system", "NEXUS core is still initializing or failed to start; please retry.")
            self.set_state("error")
            return ""
        logger.debug("Handoff[bridge->orchestrator] forwarding %d chars", len(text.strip()))
        if self._tts_engine and self._tts_engine.is_speaking():
            try:
                await self._tts_engine.stop()
            except Exception:
                pass
        try:
            history = getattr(self, "_chat_history", None)
            if history is None:
                history = []
                self._chat_history = history
            thread_id = getattr(self, "_thread_id", "overlay-main")
            session_ctx = {"history": list(history[-12:]), "thread_id": thread_id}
            result = await self._orchestrator.run(
                text, session_context=session_ctx, input_type=input_type
            )
            final_resp = result.get("final_response", "") if isinstance(result, dict) else ""
            if text.strip():
                history.append({"role": "user", "content": text})
            if final_resp:
                history.append({"role": "assistant", "content": final_resp})
                self._send_final_subtitle(final_resp)
            if len(history) > 24:
                del history[:-24]
            return final_resp
        except Exception as e:
            logger.error("Overlay: submit text to orchestrator failed: %s", e, exc_info=True)
            self._ws_server.send_message("system", f"Request failed: {e}")
            self.set_state("error")
            return ""

    async def _on_assistant_delta(self, event) -> None:
        text = str(getattr(event, "content", "") or "")
        is_first = bool(getattr(event, "is_first", False))
        if not text and not is_first:
            return
        try:
            from nexus_brain.orchestrator import contains_tool_leak

            if contains_tool_leak(text):
                return
        except Exception:
            pass
        self._ws_server.send_subtitle_delta(text, reset=is_first)

    async def _on_ui_state_change(self, event) -> None:
        raw_state = getattr(event, "state", None)
        val = raw_state.value if hasattr(raw_state, "value") else str(raw_state or "").lower()
        if val == "speaking":
            self._speaking_started_at = time.monotonic()
            self.set_state("speaking")
        elif val == "thinking":
            self.set_state("thinking")
        elif val == "listening":
            self.set_state("listening")
        elif val == "error":
            self.set_state("error")
        elif val == "idle":
            if not (
                self._tts_engine
                and callable(getattr(self._tts_engine, "is_speaking", None))
                and self._tts_engine.is_speaking()
            ):
                self.set_state("idle")

    async def _on_assistant_final(self, event: AssistantTextFinal) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        cleaned = self._sanitize_for_chat(text)
        if not cleaned:
            return
        self._ws_server.send_message("assistant", cleaned)
        self._send_final_subtitle(cleaned)

    async def _on_user_message(self, event: UserMessage) -> None:
        text = (getattr(event, "content", "") or "").strip()
        if not text:
            return
        source = getattr(event, "source", "text")
        self._ws_server.send_message("user", text, source=source)

    async def _on_tool_call(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            arguments = getattr(event, "arguments", {}) or {}
            action = str(arguments.get("action") or "") if isinstance(arguments, dict) else ""
            self._ws_server.send_tool_event(
                tool_name, "running", action=action, is_ui=bool(getattr(event, "is_ui", False))
            )
            sources = [{"kind": "tool", "name": tool_name, "status": "reading"}]

            def _knowledge_sources() -> List[Dict[str, str]]:
                result: List[Dict[str, str]] = []
                try:
                    from nexus_memory.knowledge_graph import get_knowledge_graph

                    graph = get_knowledge_graph()
                    count = graph.entity_count()
                    if count > 0:
                        result.append(
                            {
                                "kind": "knowledge_graph",
                                "name": f"KG ({count} nodes)",
                                "status": "active",
                            }
                        )
                except Exception:
                    pass
                return result

            try:
                sources.extend(await asyncio.to_thread(_knowledge_sources))
            except Exception:
                pass
            self._ws_server.send_context_constellation(sources)

    async def _on_tool_result(self, event) -> None:
        tool_name = getattr(event, "tool_name", "")
        if tool_name:
            status = "success" if getattr(event, "success", False) else "error"
            dur = getattr(event, "duration_ms", None)
            self._ws_server.send_tool_event(tool_name, status, duration_ms=dur)

            try:
                if tool_name in ("approval_guard", "email_client"):
                    def _pending_approvals() -> List[Dict[str, Any]]:
                        from dataclasses import asdict
                        from nexus_brain.approval_store import get_approval_store

                        return [
                            asdict(action)
                            for action in get_approval_store().list_pending()
                        ]

                    for act in await asyncio.to_thread(_pending_approvals):
                        self._ws_server.send_approval_request(act)
            except Exception:
                pass

            try:
                preview = str(getattr(event, "result", "") or "")
                if preview and preview.strip().startswith("{"):
                    parsed = json.loads(preview)
                    if isinstance(parsed, dict):
                        requires_approval = parsed.get("requires_approval")
                        action_id = parsed.get("action_id")
                        risk = parsed.get("risk")
                        if requires_approval and action_id and risk == "DESTRUCTIVE_OR_EXTERNAL":
                            self._ws_server._enqueue(
                                json.dumps({
                                    "type": "approval_diff_card",
                                    "action_id": action_id,
                                    "risk": risk,
                                    "description": f"Pending approval: {tool_name}",
                                    "payload": getattr(event, "tool_args", {}),
                                    "timestamp": time.time(),
                                })
                            )
            except Exception:
                pass

            try:
                preview = str(getattr(event, "result", "") or "")
                if tool_name in ("screen_probe", "desktop_automation") and preview:
                    parsed = json.loads(preview) if preview.strip().startswith("{") else {}
                    res = parsed.get("result") if isinstance(parsed, dict) else None
                    if isinstance(res, dict) and isinstance(res.get("matches"), list) and res["matches"]:
                        m0 = res["matches"][0]
                        if "cx" in m0 and "cy" in m0:
                            self._ws_server.send_ui_pointer(
                                int(m0["cx"]),
                                int(m0["cy"]),
                                label=str(m0.get("text", "Target")),
                            )
            except Exception:
                pass

    def on_user_turn_start(self) -> None:
        """
        Called when an explicit user voice/text turn begins.
        Resets AutomationGuard abort event so double-Escape can be used again.
        """
        try:
            from nexus_tools.automation_guard import get_automation_guard
            get_automation_guard().reset_abort()
            logger.debug("AutomationGuard abort reset at user turn start")
        except Exception:
            pass

    def on_guard_alert(self, message: str, level: str = "warning") -> None:
        """Emit AutomationGuard status alert to HUD."""
        if hasattr(self._ws_server, "send_status_alert"):
            self._ws_server.send_status_alert(message, level)
        else:
            self._ws_server._enqueue(
                json.dumps({
                    "type": "status_alert",
                    "message": message,
                    "level": level,
                    "timestamp": time.time(),
                })
            )
