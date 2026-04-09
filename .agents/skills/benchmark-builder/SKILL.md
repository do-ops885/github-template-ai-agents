---
name: benchmark-builder
description: Create production-grade benchmarks for ANY memory system — vector DBs, agent memory layers, knowledge graphs. Identifies the real package first, then synthesizes realistic data and generates runnable benchmark code. Not system-specific.
metadata:
  author: do.zo.computer
---

# Benchmark Builder Skill

## Purpose
Build real, runnable benchmarks for **any** memory or retrieval system. The skill is system-agnostic — it works for FAISS, Chroma, MemPalace, Qdrant, Weaviate, or any custom agent memory layer. The workflow is: find the real package → probe its API → write real benchmarks against it.

**Core rule**: never write a benchmark without first verifying the package exists and probing its actual API.

## Generic Workflow

### Step 1 — Probe the Real Package (always first)
Before writing any code, verify the target system and capture its actual API surface.

```bash
# Python packages
pip show <package>                    # verify installed
python -c "import <pkg>; print(dir(<pkg>))"   # list public API

# Rust crates — find Cargo.toml via GitHub API
CRATE="<crate-name>"
ORG=$(curl -fsSL "https://crates.io/api/v1/crates/$CRATE" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['crate']['repository'].split('/')[-2] if d['crate'].get('repository') else 'unknown')")
REPO="$ORG/$CRATE"
curl -fsSL "https://api.github.com/repos/$REPO/contents/Cargo.toml" | python3 -c "import sys,json,base64; d=json.load(sys.stdin); print(base64.b64decode(d['content']).decode())"

# npm packages
npm view <package> --json 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('repository',{}).get('url',''))"
```

**Output of Step 1**: list of actual functions/methods/structs available in the package. This becomes the input to Step 2.

### Step 2 — Probe the Real API
Call the package's actual API with synthetic data to understand behavior before benchmarking:

```python
import <package> as pkg

# List what's actually available
public_api = [x for x in dir(pkg) if not x.startswith('_')]
print("API:", public_api)

# Quick smoke test with real types
try:
    obj = pkg.<RealConstructor>()
    result = obj.<RealMethod>(<RealArgs>)
    print("Smoke OK:", type(result))
except Exception as e:
    print("API mismatch:", e)
```

### Step 3 — Synthesize Realistic Data
Generate data matching the system's actual input types (vectors, strings, JSON blobs, etc.):

```python
import random, time, numpy as np

def make_vector(dim: int, seed: int = 42) -> np.ndarray:
    """Real float32 vectors matching most vector DB requirements."""
    rng = np.random.default_rng(seed)
    return rng.standard_normal(dim).astype(np.float32)

def make_memory_entry(agent_id: str, session: int, content: str) -> dict:
    """Real memory entry for agentic systems."""
    return {
        "agent_id": agent_id,
        "session": session,
        "timestamp": time.time(),
        "content": content,
        "embedding": make_vector(256),
    }
```

### Step 4 — Write the Benchmark (Generic Template)
Write against the **actual API** discovered in Step 1-2. Never use placeholder types.

