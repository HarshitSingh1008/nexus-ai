"""UI animation update loop micro-benchmarks."""

import time


def run_benchmark(frames: int = 120) -> dict:
    from nexus_ui.animation_engine import AnimationEngine

    engine = AnimationEngine()
    t0 = time.perf_counter()
    for _ in range(frames):
        engine.update(1.0 / 60.0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {"frames": frames, "total_ms": round(elapsed_ms, 2)}


if __name__ == "__main__":
    print(run_benchmark())
