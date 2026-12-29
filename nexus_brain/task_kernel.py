"""Persistent, parallel TaskKernel layers for long-running local work."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import threading
import uuid
import inspect
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, Optional

from nexus_memory.memory_store import get_memory_store

logger = logging.getLogger("nexus.task_kernel")
_OVERLAY_INTEGRATION_CACHE = None
_OVERLAY_BROADCAST_ENABLED = False


def set_task_kernel_broadcast_enabled(enabled: bool) -> None:
    global _OVERLAY_BROADCAST_ENABLED
    _OVERLAY_BROADCAST_ENABLED = bool(enabled)


class ResourceType(str, Enum):
    HEADLESS = "headless"
    GUI = "gui"


@dataclass
class LayerAnnouncement:
    task_id: str
    summary: str
    status: str


class TaskKernel:
    _instance: Optional["TaskKernel"] = None

    def __new__(cls) -> "TaskKernel":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self.memory = get_memory_store()
        self.gui_lock = asyncio.Lock()
        self.audio_queue: asyncio.Queue[LayerAnnouncement] = asyncio.Queue()
        self._gui_loop = None
        self._user_busy = False
        self._tasks: Dict[str, asyncio.Task] = {}
        self._pause_events: Dict[str, asyncio.Event] = {}
        self._cancel_events: Dict[str, asyncio.Event] = {}
        self._audio_task: Optional[asyncio.Task] = None
        self._initialized = True

    def set_user_busy(self, busy: bool) -> None:
        self._user_busy = bool(busy)

    def _broadcast(self, payload: Dict[str, Any]) -> None:
        if not _OVERLAY_BROADCAST_ENABLED:
            return
        try:
            global _OVERLAY_INTEGRATION_CACHE
            if _OVERLAY_INTEGRATION_CACHE is None:
                from nexus_overlay.core_integration import get_overlay_integration
                _OVERLAY_INTEGRATION_CACHE = get_overlay_integration()
            integration = _OVERLAY_INTEGRATION_CACHE
            ws = getattr(integration, "_ws_server", None)
            if ws and hasattr(ws, "send_layers_snapshot"):
                ws.send_layers_snapshot(self.list_layers(include_finished=True))
            if ws and hasattr(ws, "send_json"):
                ws.send_json(payload)
            elif ws and hasattr(ws, "_enqueue"):
                ws._enqueue(json.dumps(payload))
        except Exception as exc:
            logger.debug("Layer HUD broadcast skipped: %s", exc)

    def _log_scratch(self, task_id: str, event: Dict[str, Any]) -> None:
        try:
            self.memory.log_session_event("task", json.dumps({"task_id": task_id, **event}, ensure_ascii=False))
        except Exception:
            pass

    def spawn_headless_thinking_layer(
        self,
        title: str,
        prompt: str,
        *,
        vision_enabled: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Spawn a non-blocking headless ThinkingExecutor background layer on TaskKernel."""
        async def _bg_worker(_meta: Dict[str, Any]) -> Dict[str, Any]:
            if not vision_enabled:
                try:
                    from nexus_brain.provider_failover import get_provider_failover_router

                    fb = await asyncio.to_thread(
                        get_provider_failover_router().chat_completion,
                        "background_subagent",
                        [{"role": "user", "content": prompt}],
                        has_images=False,
                    )
                    if fb.get("success") and fb.get("text"):
                        return {"summary": str(fb["text"])[:400], **fb}
                except Exception:
                    pass
            from nexus_brain.thinking_executor import ThinkingExecutor
            res = await ThinkingExecutor().run(prompt, vision_enabled=vision_enabled)
            return {"summary": str(res.get("text") or "Completed")[:400], **res}

        return self.spawn_layer(title, ResourceType.HEADLESS, _bg_worker, metadata=metadata)

    def spawn_layer(
        self,
        title: str,
        resource_type: ResourceType | str,
        worker_fn: Callable[..., Any],
        *,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        lane = ResourceType(resource_type)
        task_id = str(uuid.uuid4())
        now = time.time()
        self.memory.upsert_task(task_id, title, lane.value, "QUEUED", summary="")
        self._pause_events[task_id] = asyncio.Event()
        self._cancel_events[task_id] = asyncio.Event()
        self._log_scratch(task_id, {"event": "layer_spawn", "title": title, "resource_type": lane.value, "metadata": metadata or {}, "ts": now})
        coro = self._run_layer(task_id, title, lane, worker_fn, metadata or {})
        try:
            task = asyncio.create_task(coro, name=f"nexus-layer-{task_id}")
            self._tasks[task_id] = task
            task.add_done_callback(lambda _t, key=task_id: self._tasks.pop(key, None))
        except RuntimeError:
            coro.close()
            def _run_offloop() -> None:
                asyncio.run(self._run_layer(task_id, title, lane, worker_fn, metadata or {}))
            thread = threading.Thread(target=_run_offloop, daemon=True, name=f"nexus-layer-{task_id}")
            self._tasks[task_id] = thread
            thread.start()
        self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
        return task_id

    async def _run_layer(self, task_id: str, title: str, lane: ResourceType, worker_fn: Callable[..., Any], metadata: Dict[str, Any]) -> Any:
        cancel_event = self._cancel_events[task_id]
        pause_event = self._pause_events[task_id]
        if lane == ResourceType.GUI:
            active_loop = asyncio.get_running_loop()
            if getattr(self, "_gui_loop", None) is not active_loop:
                self._gui_loop = active_loop
                self.gui_lock = asyncio.Lock()
        try:
            self.memory.upsert_task(task_id, title, lane.value, "RUNNING")
            self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})

            async def guarded_worker():
                async def invoke_worker():
                    try:
                        sig = inspect.signature(worker_fn)
                        params = list(sig.parameters)
                        kwargs = {}
                        if "metadata" in params:
                            kwargs["metadata"] = metadata
                        if "cancel_event" in params:
                            kwargs["cancel_event"] = cancel_event
                        if "pause_event" in params:
                            kwargs["pause_event"] = pause_event
                        if "task_id" in params:
                            kwargs["task_id"] = task_id
                        args = [] if kwargs else [metadata]
                        if asyncio.iscoroutinefunction(worker_fn):
                            return await worker_fn(*args, **kwargs)
                        return await asyncio.to_thread(worker_fn, *args, **kwargs)
                    except (TypeError, ValueError):
                        if asyncio.iscoroutinefunction(worker_fn):
                            return await worker_fn(metadata)
                        return await asyncio.to_thread(worker_fn, metadata)

                if lane == ResourceType.GUI:
                    async with self.gui_lock:
                        from nexus_tools.automation_guard import guard_check_yield
                        while guard_check_yield() and not cancel_event.is_set():
                            await asyncio.sleep(0.1)
                        while pause_event.is_set() and not cancel_event.is_set():
                            await asyncio.sleep(0.05)
                        if cancel_event.is_set():
                            raise asyncio.CancelledError
                        return await invoke_worker()
                while pause_event.is_set() and not cancel_event.is_set():
                    await asyncio.sleep(0.05)
                if cancel_event.is_set():
                    raise asyncio.CancelledError
                return await invoke_worker()

            output = await guarded_worker()
            if isinstance(output, str):
                try:
                    parsed = json.loads(output)
                    summary = parsed.get("summary") if isinstance(parsed, dict) else output
                except Exception:
                    summary = output
            elif isinstance(output, dict):
                summary = str(output.get("summary") or output.get("result") or json.dumps(output, ensure_ascii=False)[:500])
            else:
                summary = str(output or "")[:500]
            summary = " ".join(summary.split())[:500]
            self.memory.upsert_task(task_id, title, lane.value, "DONE", summary=summary)
            self._log_scratch(task_id, {"event": "layer_done", "output": output})
            layer = self.memory.get_task(task_id)
            self._broadcast({"type": "layer_update", "layer": layer})
            await self.audio_queue.put(LayerAnnouncement(task_id, summary or f"{title} completed", "DONE"))
            return output
        except asyncio.CancelledError:
            self.memory.upsert_task(task_id, title, lane.value, "CANCELLED", error="Cancelled")
            self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
            raise
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            self.memory.upsert_task(task_id, title, lane.value, "FAILED", error=error)
            self._log_scratch(task_id, {"event": "layer_failed", "error": error})
            self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
            await self.audio_queue.put(LayerAnnouncement(task_id, f"{title} failed: {error}", "FAILED"))
            return None

    def pause_layer(self, task_id: str) -> bool:
        event = self._pause_events.get(task_id)
        if event:
            event.set()
            task = self.memory.get_task(task_id)
            if task:
                self.memory.upsert_task(task_id, task["title"], task["resource_type"], "PAUSED", summary=task.get("summary", ""))
                self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
            return True
        return False

    def resume_layer(self, task_id: str) -> bool:
        event = self._pause_events.get(task_id)
        if event:
            event.clear()
            task = self.memory.get_task(task_id)
            if task:
                self.memory.upsert_task(task_id, task["title"], task["resource_type"], "RUNNING", summary=task.get("summary", ""))
                self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
            return True
        return False

    def cancel_layer(self, task_id: str) -> bool:
        event = self._cancel_events.get(task_id)
        task = self._tasks.get(task_id)
        if event:
            event.set()
        if task:
            if hasattr(task, "cancel"):
                task.cancel()
            return True
        return False

    def list_layers(self, include_finished: bool = True) -> list[Dict[str, Any]]:
        if include_finished:
            return self.memory.recall_tasks(limit=100)
        return self.memory.get_active_tasks()

    async def recover_crashed_layers(self) -> int:
        count = 0
        for task in self.memory.get_active_tasks():
            if task["status"] in ("QUEUED", "RUNNING", "WATCHING", "PAUSED"):
                self.memory.upsert_task(task["task_id"], task["title"], task["resource_type"], "FAILED", summary="", error="Recovered after process restart")
                count += 1
        return count

    async def audio_bus_loop(self) -> None:
        while True:
            announcement = await self.audio_queue.get()
            try:
                self.audio_queue.task_done()
            except Exception:
                pass
            while self._user_busy:
                await asyncio.sleep(0.25)
            try:
                from nexus_audio.tts_engine import get_tts_engine
                engine = get_tts_engine()
                gen = engine.begin_sentence_stream()
                if gen:
                    engine.enqueue_sentence(announcement.summary, gen_id=gen)
                    engine.end_sentence_stream(gen_id=gen)
            except Exception as exc:
                logger.debug("Layer audio announcement skipped: %s", exc)

    async def run_step(self, task_id: str, step_id: str, idempotency_key: str, fn):
        return await self.memory.run_step(task_id, step_id, idempotency_key, fn)

    async def shutdown(self) -> None:
        for task_id in list(self._tasks):
            self.cancel_layer(task_id)
        asyncio_tasks = [task for task in list(self._tasks.values()) if isinstance(task, asyncio.Task)]
        if asyncio_tasks:
            await asyncio.gather(*asyncio_tasks, return_exceptions=True)
        if self._audio_task:
            self._audio_task.cancel()
            await asyncio.gather(self._audio_task, return_exceptions=True)

    def start_audio_bus(self) -> asyncio.Task:
        if self._audio_task is None:
            try:
                self._audio_task = asyncio.create_task(self.audio_bus_loop(), name="nexus-layer-audio-bus")
            except RuntimeError:
                return None
        return self._audio_task


def get_task_kernel() -> TaskKernel:
    return TaskKernel()
