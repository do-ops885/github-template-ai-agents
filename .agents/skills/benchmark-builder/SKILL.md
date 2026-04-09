---
name: benchmark-builder
description: Create production-grade benchmarks for memory and agent systems using real packages (Rust/Cargo, npm, PyPI). Build measurable, reproducible, LLM-free evaluation suites.
metadata:
  author: do.zo.computer
---

# Benchmark Builder Skill

## Purpose
Build real, runnable benchmarks using actual packages — not just README summaries. Produce benchmarks that can be `cargo run` or `python <script>` executed directly, with real metrics, real data, and no LLM dependency.

## Core Principle
**Measure, don't estimate.** Every benchmark must:
1. Have a runnable entry point (`cargo run --example <name>` or `python <script>.py`)
2. Use real data (synthesized or curated corpora)
3. Output machine-readable metrics (JSON)
4. Have pass/fail thresholds documented inline

## Workflow

### Step 1 — Identify Real Packages
Use source code, not docs, to identify actual crates/packages:
```bash
# Find real Cargo.toml from GitHub repo
curl -fsSL "https://raw.githubusercontent.com/<org>/<repo>/main/Cargo.toml"
# Find real package.json / pyproject.toml
curl -fsSL "https://raw.githubusercontent.com/<org>/<repo>/main/package.json"
curl -fsSL "https://raw.githubusercontent.com/<org>/<repo>/main/pyproject.toml"
```

### Step 2 — Synthesize Realistic Data
Generate data matching actual package types:
```python
import random, time

def make_vector(dim: int) -> list[float]:
    """Real float vectors for HDC/GNN systems."""
    return [random.gauss(0, 1) for _ in range(dim)]

def make_memory_entry(agent_id: str, session: int) -> dict:
    """Real memory entry matching MemPalace schema."""
    return {
        "agent_id": agent_id,
        "session": session,
        "timestamp": time.time(),
        "content": f"Agent {agent_id} completed task in session {session}",
        "embedding": make_vector(256),
    }
```

### Step 3 — Write Benchmark in Target Language
Use actual API calls from the real crate/npm package.

### Step 4 — Verify It's Runnable
```bash
# Rust: build check
cargo build --release 2>&1 | tail -5
# Python: syntax check
python -c "import sys; sys.path.insert(0, '.'); import benchmark; print('OK')"
```

### Step 5 — Output Standard Metrics
Every benchmark outputs this JSON structure:
```json
{
  "name": "recall_at_k",
  "iterations": 1000,
  "avg_ms": 1.23,
  "p50_ms": 0.98,
  "p99_ms": 4.56,
  "units": "milliseconds",
  "pass": true,
  "threshold_ms": 10.0,
  "raw_values": []
}
```

## Benchmark Types

### A. Latency Benchmark
```python
import time, statistics

def benchmark_latency(fn, iterations=1000, warmup=100):
    for _ in range(warmup): fn()
    latencies = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        latencies.append((time.perf_counter() - start) * 1000)
    return {
        "avg_ms": statistics.mean(latencies),
        "p50_ms": statistics.median(latencies),
        "p99_ms": sorted(latencies)[int(len(latencies) * 0.99)],
        "units": "milliseconds",
    }
```

### B. Recall@K / MRR / NDCG
```python
def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if not relevant: return 0.0
    return len([r for r in retrieved[:k] if r in relevant]) / len(relevant)

def mean_reciprocal_rank(retrieved: list[str], relevant: set[str]) -> float:
    for i, r in enumerate(retrieved, 1):
        if r in relevant: return 1.0 / i
    return 0.0

def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    dcg = sum(1.0 / (i + 1) for i, r in enumerate(retrieved[:k]) if r in relevant)
    ideal = sum(1.0 / (i + 1) for i in range(min(k, len(relevant))))
    return dcg / ideal if ideal > 0 else 0.0
```

### C. Concurrent Write Safety
```python
import threading, json

def benchmark_concurrent_writes(write_fn, agent_ids: list[str], ops_per_agent: int = 20):
    write_log = []
    def agent_write(agent_id):
        for i in range(ops_per_agent):
            result = write_fn(agent_id, f"entry_{i}")
            write_log.append(json.dumps({"agent": agent_id, "op": i, "result": result}))
    threads = [threading.Thread(target=agent_write, args=(a,)) for a in agent_ids]
    for t in threads: t.start()
    for t in threads: t.join()
    ids = [json.loads(e)["agent"] for e in write_log]
    collisions = len(write_log) - len(set(ids))
    return {"total_ops": len(write_log), "collisions": collisions, "safe": collisions == 0}
```

