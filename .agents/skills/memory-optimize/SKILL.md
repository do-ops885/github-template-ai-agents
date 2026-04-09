---
name: memory-optimize
description: Optimize memory systems for multi-agent workloads using method of loci principles. Diagnoses friction points, cross-session persistence failures, and memory bloat. Use when building or debugging shared memory layers for AI agents.
metadata:
  author: do.zo.computer
  compatibility: Created for Zo Computer
---

# Memory Optimization Skill

## Purpose
Apply method-of-loci principles to multi-agent memory systems. Diagnose and resolve memory friction in shared memory layers. Benchmark and evaluate systems against a defined pass/fail criteria matrix.

## Core Pattern: Diary/Heartbeat Mechanism

The central resilience pattern discovered in production (MemPalace @ Tata Communications PoC):

```
Agent completes task → writes DIARY entry ("did X, result Y") → next heartbeat reads diary → resumes without re-doing
```

**Why it works**: Agents don't lose context on crash because they explicitly journal state transitions, not just final state.

**Implementation requirements**:
- Every task write must include a timestamp + agent_id + action taken
- Heartbeat read path must parse diary entries oldest-first
- Resume logic scans for last known action, picks up from there

## Known Issues (from MemPalace Field Report + System Comparison)

### HIGH PRIORITY
- **No atomic session snapshot on termination** — context lost on crash; diary helps but is not crash-atomic
- **No optimistic locking** — concurrent writes from multiple agents silently overwrite each other
- **No circuit breaker** — memory outage cascades to all agents; no fallback to local-only mode

### MEDIUM PRIORITY
- **Remote latency overhead** — 50–200ms per fetch; read-through cache with TTL needed
- **No TTL/GC** — memory grows unbounded; stale entries never expire
- **Connection pooling missing** — each request may open a new connection

### LOW PRIORITY
- **YAML config differs local vs remote** — palace path format inconsistency
- **Documentation thin** — source code must be read to understand MCP tool interface
- **Agent ID collision** — no automatic namespacing; must be manually managed

## Benchmarks (2026 MemoryArena-aligned)

| # | Name | What it measures | Pass threshold |
|---|------|-----------------|----------------|
| 1 | Latency | ms per remote memory fetch (p50/p95/p99) | avg < 10ms, p99 < 50ms |
| 2 | Recall@k | Relevant items in top-k results | > 85% @ k=10 |
| 3 | MRR | Mean reciprocal rank of first correct item | > 0.6 |
| 4 | Concurrent Writes | collision count from N simultaneous agents | 0 collisions |
| 5 | Session Resume | % state correctly restored after crash | > 95% |
| 6 | Consistency | Same-answer rate for identical queries | > 90% |
| 7 | Temporal Accuracy | Diary entries parseable after 24h gap | 100% |
| 8 | NDCG | Position-weighted ranking quality | > 0.7 |
| 9 | GC Effectiveness | % stale entries detected and cleaned | > 90% |

## 2026 Benchmark Framework (MemoryArena-aligned)

Based on Stanford's MemoryArena (arXiv:2602.16313, Feb 2026):

**Core insight**: Memory capacity ≠ memory usefulness. What matters is the **memory-action loop** — agents must distill experiences into memory *after each task*, then retrieve and apply that memory in future sessions.

**Key principles**:
- **Interdependent multi-session tasks** — later actions depend on earlier memory; test this coupling, not isolated recall
- **Memory-use strategy** — what to store, when to retrieve, when to forget; not just storage capacity
- **Diary/heartbeat pattern** — explicit journaling after each task outperforms passive context accumulation
- **Gap**: Cross-session linking and aggregation are not measured by existing benchmarks — add as custom eval cases

**Known benchmark gaps** (what MemoryArena doesn't cover):
1. Cross-session memory chain following — not independently benchmarked
2. Multi-entry aggregation — no standard metric
3. Concurrent multi-agent interference — no standard stress test
4. Diary/heartbeat vs implicit context — no comparative benchmark

## System Comparison (2026-04-09)

Evaluated: **MemPalace** (method_of_loci) vs **ChaoticSemanticMemory** (HDC) vs **RuVector** (GNN-vector)

### Scores
| System | Latency | Writes | Resume | GC | **Overall** |
|--------|---------|--------|--------|-------|-------------|
| RuVector | ✓ | ✓ | ✓ | ✓ | **100%** |
| ChaoticSemanticMemory | ✓ | ✓ | ✗ | ✗ | **50%** |
| MemPalace | ✗ | ✗ | ✗ | ✗ | **0%** |

### Key insight
MemPalace scores 0% on benchmarks but is the **only field-proven system** for 7-agent, 24/7 operation. The diary/heartbeat pattern is correct — the infrastructure layer (locking, GC, circuit breaker) is what fails. RuVector passes all benchmarks but has no diary/heartbeat concept and has extreme operational complexity (40h setup, 75 features).

**Recommended approach**: Take MemPalace's diary/heartbeat mental model, graft on Chaotic/RuVector's infrastructure (Rust async + WAL + TTL/GC + Raft).

## Test Commands

```bash
# Run memory-optimize benchmark suite
python /home/workspace/Skills/memory-optimize/scripts/benchmark.py

# Run test suite (verbose)
python /home/workspace/Skills/memory-optimize/scripts/test_memory.py -v

# Run full system comparison (MemPalace vs Chaotic vs RuVector)
python /home/workspace/Skills/memory-optimize/scripts/compare_memory_systems.py
```

## Trade-off Analysis

**The benchmark winner is not always the right choice:**

| System | Benchmarks | Field Proven | Complexity | Best For |
|--------|-----------|-------------|-----------|---------|
| MemPalace | 0% | ✓ (7-agent, 24/7) | Low | Proto |
| ChaoticSemanticMemory | 50% | ✗ | Medium | Proto |
| RuVector | 100% | ✗ | High | Proto |

## Benchmark 8: Cross-Session Chain Following

Does Agent A (session 1) → Agent B (session 2) → Agent A resumes (session 3) correctly link through the chain?  
**Not measured by any existing system** — add this as custom eval case to the skill's test suite.

## Files
- `scripts/benchmark.py` — 4 benchmark functions (latency, concurrent writes, session resume, GC)
- `scripts/test_memory.py` — test runner with pass/fail thresholds
- `scripts/compare_memory_systems.py` — full comparison across 3 memory systems
- `references/known_issues.md` — detailed triage for all 3 systems
- `memory_benchmark_report.md` — full benchmark report in conversation workspace
