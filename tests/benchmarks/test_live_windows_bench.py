"""Unmocked live Windows benchmark test wrapper."""

from nexus.bench_runner import run_all_benchmarks


def test_live_windows_benchmarks_pass():
    report = run_all_benchmarks(live_api=False)
    benches = {b["name"]: b for b in report["benchmarks"]}
    assert benches["3. 12-Layer Parallel Concurrency (10 Headless + 2 GUI)"]["gui_mutex_exclusive"] is True
    assert benches["4. Compiled Routine & Self-Healing"]["routine_success"] is True
    assert benches["4. Compiled Routine & Self-Healing"]["llm_calls"] == 0
    assert benches["4. Compiled Routine & Self-Healing"]["healed_version"] == 2
    assert benches["4. Compiled Routine & Self-Healing"]["heal_count"] == 1
    assert benches["5. Reflex & Tool Surface"]["canonical_tools"] == 12