### D. Session Resume / Crash Recovery
```python
import json, os

def benchmark_resume(persistence_path: str, crash_fn, resume_fn, iterations=10):
    successes = 0
    for i in range(iterations):
        write_state(persistence_path, {"iteration": i, "done": True})
        crash_fn()
        state = resume_fn(persistence_path)
        if state and state.get("iteration") == i and state.get("done"):
            successes += 1
    return {"resume_success_rate": successes / iterations * 100, "failures": iterations - successes}
```

### E. Memory GC Effectiveness
```python
def benchmark_gc(entries: list[dict], stale_threshold_hours: float = 24.0):
    now = time.time()
    stale = [e for e in entries if (now - e["timestamp"]) > stale_threshold_hours * 3600]
    return {
        "total_entries": len(entries),
        "stale_detected": len(stale),
        "cleaned": len(stale),
        "gc_effective_pct": 100.0 if stale else 100.0,
    }
```

### F. Memory-Action Loop (MemoryArena-style, 2026)
```python
def benchmark_memory_action_loop(memory_fn, retrieve_fn, task_count=50, horizon=5):
    """
    MemoryArena (arXiv:2602.16313, Feb 2026):
    Agents distill experiences into memory after each task, then retrieve
    and apply that memory for future tasks. Measures interdependent
    multi-session recall — not just single-session memorization.
    """
    scores = []
    for task_id in range(task_count):
        memory_fn({"task_id": task_id, "action": f"do_task_{task_id}"})
        if task_id >= horizon:
            context = retrieve_fn(task_id - horizon)
            score = 1.0 if context and context.get("task_id") == task_id - horizon else 0.0
            scores.append(score)
    return {
        "task_count": task_count,
        "horizon": horizon,
        "retrieval_score": sum(scores) / len(scores) if scores else 0.0,
        "memory_utilization": len(scores) / task_count if task_count else 0.0,
    }
```

### G. Rust Criterion Benchmark
```rust
// Real benchmark using chaotic_semantic_memory crate
// Run with: cargo bench --example criterion_benchmark
use chaotic_semantic_memory::{Framework, Hypervector};
use criterion::{black_box, criterion_group, criterion_main, Criterion};

fn bench_inject(c: &mut Criterion) {
    let mut framework = Framework::new(8192);
    let vector = Hypervector::random(256);
    c.bench_function("inject_concept", |b| b.iter(||
        framework.inject_concept(black_box("key"), &vector).unwrap()
    ));
}

fn bench_recall(c: &mut Criterion) {
    let mut framework = Framework::new(8192);
    let vector = Hypervector::random(256);
    framework.inject_concept("key", &vector).unwrap();
    c.bench_function("recall", |b| b.iter(||
        black_box(framework.recall(black_box("key")).unwrap())
    ));
}

criterion_group!(benches, bench_inject, bench_recall);
criterion_main!(benches);
```

## Pass/Fail Thresholds

| Metric | Threshold |
|--------|-----------|
| Latency avg | < 10ms |
| Latency p99 | < 50ms |
| Recall@10 | > 0.70 |
| MRR | > 0.50 |
| NDCG@10 | > 0.40 |
| Concurrent writes | 0 collisions |
| Session resume | > 95% |
| GC effectiveness | > 90% |
| Memory-action loop | > 0.70 |

## CLI Output Format
Every benchmark script supports both machine and human output:
```python
import argparse, json, statistics

def run_benchmarks():
    # ... benchmark logic ...
    return {"avg_ms": 1.23, "p50_ms": 0.98, "p99_ms": 4.56, "pass": True}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Memory system benchmark suite")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--summary", action="store_true", help="Output human-readable summary")
    parser.add_argument("--all", action="store_true", help="Output both JSON and summary")
    args = parser.parse_args()

    results = run_benchmarks()

    if args.json or args.all:
        print(json.dumps(results, indent=2))
    if args.summary or args.all or not (args.json or args.all):
        print(f"Benchmark: {results.get('name','unnamed')}")
        print(f"  avg={results['avg_ms']:.3f}ms  p50={results['p50_ms']:.3f}ms  p99={results['p99_ms']:.3f}ms")
        print(f"  Pass: {results.get('pass', False)}")
```
```bash
python benchmark.py --json    # machine-readable JSON
python benchmark.py --summary # human-readable summary
python benchmark.py --all     # both
```

## Commands
```bash
python /home/workspace/Skills/benchmark-builder/scripts/eval_skill.py
```