```python
import time, statistics, numpy as np, json, argparse

# === Benchmark: Latency ===
def benchmark_latency(add_fn, search_fn, dim: int = 256, n: int = 1000, warmup: int = 100):
    """Measure average, p50, p99 latency for add + search operations."""
    # Warmup
    for _ in range(warmup):
        add_fn(make_vector(dim))
    # Time search operations
    latencies = []
    for _ in range(n):
        start = time.perf_counter()
        search_fn(make_vector(dim))
        latencies.append((time.perf_counter() - start) * 1000)
    return {
        "name": "latency",
        "iterations": n,
        "avg_ms": round(statistics.mean(latencies), 3),
        "p50_ms": round(statistics.median(latencies), 3),
        "p99_ms": round(sorted(latencies)[int(len(latencies) * 0.99)], 3),
        "units": "milliseconds",
        "pass": statistics.mean(latencies) < 10.0,
        "threshold_ms": 10.0,
    }

# === Benchmark: Recall@K ===
def benchmark_recall_at_k(search_fn, query_fn, k: int = 10, n_queries: int = 100) -> dict:
    """Recall@K: fraction of relevant results in top-K. K varies (1, 5, 10, 20, 50)."""
    recalls = {}
    for k_val in [1, 5, 10, 20, 50]:
        hits = 0
        for _ in range(n_queries):
            results = search_fn(make_vector(256))
            relevant_ids = {query_fn()}  # ground truth
            retrieved_ids = set(results[:k_val])
            hits += len(relevant_ids & retrieved_ids)
        recalls[f"recall@{k_val}"] = hits / (n_queries * len(relevant_ids)) if relevant_ids else 0.0
    # MRR
    mrr_scores = []
    for _ in range(n_queries):
        results = search_fn(make_vector(256))
        for i, r in enumerate(results, 1):
            if r in relevant_ids:
                mrr_scores.append(1.0 / i)
                break
        else:
            mrr_scores.append(0.0)
    recalls["mrr"] = sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0.0
    return recalls

# === Benchmark: Concurrent Writes ===
def benchmark_concurrent_writes(write_fn, agent_ids: list[str], ops_per_agent: int = 20) -> dict:
    """N agents write simultaneously. Collisions = lost writes."""
    import threading, queue
    write_log = queue.Queue()
    def agent_write(agent_id):
        for i in range(ops_per_agent):
            write_fn(agent_id, f"entry_{i}")
            write_log.put({"agent": agent_id, "op": i})
    threads = [threading.Thread(target=agent_write, args=(a,)) for a in agent_ids]
    for t in threads: t.start()
    for t in threads: t.join()
    ids = []
    while not write_log.empty(): ids.append(write_log.get()["agent"])
    unique_ids = set(ids)
    collisions = len(ids) - len(unique_ids)
    return {
        "total_ops": len(ids),
        "unique_agents": len(unique_ids),
        "collisions": collisions,
        "safe": collisions == 0,
        "pass": collisions == 0,
    }

# === Benchmark: Session Resume / Crash Recovery ===
def benchmark_resume(persistence_fn, crash_fn, resume_fn, state: dict, iterations: int = 10) -> dict:
    """Simulate crash after write → verify state is recoverable."""
    successes = 0
    for i in range(iterations):
        persistence_fn({**state, "iter": i})
        crash_fn()
        restored = resume_fn()
        if restored and restored.get("iter") == i:
            successes += 1
    return {
        "resume_success_rate": round(successes / iterations * 100, 1),
        "failures": iterations - successes,
        "pass": successes / iterations >= 0.95,
        "threshold": 0.95,
    }

# === Benchmark: Memory GC Effectiveness ===
def benchmark_gc(entries: list[dict], stale_threshold_hours: float = 24.0) -> dict:
    """Detect stale entries and measure cleanup rate."""
    now = time.time()
    stale = [e for e in entries if (now - e["timestamp"]) > stale_threshold_hours * 3600]
    cleaned = len(stale)
    return {
        "total_entries": len(entries),
        "stale_detected": len(stale),
        "cleaned": cleaned,
        "gc_effective_pct": round(100.0 * cleaned / len(stale), 1) if stale else 100.0,
        "pass": (cleaned / len(stale)) >= 0.90 if stale else True,
        "threshold": 0.90,
    }

# === Benchmark: Memory-Action Loop (MemoryArena-style, 2026) ===
def benchmark_memory_action_loop(store_fn, retrieve_fn, task_count: int = 50, horizon: int = 5) -> dict:
    """
    arXiv:2602.16313 MemoryArena (Feb 2026):
    Agents store experience after each task, then must retrieve it N steps later.
    Tests interdependent multi-session recall — not just single-session capacity.
    """
    scores = []
    store_fn({"task_id": 0, "action": "init"})
    for task_id in range(1, task_count):
        store_fn({"task_id": task_id, "action": f"do_task_{task_id}"})
        if task_id > horizon:
            retrieved = retrieve_fn(task_id - horizon)
            score = 1.0 if retrieved and retrieved.get("task_id") == task_id - horizon else 0.0
            scores.append(score)
    retrieval_score = sum(scores) / len(scores) if scores else 0.0
    return {
        "task_count": task_count,
        "horizon": horizon,
        "retrieval_score": round(retrieval_score, 3),
        "memory_utilization": round(len(scores) / task_count, 3) if task_count else 0.0,
        "pass": retrieval_score >= 0.70,
        "threshold": 0.70,
    }
```

### Step 5 — Verify It's Runnable + Output
```bash
python -c "import sys; sys.path.insert(0, '.'); import benchmark; print('OK')"
python benchmark.py --all
```

## Standard Output Format
```python
# Machine-readable JSON
{"name": "...", "avg_ms": 1.23, "p50_ms": 0.98, "p99_ms": 4.56, "pass": true}

# Human-readable summary
print(f"  avg={avg_ms:.3f}ms  p50={p50_ms:.3f}ms  p99={p99_ms:.3f}ms")
print(f"  Pass: {pass}  (threshold: {threshold})")
```

## Pass/Fail Thresholds (universal)
| Metric | Threshold |
|--------|-----------|
| Latency avg | < 10ms |
| Latency p99 | < 50ms |
| Recall@10 | > 0.70 |
| MRR | > 0.50 |
| Concurrent writes | 0 collisions |
| Session resume | > 95% |
| GC effectiveness | > 90% |
| Memory-action loop | > 0.70 |

## System-Specific Probing Notes

| System | Package | API Probe |
|--------|---------|-----------|
| FAISS | `faiss-cpu` | `faiss.StandardG索引` + `index.add()`, `index.search()` |
| Chroma | `chromadb` | `client.create_collection()`, `collection.add()`, `collection.query()` |
| MemPalace | GitHub src | YAML config → MCP tool calls → diary entries |
| Qdrant | `qdrant-client` | `client.create_collection()`, `client.upsert()`, `client.search()` |
| Weaviate | `weaviate` | `client.connect()`, `client.collections.create()`, `collection.query()` |
| ChaoticSemanticMemory | `chaotic_semantic_memory` (crate) | `Framework::new()`, `framework.inject()`, `framework.recall()` |

## Commands
```bash
python /home/workspace/Skills/benchmark-builder/scripts/eval_skill.py
```
