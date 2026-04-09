# Memory Systems Known Issues — memory-optimize skill

## MemPalace (Method of Loci — production field report)
Source: github.com/milla-jovovich/mempalace | 7-agent Tata Communications PoC

### HIGH PRIORITY
1. **No atomic session snapshot** — crash during write loses context; diary pattern mitigates but is not crash-atomic
2. **No optimistic locking** — concurrent multi-agent writes cause race conditions and silent data corruption (~15% collision rate); no versioning or conflict detection
3. **No circuit breaker** — memory outage cascades to all agents; no local-only fallback

### MEDIUM PRIORITY
4. **Remote latency 50–200ms** — every fetch is a network round-trip; no read-through cache
5. **No TTL/GC** — stale entries accumulate indefinitely; unbounded memory growth
6. **Config inconsistency** — YAML palace path differs local vs remote mode

### LOW PRIORITY
7. **Thin documentation** — source code reading required to understand MCP tool interface
8. **Agent ID collision risk** — no automatic namespacing; must be manually managed

---

## ChaoticSemanticMemory (crates.io, Rust HDC)
Source: docs.rs/chaotic_semantic_memory | github.com/d-o-hub/chaotic_semantic_memory

### HIGH PRIORITY
1. **No session checkpoint/snapshot** — no equivalent to diary/heartbeat; relies only on persistence layer
2. **No TTL/GC** — no described mechanism for stale entry expiration or cleanup
3. **HDC lacks true semantic similarity** — FNV-1a token hashing is syntactic; true semantic matching requires external `inject_concept` call with embeddings

### MEDIUM PRIORITY
4. **WASM parity gaps** — no Persistence module, no Rayon parallelization in WASM target
5. **SQLite WAL write contention** — tokio::RwLock + WAL mode; concurrent writes from many agents will contend
6. **50.26% documentation coverage** — more than half the API undocumented; source required for non-trivial usage

### LOW PRIORITY
7. **No circuit breaker** — no fallback described for persistence layer failures
8. **LibSQL dependency** — Turso/libSQL-specific features may not translate to vanilla SQLite

---

## RuVector (Rust GNN Vector DB)
Source: github.com/ruvnet/ruvector | 2,654 commits, 3.8k stars

### HIGH PRIORITY
1. **No heartbeat/diary pattern** — no built-in agent journal mechanism for cross-session resume
2. **High complexity blast radius** — 75 capabilities across 90+ crates; upgrading one crate risks cascading breakage
3. **Self-learning drift risk** — GNN improves search over time but without human oversight may optimize for wrong signals

### MEDIUM PRIORITY
4. **39 open issues + 34 open PRs** — active development but significant outstanding bugs/requests
5. **Post-quantum crypto overhead** — ML-DSA-65/Ed25519 signatures on every segment add latency on write paths
6. **GNN training overhead** — real-time adaptation has compute cost; may not suit latency-critical agents

### LOW PRIORITY
7. **Very high operational complexity** — 40h estimated setup, very high config complexity, very high upgrade risk
8. **75-feature surface area** — feature interaction bugs likely in complex multi-crate scenarios
