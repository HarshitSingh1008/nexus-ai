"""Inbound Gemini Live stream, disconnect/rollover, message handling, and memory mixin."""

from __future__ import annotations

import asyncio
import logging
import os
import time
from typing import Any, Optional

logger = logging.getLogger("nexus.live")


class LiveRolloverMixin:
    """Extracted stream receive loop, go_away/disconnect handling, and transcription dispatch."""

    async def _receive_loop(self) -> None:
        try:
            await self._receive_messages()
        except asyncio.CancelledError:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live receive loop was cancelled unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await asyncio.shield(self._handle_disconnect(reason))
            raise
        except Exception as exc:
            logger.warning("Gemini Live receive loop exited unexpectedly: %s", exc)
            if self._running and self._session is not None:
                await self._handle_disconnect(exc)
        finally:
            if self._running and self._session is not None:
                reason = RuntimeError("Gemini Live receive loop exited unexpectedly")
                logger.warning("%s; dropping session for reconnect", reason)
                await self._handle_disconnect(reason)

    async def _receive_messages(self) -> None:
        """Consume messages across turns until disconnect or go_away."""
        empty_receives = 0
        while self._running and self._session is not None:
            session = self._session
            received = 0
            turn_completed = False
            try:
                async for message in session.receive():
                    if not self._running or self._session is not session:
                        return
                    if getattr(message, "go_away", None):
                        go_away = getattr(message, "go_away", None)
                        time_left = getattr(go_away, "time_left", None)
                        logger.warning("Gemini Live go_away time_left=%s", time_left)
                        reason = RuntimeError(
                            "Gemini Live server sent go_away; session is closing"
                        )
                        self._emit_error(str(reason))
                        try:
                            await asyncio.sleep(min(5.0, 5.0))
                        except asyncio.CancelledError:
                            raise
                        await self._handle_disconnect(reason)
                        return
                    received += 1
                    await self._handle_message(message)
                    content = getattr(message, "server_content", None)
                    turn_completed = turn_completed or bool(
                        getattr(content, "turn_complete", False)
                    )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                if not self._running or self._session is not session:
                    return
                if self._is_receive_disconnect_error(exc):
                    self._emit_error(f"Live stream disconnected: {exc}")
                    await self._handle_disconnect(exc)
                    return
                self._emit_error(f"Live receive hiccup; keeping session open: {exc}")
                await asyncio.sleep(0.05)
                continue
            else:
                if not self._running or self._session is not session:
                    return
                if received == 0:
                    empty_receives += 1
                    if empty_receives >= 3:
                        reason = RuntimeError(
                            "Gemini Live receive iterator ended without messages "
                            "three times; treating the socket as closed"
                        )
                        self._emit_error(str(reason))
                        await self._handle_disconnect(reason)
                        return
                else:
                    empty_receives = 0
                    if turn_completed:
                        logger.debug("Gemini Live turn completed; keeping session open")
            if received == 0:
                await asyncio.sleep(0.05)

    async def _handle_disconnect(self, reason: Optional[BaseException] = None) -> None:
        """Close a dead Live session and mark it disconnected for auto-reconnect."""
        async with self._connect_lock:
            self._cancel_thinking_watchdog()
            if reason is not None and self._is_invalid_resumption_error(reason):
                self._resumption_handle = None
            self._activity_active = False
            self._auto_stop_on_silence = False
            self._setup_ready.clear()
            self._output_turn_started = False
            self._video_session_started_at = None
            for call_id, task in list(self._tool_tasks.items()):
                if not task.done():
                    task.cancel()
                tool_name = self._tool_call_names.get(call_id, "tool")
                self._emit("on_tool_event", tool_name, "cancelled", None)
            self._tool_tasks.clear()
            self._tool_call_names.clear()
            self.flush_playback()
            await self._close_session()
            self._set_state("idle")
            if reason is not None:
                logger.debug("Gemini Live session released: %s", reason)
            self._emit_status()

    async def _handle_message(self, message: Any) -> None:
        if message is None:
            return
        self._last_server_message_at = time.monotonic()
        if getattr(message, "setup_complete", None):
            self._setup_ready.set()
            self._video_session_started_at = time.monotonic()
            self._set_state("idle")

        cancellation = getattr(message, "tool_call_cancellation", None)
        if cancellation:
            await self._handle_tool_cancellation(cancellation)

        tool_call = getattr(message, "tool_call", None)
        calls = list(getattr(tool_call, "function_calls", None) or [])
        if calls:
            self._cancel_thinking_watchdog()
            await self._dispatch_tool_calls(calls)

        resumption = getattr(message, "session_resumption_update", None)
        if resumption:
            handle = getattr(resumption, "new_handle", None)
            if handle:
                self._resumption_handle = handle

        content = getattr(message, "server_content", None)
        if not content:
            return

        if getattr(content, "interrupted", False):
            self._cancel_thinking_watchdog()
            self.flush_playback()
            self._set_state("idle")
            return

        has_output_transcription = self._handle_transcriptions(content)
        if has_output_transcription:
            self._cancel_thinking_watchdog()

        model_turn = getattr(content, "model_turn", None)
        for part in list(getattr(model_turn, "parts", None) or []):
            inline = getattr(part, "inline_data", None)
            data = getattr(inline, "data", None) if inline else None
            if data:
                self._cancel_thinking_watchdog()
                self.enqueue_audio(bytes(data))
            text = getattr(part, "text", None)
            if text and not has_output_transcription:
                self._assistant_text += text

        if getattr(content, "turn_complete", False):
            self._cancel_thinking_watchdog()
            self._output_turn_started = False
            self._verifier_task = asyncio.create_task(self._finalize_or_nudge_turn())

    async def _finalize_or_nudge_turn(self) -> None:
        from nexus_brain.completion_verifier import maybe_nudge_session_completion
        if await maybe_nudge_session_completion(self):
            return
        if self._running:
            self._mark_output_turn_complete()
            self._schedule_memory_extraction()

    def _handle_transcriptions(self, content: Any) -> bool:
        input_tx = getattr(content, "input_transcription", None)
        interim_tx = getattr(content, "interim_input_transcription", None)
        tx = input_tx or interim_tx
        text = str(getattr(tx, "text", "") or "")
        if text and text != self._last_input_transcript:
            if not self._user_text:
                from nexus_tools.loop_guard import get_loop_guard
                get_loop_guard().reset_turn()
                self._current_user_prompt = ""
                self._turn_tool_history.clear()
                self._turn_nudge_count = 0
            self._last_input_transcript = text
            if input_tx is not None:
                self._user_text += text
                self._current_user_prompt = self._user_text
            self._emit("on_user_transcript", text)
            try:
                from nexus_memory.memory_store import get_memory_store
                get_memory_store().log_session_event("user", text)
            except Exception:
                pass

        output_tx = getattr(content, "output_transcription", None)
        text = str(getattr(output_tx, "text", "") or "")
        has_output_transcription = bool(text)
        if text:
            reset = not self._output_turn_started
            self._output_turn_started = True
            self._assistant_text += text
            self._emit("on_subtitle_delta", text, reset)
            try:
                from nexus_memory.memory_store import get_memory_store
                get_memory_store().log_session_event("assistant", text)
            except Exception:
                pass
            self._set_state("speaking")
        return has_output_transcription

    def _schedule_memory_extraction(self) -> None:
        user = self._user_text.strip()
        assistant = self._assistant_text.strip()
        self._user_text = ""
        self._assistant_text = ""
        self._last_input_transcript = ""
        if not user and not assistant:
            return
        try:
            task = asyncio.create_task(
                self._extract_memory(user, assistant), name="nexus-live-memory"
            )
            self._memory_tasks.add(task)
            task.add_done_callback(self._memory_tasks.discard)
        except RuntimeError:  # pragma: no cover - no running loop
            pass

    async def _extract_memory(self, user: str, assistant: str) -> None:
        try:
            u_clean = (user or "").strip()
            if len(u_clean) < 20 or os.environ.get("NEXUS_LIVE_BG_MEMORY", "0") != "1":
                return
            u_low = u_clean.lower()
            _FACT_SIGNALS = ("my ", "i am ", "i'm ", "i live", "i like", "i prefer", "remember", "call me", "work at", "study ", "my name")
            if not any(sig in u_low for sig in _FACT_SIGNALS):
                return
            now = time.monotonic()
            if now - getattr(self, "_last_memory_extract_at", 0.0) < 30.0:
                return
            self._last_memory_extract_at = now
            from nexus_memory.fact_extractor import FactExtractor
            from nexus_memory.user_profile import get_user_profile
            facts = await FactExtractor().extract_async(user, assistant)
            if facts:
                profile = get_user_profile()
                for fact in facts[:10]:
                    await asyncio.to_thread(profile.remember, fact)
        except Exception as exc:
            logger.debug("Live memory extraction skipped: %s", exc)
