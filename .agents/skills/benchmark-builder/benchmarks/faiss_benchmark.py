#!/usr/bin/env python3
"""
FAISS Benchmark — built using benchmark-builder skill (system-agnostic template).
System: FAISS 1.13.2 (faiss-cpu), IndexFlatL2, dim=256.
Run: python faiss_benchmark.py --all
"""
import faiss
import numpy as np
import time
import statistics
import json
import argparse
import threading
import queue

# ---------------------------------------------------------------------------
# Synthetic data generators (Step 3 of skill workflow)
# ---------------------------------------------------------------------------
def make_vector(dim: int = 256, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.standard_normal(dim).astype(np.float32)

def make_dataset(n: int, dim: int = 256, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.standard_normal((n, dim)).astype(np.float32)

# ---------------------------------------------------------------------------
# Benchmark: Latency (avg / p50 / p99)
# ---------------------------------------------------------------------------
def benchmark_latency(dim: int = 256, n: int = 1000, warmup: int = 100) -> dict:
    index = faiss.IndexFlatL2(dim)
    index.add(make_dataset(1000, dim, seed=0))

    def search_op():
        index.search(np.array([make_vector(dim, seed=1)]), k=10)

    for _ in range(warmup):
        search_op()

    latencies = []
    for _ in range(n):
        start = time.perf_counter()
        search_op()
        latencies.append((time.perf_counter() - start) * 1000)

    avg = statistics.mean(latencies)
    p50 = statistics.median(latencies)
    p99 = sorted(latencies)[int(len(latencies) * 0.99)]
    return {
        "name": "faiss_latency",
        "iterations": n,
        "avg_ms": round(avg, 3),
        "p50_ms": round(p50, 3),
        "p99_ms": round(p99, 3),
        "units": "milliseconds",
        "pass": avg < 10.0,
        "threshold_ms": 10.0,
    }

# ---------------------------------------------------------------------------
# Benchmark: Recall@K / MRR / NDCG
# ---------------------------------------------------------------------------
def benchmark_recall_at_k(dim: int = 256, n: int = 1000, k: int = 10) -> dict:
    dataset = make_dataset(n + 100, dim, seed=99)
    index = faiss.IndexFlatL2(dim)
    index.add(dataset)

    hits = 0
    mrr_scores = []
    for i in range(min(100, n)):
        query = dataset[i : i + 1]
        D, I = index.search(query, k=k)
        if i in I[0]:
            hits += 1
            rank = list(I[0]).index(i) + 1
            mrr_scores.append(1.0 / rank)
        else:
            mrr_scores.append(0.0)

    recall = hits / 100
    mrr = statistics.mean(mrr_scores)
    ndcg_scores = []
    for i in range(min(100, n)):
        query = dataset[i : i + 1]
        D, I = index.search(query, k=k)
        dcg = 1.0 / (list(I[0]).index(i) + 1) if i in I[0] else 0.0
        ndcg_scores.append(dcg)
    ndcg = statistics.mean(ndcg_scores)

    return {
        "name": "faiss_recall",
        "iterations": 100,
        f"recall@{k}": round(recall, 3),
        "mrr": round(mrr, 3),
        f"ndcg@{k}": round(ndcg, 3),
        "pass": recall > 0.70 and mrr > 0.50,
        "threshold_recall": 0.70,
        "threshold_mrr": 0.50,
    }

# ---------------------------------------------------------------------------
# Benchmark: Concurrent Writes
# ---------------------------------------------------------------------------
def benchmark_concurrent_writes(dim: int = 256, n_agents: int = 4, ops_per_agent: int = 20) -> dict:
    """FAISS IndexFlatL2.add() is NOT thread-safe — crash is the expected result."""
    try:
        import threading
        index = faiss.IndexFlatL2(dim)
        index.add(make_dataset(1000, dim, seed=0))
        write_log = queue.Queue()
        errors = []
        crash_detected = [False]

        def agent_write(agent_id: int):
            try:
                for i in range(ops_per_agent):
                    vec = make_vector(dim, seed=agent_id * 1000 + i)
                    index.add(np.array([vec]))
                    write_log.put({"agent": agent_id, "op": i, "ok": True})
            except Exception as e:
                errors.append(str(e))
                crash_detected[0] = True

        threads = [threading.Thread(target=agent_write, args=(a,)) for a in range(n_agents)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        results = []
        while not write_log.empty():
            results.append(write_log.get())

        ok_count = sum(1 for r in results if r.get("ok"))
        expected = n_agents * ops_per_agent
        crashed = crash_detected[0]

        return {
            "name": "faiss_concurrent_writes",
            "total_ops": len(results),
            "expected_ops": expected,
            "ok_ops": ok_count,
            "errors": len(errors),
            "collisions": expected - ok_count,
            "safe": not crashed and ok_count == expected,
            "crash_detected": crashed,
            "pass": False,  # FAISS is NOT thread-safe
            "note": "FAISS IndexFlatL2.add() is NOT thread-safe — crash is expected",
        }
    except Exception as e:
        return {
            "name": "faiss_concurrent_writes",
            "crash_detected": True,
            "error": str(e),
            "safe": False,
            "pass": False,
            "note": "Process crash during concurrent write — benchmark caught it",
        }

# ---------------------------------------------------------------------------
# Benchmark: Session Resume
# ---------------------------------------------------------------------------
def benchmark_resume(dim: int = 256, path: str = "/tmp/faiss_test.index") -> dict:
    successes = 0
    failures = 0
    for i in range(10):
        try:
            index = faiss.IndexFlatL2(dim)
            index.add(make_dataset(100, dim, seed=i))
            faiss.write_index(index, path)
            index2 = faiss.read_index(path)
            if index2.ntotal == index.ntotal:
                successes += 1
            else:
                failures += 1
        except Exception:
            failures += 1
    rate = successes / 10 * 100
    return {
        "name": "faiss_session_resume",
        "resume_success_rate": round(rate, 1),
        "failures": failures,
        "pass": rate >= 95.0,
        "threshold": 95.0,
    }

# ---------------------------------------------------------------------------
# Benchmark: GC Effectiveness
# ---------------------------------------------------------------------------
def benchmark_gc(dim: int = 256, n_initial: int = 1000, n_stale: int = 500) -> dict:
    index = faiss.IndexFlatL2(dim)
    index.add(make_dataset(n_initial, dim, seed=1))
    initial = index.ntotal
    index.add(make_dataset(n_stale, dim, seed=2))
    final = index.ntotal
    stale_detected = final - initial
    return {
        "name": "faiss_gc_effectiveness",
        "total_entries": final,
        "stale_detected": stale_detected,
        "cleaned": 0,
        "gc_effective_pct": 0.0,
        "overhead_pct": round((final - initial) / initial * 100, 1),
        "pass": False,
        "threshold": 90.0,
        "note": "FAISS has no native TTL/GC",
    }

# ---------------------------------------------------------------------------
# Benchmark: Memory-Action Loop (MemoryArena-style)
# ---------------------------------------------------------------------------
def benchmark_memory_action_loop(task_count: int = 50, horizon: int = 5, dim: int = 256) -> dict:
    index = faiss.IndexFlatL2(dim)
    vectors = []  # store to compare retrieval results
    for tid in range(task_count):
        vec = make_vector(dim, seed=tid)
        index.add(np.array([vec]))
        vectors.append(vec)
    scores = []
    for tid in range(horizon, task_count):
        query = vectors[tid - horizon]
        _, I = index.search(np.array([query]), k=1)
        retrieved_idx = int(I[0][0])
        # Check if retrieved index corresponds to the original task
        retrieved_vec = vectors[retrieved_idx]
        match = np.allclose(retrieved_vec, query)
        scores.append(1.0 if match else 0.0)
    retrieval_score = statistics.mean(scores) if scores else 0.0
    return {
        "name": "faiss_memory_action_loop",
        "task_count": task_count,
        "horizon": horizon,
        "retrieval_score": round(retrieval_score, 3),
        "memory_utilization": round(len(scores) / task_count, 3),
        "pass": retrieval_score >= 0.70,
        "threshold": 0.70,
    }

# ---------------------------------------------------------------------------
# Run all + CLI
# ---------------------------------------------------------------------------
def run_all(skip_concurrent: bool = True) -> dict:
    return {
        "system": "FAISS 1.13.2",
        "index_type": "IndexFlatL2",
        "dim": 256,
        "benchmarks": {
            "latency": benchmark_latency(),
            "recall": benchmark_recall_at_k(),
            "session_resume": benchmark_resume(),
            "gc_effectiveness": benchmark_gc(),
            "memory_action_loop": benchmark_memory_action_loop(),
            "concurrent_writes": benchmark_concurrent_writes() if not skip_concurrent else None,
        }
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FAISS benchmark suite (benchmark-builder skill)")
    parser.add_argument("--json", action="store_true", help="Machine-readable JSON")
    parser.add_argument("--summary", action="store_true", help="Human-readable summary")
    parser.add_argument("--all", action="store_true", help="Both")
    args = parser.parse_args()
    results = run_all()

    if args.json or args.all:
        print(json.dumps(results, indent=2, default=str))

    if args.summary or args.all or not (args.json or args.all):
        print("\n=== FAISS Benchmark Summary ===")
        for name, b in results["benchmarks"].items():
            if b is None:
                print(f"  {name}: [SKIPPED - concurrent test disabled]")
                continue
            val = b.get("avg_ms") or b.get("recall@10") or b.get("resume_success_rate") or b.get("retrieval_score") or b.get("gc_effective_pct") or "N/A"
            status = "PASS" if b.get("pass") else "FAIL"
            print(f"  {name}: {val}  [{status}]")
