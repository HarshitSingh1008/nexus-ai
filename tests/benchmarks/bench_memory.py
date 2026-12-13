"""ChromaDB & BM25 memory retrieval micro-benchmarks."""

import time


def run_benchmark(iterations: int = 50) -> dict:
    from nexus_memory.bm25_index import BM25Index

    idx = BM25Index()
    for i in range(100):
        idx.add(f"doc_{i}", f"Project milestone {i} deadline schedule report")

    t0 = time.perf_counter()
    for _ in range(iterations):
        hits = idx.search("milestone deadline report", limit=5)
        assert hits
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {"iterations": iterations, "total_ms": round(elapsed_ms, 2)}


if __name__ == "__main__":
    print(run_benchmark())
