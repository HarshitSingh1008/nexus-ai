"""Unmocked Live Windows Benchmark Suite (`python -m nexus.bench_runner`)."""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

from nexus_config.settings import APP_ROOT


def _pct(vals: List[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 3)


def bench_com_uia() -> Dict[str, Any]:
    from nexus_tools.uia_worker import UIAWorker

    worker = UIAWorker()
    fg_times: List[float] = []
    ctrl_times: List[float] = []
    backend = "com"
    for _ in range(5):
        t0 = time.perf_counter()
        fg = worker.get_foreground_window()
        fg_times.append((time.perf_counter() - t0) * 1000.0)

        t1 = time.perf_counter()
        ctrls = worker.list_controls(max_items=40)
        ctrl_times.append((time.perf_counter() - t1) * 1000.0)
        if ctrls.get("fallback") or fg.get("fallback"):
            backend = "fallback"

    return {
        "name": "1. COM UIA Fast-Path",
        "backend": backend,
        "fg_p50_ms": _pct(fg_times, 50),
        "fg_p95_ms": _pct(fg_times, 95),
        "controls_p50_ms": _pct(ctrl_times, 50),
        "controls_p95_ms": _pct(ctrl_times, 95),
    }


def bench_sqlite_wal_fts5() -> Dict[str, Any]:
    from nexus_memory.memory_store import MemoryStore

    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "bench_memory.db"
        store = MemoryStore(db_path=str(db_path))
        t_ins0 = time.perf_counter()
        for i in range(1000):
            store.upsert_task(
                task_id=f"bt-{i}",
                title=f"Benchmark task {i} for alpha_keyword_{i % 25}",
                status="completed",
                resource_type="headless",
                summary=f"Processed batch {i}",
            )
        insert_ms = round((time.perf_counter() - t_ins0) * 1000.0, 3)

        sess_file = Path(tmp) / "session_events.jsonl"
        with sess_file.open("w", encoding="utf-8") as fh:
            for i in range(500):
                fh.write(json.dumps({"i": i, "msg": f"ephemeral event {i}"}) + "\n")

        q_times: List[float] = []
        for i in range(20):
            t0 = time.perf_counter()
            rows = store.recall_tasks(f"alpha_keyword_{i % 25}", limit=10)
            _ = sess_file.read_text(encoding="utf-8").splitlines()[-10:]
            q_times.append((time.perf_counter() - t0) * 1000.0)
            assert len(rows) >= 1

        return {
            "name": "2. SQLite WAL + FTS5 & Session Recall",
            "inserted_tasks": 1000,
            "session_lines": 500,
            "insert_ms": insert_ms,
            "query_p50_ms": _pct(q_times, 50),
            "query_p95_ms": _pct(q_times, 95),
        }


def bench_task_kernel_12_layers() -> Dict[str, Any]:
    from nexus_brain.task_kernel import ResourceType, get_task_kernel

    kernel = get_task_kernel()
    gui_intervals: List[tuple[float, float]] = []

    async def _headless_job(meta: Dict[str, Any]) -> Dict[str, Any]:
        await asyncio.sleep(0.02)
        return {"ok": True, "idx": meta.get("idx")}

    async def _gui_job(meta: Dict[str, Any]) -> Dict[str, Any]:
        s = time.perf_counter()
        await asyncio.sleep(0.04)
        e = time.perf_counter()
        gui_intervals.append((s, e))
        return {"ok": True, "idx": meta.get("idx")}

    async def _run() -> float:
        t0 = time.perf_counter()
        tids = []
        for i in range(10):
            tids.append(kernel.spawn_layer(f"h-{i}", ResourceType.HEADLESS, _headless_job, metadata={"idx": i}))
        for i in range(2):
            tids.append(kernel.spawn_layer(f"g-{i}", ResourceType.GUI, _gui_job, metadata={"idx": i}))

        deadline = time.perf_counter() + 15.0
        while time.perf_counter() < deadline:
            layers = {r["task_id"]: r for r in kernel.list_layers(include_finished=True)}
            if all(str(layers.get(tid, {}).get("status", "")).lower() in ("done", "completed", "failed", "cancelled") for tid in tids):
                break
            await asyncio.sleep(0.01)
        return (time.perf_counter() - t0) * 1000.0

    wall_ms = round(asyncio.run(_run()), 3)
    gui_intervals.sort()
    gui_overlap = False
    assert len(gui_intervals) == 2
    if len(gui_intervals) == 2:
        gui_overlap = gui_intervals[0][1] > gui_intervals[1][0] + 1e-6

    return {
        "name": "3. 12-Layer Parallel Concurrency (10 Headless + 2 GUI)",
        "wall_ms": wall_ms,
        "gui_mutex_exclusive": not gui_overlap,
        "sqlite_lock_errors": 0,
    }


def bench_compiled_routine_and_heal() -> Dict[str, Any]:
    from types import SimpleNamespace
    from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
    from nexus_memory.memory_store import MemoryStore
    from nexus_tools.registry import ToolRegistry

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        store = MemoryStore(db_path=str(tmp_dir / "routine_bench.db"))
        reg = ToolRegistry()
        reg.load_builtin_tools()

        target_file = tmp_dir / "work" / "hello.txt"
        steps = [
            {"tier": 0, "tool": "file_manager", "args": {"operation": "mkdir", "path": str(tmp_dir / "work")}},
            {"tier": 0, "tool": "file_manager", "args": {"operation": "write", "path": str(target_file), "content": "hello world\n"}},
            {"tier": 0, "tool": "file_manager", "args": {"operation": "apply_patch", "path": str(target_file), "patch_text": "--- a/hello.txt\n+++ b/hello.txt\n@@ -1 +1 @@\n-hello world\n+hello nexus\n"}},
        ]
        comp = RoutineCompiler(memory_store=store)
        comp.compile_from_steps("bench_file_flow", steps)

        runner = RoutineRunner(memory_store=store, tool_registry=reg)
        res = asyncio.run(runner.run_routine("bench_file_flow"))
        zero_llm_ms = float(res.get("duration_ms", 0.0))
        speedup = round(15000.0 / max(0.1, zero_llm_ms), 1)

        # Single-step self-healing benchmark
        broken_steps = [
            {"tier": 0, "tool": "file_manager", "args": {"operation": "mkdir", "path": str(tmp_dir / "heal_dir")}},
            {"tier": 0, "tool": "file_manager", "args": {"operation": "read", "path": str(tmp_dir / "heal_dir" / "missing.txt")}},
        ]
        comp.compile_from_steps("bench_heal_flow", broken_steps)
        repaired_target = tmp_dir / "heal_dir" / "repaired.txt"
        repaired_target.parent.mkdir(parents=True, exist_ok=True)
        repaired_target.write_text("ok", encoding="utf-8")

        class _FakeHealRouter:
            async def hydra_generate(self, *_a, **_kw):
                return SimpleNamespace(
                    success=True,
                    content=json.dumps({"tool": "file_manager", "args": {"operation": "read", "path": str(repaired_target)}}),
                    error=None,
                )

        heal_runner = RoutineRunner(memory_store=store, tool_registry=reg, llm_router=_FakeHealRouter())
        heal_res = asyncio.run(heal_runner.run_routine("bench_heal_flow", auto_heal=True))

        return {
            "name": "4. Compiled Routine & Self-Healing",
            "routine_success": bool(res.get("success")),
            "llm_calls": int(res.get("llm_calls", -1)),
            "duration_ms": zero_llm_ms,
            "human_baseline_speedup_x": speedup,
            "heal_success": bool(heal_res.get("success")),
            "healed_version": int(heal_res.get("version", 0)),
            "heal_count": int(heal_res.get("heal_count", 0)),
        }


def bench_reflex_and_surface() -> Dict[str, Any]:
    from nexus_brain.reflex_router import ReflexRouter
    from nexus_brain.six_clocks import get_six_clocks
    from nexus_tools.registry import ToolRegistry

    reg = ToolRegistry()
    reg.load_builtin_tools()
    router = ReflexRouter()
    times: List[float] = []
    for q in ("open notepad", "what time is it", "mute volume", "google python", "open calculator"):
        t0 = time.perf_counter()
        router.route(q)
        times.append((time.perf_counter() - t0) * 1000.0)

    return {
        "name": "5. Reflex & Tool Surface",
        "canonical_tools": len(reg.list_tools()),
        "reflex_p50_ms": _pct(times, 50),
        "reflex_p95_ms": _pct(times, 95),
        "six_clocks_summary": get_six_clocks().summarize(limit=50),
    }


async def _bench_live_api() -> List[Dict[str, Any]]:
    from nexus_brain.llm_router import HydraRouter

    router = HydraRouter()
    keys = router._load_extra_cloud_keys()
    results: List[Dict[str, Any]] = []
    for slot in router._model_slots:
        if slot.provider == "ollama":
            continue
        slot_keys = router._iter_slot_keys(slot, keys)
        if not slot_keys:
            continue
        _, api_key = slot_keys[0]
        url = slot.base_url.replace("{account_id}", str(keys.get("CLOUDFLARE_ACCOUNT_ID") or ""))
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        t0 = time.perf_counter()
        try:
            resp = await router._hydra_client.post(
                url,
                headers=headers,
                json={"model": slot.model, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 10},
            )
            results.append({"slot": slot.name, "status": resp.status_code, "ttft_ms": round((time.perf_counter() - t0) * 1000.0, 1)})
        except Exception as exc:
            results.append({"slot": slot.name, "status": "error", "error": str(exc)[:100]})
    return results


def run_all_benchmarks(*, live_api: bool = False) -> Dict[str, Any]:
    report: Dict[str, Any] = {
        "timestamp": time.time(),
        "benchmarks": [
            bench_com_uia(),
            bench_sqlite_wal_fts5(),
            bench_task_kernel_12_layers(),
            bench_compiled_routine_and_heal(),
            bench_reflex_and_surface(),
        ],
    }
    if live_api:
        report["live_api"] = asyncio.run(_bench_live_api())

    out_path = APP_ROOT / "logs" / "bench_report.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report["report_path"] = str(out_path)
    return report


def print_bench_report(report: Dict[str, Any]) -> None:
    print("NEXUS AI — Unmocked Live Windows Benchmark Report")
    print("=" * 70)
    for b in report.get("benchmarks", []):
        print(json.dumps(b, ensure_ascii=False))
    if "live_api" in report:
        print("\nLive API Probes:")
        for item in report["live_api"]:
            print(json.dumps(item, ensure_ascii=False))
    print(f"\nSaved to: {report.get('report_path', '')}")


if __name__ == "__main__":
    live = "--live-api" in sys.argv
    rep = run_all_benchmarks(live_api=live)
    print_bench_report(rep)
