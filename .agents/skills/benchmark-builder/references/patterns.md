# Benchmark Pattern Library

## Pattern 1: Rust Criterion Benchmark
```rust
use chaotic_semantic_memory::{Framework, Hypervector};
use criterion::{black_box, criterion_group, criterion_main, Criterion};

fn bench_inject(b: &mut Criterion) {
    let mut fw = Framework::new(8192);
    let vec = Hypervector::random(256);
    b.bench_function("inject_concept", |b| b.iter(||
        fw.inject_concept(black_box("key"), &vec).unwrap()
    ));
}
```

## Pattern 2: Python Latency + Metrics
```python
import time, statistics, json, argparse, random

def benchmark(name, fn, iterations=1000, warmup=100):
    for _ in range(warmup): fn()
    latencies = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        latencies.append((time.perf_counter() - start) * 1000)
    return {"name": name, "avg_ms": round(statistics.mean(latencies), 3),
             "p50_ms": round(statistics.median(latencies), 3),
             "p99_ms": round(sorted(latencies)[int(len(latencies)*0.99)], 3),
             "pass": statistics.mean(latencies) < 10.0}

def recall_at_k(retrieved, relevant, k):
    return len([r for r in retrieved[:k] if r in relevant]) / max(len(relevant), 1)

def mrr(retrieved, relevant):
    for i, r in enumerate(retrieved, 1):
        if r in relevant: return 1.0 / i
    return 0.0

def ndcg_at_k(retrieved, relevant, k):
    dcg = sum(1.0/(i+1) for i,r in enumerate(retrieved[:k]) if r in relevant)
    ideal = sum(1.0/(i+1) for i in range(min(k, len(relevant))))
    return dcg/ideal if ideal else 0.0

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    results = benchmark(lambda: random.random(), lambda: None)
    print(json.dumps(results, indent=2) if args.json else f"{results['name']}: {results['avg_ms']}ms")
```
