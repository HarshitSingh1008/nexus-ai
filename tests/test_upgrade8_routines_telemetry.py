"""Upgrade #8 tests: Self-Healing Routine Compiler, Six Clocks Telemetry, and Live Windows Bench."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.mark.asyncio
async def test_routine_compiler_zero_llm_and_single_step_self_healing(tmp_path: Path):
    from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
    from nexus_memory.memory_store import MemoryStore
    from nexus_tools.registry import ToolRegistry

    store = MemoryStore(db_path=str(tmp_path / "routines.db"))
    reg = ToolRegistry()
    reg.load_builtin_tools()

    # Compile from task_steps
    store.record_task_step(
        "t-compile",
        0,
        "file_manager",
        "completed",
        output_payload={"tool": "file_manager", "tier": 0, "args": {"operation": "mkdir", "path": str(tmp_path / "demo_dir")}},
    )
    store.record_task_step(
        "t-compile",
        1,
        "file_manager",
        "completed",
        output_payload={"tool": "file_manager", "tier": 0, "args": {"operation": "write", "path": str(tmp_path / "demo_dir" / "note.txt"), "content": "hello {{who}}"}},
    )

    compiler = RoutineCompiler(memory_store=store)
    spec = compiler.compile_from_task(
        "t-compile",
        "greet_note",
        trigger_phrases=["write greeting note"],
        param_hints={"who": "world"},
    )
    assert spec.name == "greet_note"
    assert "who" in spec.params_schema

    # Missing required parameter rejected cleanly before mutating
    runner = RoutineRunner(memory_store=store, tool_registry=reg)
    bad = await runner.run_routine("greet_note", {})
    assert bad["success"] is False
    assert "Missing required" in bad["error"]

    # Repeat 0-LLM run succeeds with llm_calls == 0
    ok = await runner.run_routine("greet_note", {"who": "Nexus"})
    assert ok["success"] is True
    assert ok["llm_calls"] == 0
    assert (tmp_path / "demo_dir" / "note.txt").read_text(encoding="utf-8") == "hello Nexus"

    # Single-step self-healing: Step 0 succeeds, Step 1 fails -> heals ONLY Step 1 -> persists v2
    broken_file = tmp_path / "demo_dir" / "missing.txt"
    fixed_file = tmp_path / "demo_dir" / "fixed.txt"
    fixed_file.write_text("repaired", encoding="utf-8")

    compiler.compile_from_steps(
        "heal_me",
        [
            {"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path / "demo_dir")}},
            {"tier": 0, "tool": "file_manager", "args": {"operation": "read", "path": str(broken_file)}},
        ],
    )

    class _FakeHealRouter:
        async def hydra_generate(self, *_a, **_kw):
            return SimpleNamespace(
                success=True,
                content=json.dumps({"tool": "file_manager", "args": {"operation": "read", "path": str(fixed_file)}}),
                error=None,
            )

    heal_runner = RoutineRunner(memory_store=store, tool_registry=reg, llm_router=_FakeHealRouter())
    healed = await heal_runner.run_routine("heal_me", auto_heal=True)
    assert healed["success"] is True
    assert healed["healed"] is True
    assert healed["version"] == 2
    assert healed["heal_count"] == 1
    assert healed["llm_calls"] == 1
    assert healed["results"][0]["healed"] is False
    assert healed["results"][1]["healed"] is True


@pytest.mark.asyncio
async def test_routine_runner_never_heals_on_abort_or_approval(tmp_path: Path):
    from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
    from nexus_memory.memory_store import MemoryStore

    store = MemoryStore(db_path=str(tmp_path / "abort.db"))
    compiler = RoutineCompiler(memory_store=store)
    compiler.compile_from_steps("gated", [{"tier": 2, "tool": "desktop_automation", "args": {"action": "click"}}])

    class _GatedReg:
        async def execute(self, *_a, **_kw):
            return json.dumps({"success": False, "requires_approval": True, "error": "Awaiting user approval"})

    called = {"heal": 0}

    class _ShouldNotBeCalled:
        async def hydra_generate(self, *_a, **_kw):
            called["heal"] += 1
            return SimpleNamespace(success=False, content="", error="nope")

    res = await RoutineRunner(memory_store=store, tool_registry=_GatedReg(), llm_router=_ShouldNotBeCalled()).run_routine("gated")
    assert res["success"] is False
    assert called["heal"] == 0


def test_dynamic_reflex_routes_to_compiled_routine(tmp_path: Path, monkeypatch):
    from nexus_brain.reflex_router import ReflexRouter
    from nexus_brain.routine_compiler import RoutineCompiler
    from nexus_memory.memory_store import MemoryStore

    store = MemoryStore(db_path=str(tmp_path / "reflex_rt.db"))
    monkeypatch.setattr("nexus_memory.memory_store.get_memory_store", lambda: store)
    RoutineCompiler(memory_store=store).compile_from_steps(
        "morning_check",
        [{"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path)}}],
        trigger_phrases=["run morning check"],
    )
    hits = ReflexRouter().route("run morning check")
    assert len(hits) == 1
    assert hits[0].tool_name == "task_runner"
    assert hits[0].tool_args == {"action": "run_routine", "name": "morning_check"}


def test_six_clocks_tracker_rotation_and_summary(tmp_path: Path):
    from nexus_brain.six_clocks import ActionClockRecord, SixClocksTracker

    log_file = tmp_path / "six_clocks.jsonl"
    tracker = SixClocksTracker(log_path=log_file, max_bytes=1024)
    for i in range(15):
        tracker.record(
            ActionClockRecord(
                tool="file_manager",
                action="read",
                observation_ms=1.0,
                transport_ms=0.5,
                inference_ms=0.0 if i % 2 == 0 else 10.0,
                dispatch_ms=2.0 + i,
                app_response_ms=0.5,
                feedback_ms=0.2,
                verified=True,
                success=True,
                zero_llm=(i % 2 == 0),
            )
        )

    assert Path(str(log_file) + ".1").exists()
    summary = tracker.summarize(limit=50)
    assert summary["count"] >= 1
    assert 0.0 <= summary["zero_llm_ratio"] <= 1.0
    assert summary["verified_ratio"] == 1.0
    assert "total_ms" in summary["clocks"]
    assert summary["clocks"]["total_ms"]["p95"] >= summary["clocks"]["total_ms"]["p50"]


def test_task_runner_routine_actions_preserve_12_tools(tmp_path: Path, monkeypatch):
    from nexus_memory.memory_store import MemoryStore
    from nexus_tools.registry import ToolRegistry
    from nexus_tools.tools.t42_task_runner import task_runner

    reg = ToolRegistry()
    reg.load_builtin_tools()
    assert len(reg.list_tools()) == 12

    store = MemoryStore(db_path=str(tmp_path / "tr_routines.db"))
    monkeypatch.setattr("nexus_memory.memory_store.get_memory_store", lambda: store)

    c_res = json.loads(
        task_runner(
            action="compile_routine",
            name="quick_exists",
            steps=[{"tier": 0, "tool": "file_manager", "args": {"operation": "exists", "path": str(tmp_path)}}],
        )
    )
    assert c_res["success"] is True

    l_res = json.loads(task_runner(action="list_routines"))
    assert l_res["success"] is True
    assert any(r["name"] == "quick_exists" for r in l_res["routines"])

    r_res = json.loads(task_runner(action="run_routine", name="quick_exists"))
    assert r_res["success"] is True
    assert r_res["llm_calls"] == 0

    d_res = json.loads(task_runner(action="delete_routine", name="quick_exists"))
    assert d_res["success"] is True


def test_bench_runner_smoke():
    from nexus.bench_runner import run_all_benchmarks

    report = run_all_benchmarks(live_api=False)
    assert len(report["benchmarks"]) == 5
    benches = {b["name"]: b for b in report["benchmarks"]}
    assert benches["3. 12-Layer Parallel Concurrency (10 Headless + 2 GUI)"]["gui_mutex_exclusive"] is True
    assert benches["4. Compiled Routine & Self-Healing"]["llm_calls"] == 0
    assert benches["5. Reflex & Tool Surface"]["canonical_tools"] == 12
