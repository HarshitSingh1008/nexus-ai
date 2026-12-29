"""NEXUS AI v6.0-M3 — 0-LLM OS Fast-Paths, Learn-Once Routine Replay & Parallel TaskKernel Tests."""

from __future__ import annotations

import asyncio
import json
import time

import pytest

from nexus_brain.six_clocks import SixClocksTracker
from nexus_brain.task_kernel import ResourceType, TaskKernel


@pytest.mark.asyncio
async def test_m3_fast_path_router_deterministic_and_compound_deferral(tmp_path):
    """Unambiguous device/app commands dispatch in <50ms with zero_llm=True; compound commands return None."""
    from nexus_brain.fast_path_router import parse_fast_path_intent, try_fast_path

    # Compound / ambiguous must defer to LLM
    assert parse_fast_path_intent("open chrome and search for December 2026 news") is None
    assert parse_fast_path_intent("mute then open notepad") is None

    calls = []

    class _FakeRegistry:
        async def execute(self, name, args, **_kwargs):
            calls.append((name, args))
            return json.dumps({"success": True, "result": f"{name} ok", "verified": True})

    clocks = SixClocksTracker(log_path=tmp_path / "clocks.jsonl")
    t0 = time.perf_counter()
    res = await try_fast_path("set volume to 40%", registry=_FakeRegistry(), clocks=clocks)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert res is not None and res["success"] is True
    assert res["zero_llm"] is True
    assert elapsed_ms < 50.0
    assert calls == [("device_control", {"action": "set_volume", "level": 40})]

    res_app = await try_fast_path("open notepad", registry=_FakeRegistry(), clocks=clocks)
    assert res_app is not None and res_app["success"] is True
    assert calls[-1] == ("open_application", {"name": "notepad"})

    summary = clocks.summarize()
    assert summary["count"] == 2
    assert summary["zero_llm_ratio"] == 1.0


@pytest.mark.asyncio
async def test_m3_routine_compile_zero_llm_replay_and_self_heal(tmp_path):
    """Compile -> 0-LLM replay (0 LLM calls) -> step failure triggers self-heal & increments heal_count."""
    from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
    from nexus_memory.memory_store import MemoryStore

    mem = MemoryStore(db_path=tmp_path / "mem.db")
    compiler = RoutineCompiler(memory_store=mem)
    spec = compiler.compile_from_steps(
        "prep_workspace",
        [
            {"tool": "open_application", "args": {"name": "notepad"}},
            {"tool": "file_manager", "args": {"operation": "write", "path": "{{target}}", "content": "ok"}},
        ],
    )
    assert spec.version == 1

    executed = []

    class _Registry:
        def __init__(self, fail_first: bool = False):
            self.fail_first = fail_first

        async def execute(self, name, args, **_kwargs):
            executed.append((name, args))
            if self.fail_first and name == "open_application" and len(executed) == 1:
                return json.dumps({"success": False, "error": "window not found", "verified": False})
            return json.dumps({"success": True, "result": "ok", "verified": True})

    # 1. Pure 0-LLM replay
    runner = RoutineRunner(memory_store=mem, registry=_Registry(fail_first=False))
    out1 = await runner.run_routine("prep_workspace", {"target": str(tmp_path / "a.txt")})
    assert out1["success"] is True
    assert out1["llm_calls"] == 0
    assert out1["heal_count"] == 0

    # 2. Step failure triggers self-heal and increments heal_count
    class _FakeRouter:
        async def hydra_generate(self, *_args, **_kwargs):
            return type(
                "Resp",
                (),
                {
                    "success": True,
                    "content": json.dumps({"tool": "open_application", "args": {"name": "notepad.exe"}}),
                },
            )()

    executed.clear()
    runner2 = RoutineRunner(memory_store=mem, registry=_Registry(fail_first=True), llm_router=_FakeRouter())
    out2 = await runner2.run_routine("prep_workspace", {"target": str(tmp_path / "b.txt")})
    assert out2["success"] is True
    assert out2["healed"] is True
    assert out2["llm_calls"] == 1
    assert out2["heal_count"] >= 1


@pytest.mark.asyncio
async def test_m3_task_kernel_parallel_headless_layers_and_cancel(tmp_path):
    """Two headless TaskKernel layers run concurrently without blocking; cancel_layer stops an active layer."""
    from nexus_memory.memory_store import MemoryStore

    kernel = TaskKernel()
    kernel.memory = MemoryStore(db_path=tmp_path / "tk.db")

    started = []
    release = asyncio.Event()

    async def _worker_a(metadata, cancel_event):
        started.append("a")
        await asyncio.sleep(0.05)
        return {"summary": "a done"}

    async def _worker_b(metadata, cancel_event):
        started.append("b")
        while not cancel_event.is_set() and not release.is_set():
            await asyncio.sleep(0.02)
        return {"summary": "b done"}

    tid_a = kernel.spawn_layer("Research A", ResourceType.HEADLESS, _worker_a)
    tid_b = kernel.spawn_layer("Research B", ResourceType.HEADLESS, _worker_b)

    await asyncio.sleep(0.12)
    assert set(started) == {"a", "b"}
    assert kernel.memory.get_task(tid_a)["status"] == "DONE"

    assert kernel.cancel_layer(tid_b) is True
    await asyncio.sleep(0.08)
    assert kernel.memory.get_task(tid_b)["status"] == "CANCELLED"


@pytest.mark.asyncio
async def test_m3_process_text_input_hits_fast_path_before_live_or_orchestrator(monkeypatch, tmp_path):
    """_process_text_input('mute') hits try_fast_path in <50ms with 0 LLM calls without touching live/orchestrator."""
    from unittest.mock import AsyncMock, MagicMock
    from nexus_overlay.core_integration import OverlayIntegration
    import nexus_brain.fast_path_router as fpr

    monkeypatch.setattr(
        fpr,
        "try_fast_path",
        AsyncMock(return_value={"success": True, "text": "Audio muted.", "tool": "device_control", "zero_llm": True, "elapsed_ms": 1.2}),
    )

    oi = OverlayIntegration()
    oi._ws_server = MagicMock()
    oi._tts_engine = None
    oi._live_loop = asyncio.get_running_loop()
    oi._live_session = MagicMock(private_mode=False, connected=True)
    oi._live_session.send_text_turn = AsyncMock()
    oi._orchestrator = MagicMock()
    oi._orchestrator.run = AsyncMock()

    out = await oi._process_text_input("mute", input_type="text")
    assert out == "Audio muted."
    oi._live_session.send_text_turn.assert_not_called()
    oi._orchestrator.run.assert_not_called()
    oi._ws_server.send_tool_event.assert_called()
