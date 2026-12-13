"""Tool schema and registry lookup micro-benchmarks."""

import time


def run_benchmark(iterations: int = 25) -> dict:
    from nexus_tools.registry import ToolRegistry

    t0 = time.perf_counter()
    reg = ToolRegistry()
    count = reg.load_builtin_tools()
    load_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    for _ in range(iterations):
        _ = reg.format_for_prompt()
    fmt_ms = (time.perf_counter() - t1) * 1000.0
    return {"tools": count, "load_ms": round(load_ms, 2), "format_ms": round(fmt_ms, 2)}


if __name__ == "__main__":
    print(run_benchmark())
