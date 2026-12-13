"""AST sandbox validation micro-benchmarks."""

import time


def run_benchmark(iterations: int = 100) -> dict:
    from nexus_tools.secure_sandbox import ast_validate

    sample = "x = [i * 2 for i in range(10)]\nprint(sum(x))"
    t0 = time.perf_counter()
    for _ in range(iterations):
        res = ast_validate(sample)
        assert res["valid"] is True
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {"iterations": iterations, "total_ms": round(elapsed_ms, 2)}


if __name__ == "__main__":
    print(run_benchmark())
