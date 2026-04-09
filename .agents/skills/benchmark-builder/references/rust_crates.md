# Real Rust Crates for Memory Benchmarks

## chaotic_semantic_memory
`github.com/d-o-hub/chaotic_semantic_memory`
- Hyperdimensional computing (HDC) — no LLM needed
- Rust WASM support (benches can run in browser too)
- Real types: `Hypervector`, `MemResult`, `SemanticHash`

### Key API (from source):
```rust
pub fn inject_concept(&mut self, symbol: &str, vector: &[f32]) -> MemResult<()>
pub fn recall(&self, symbol: &str) -> MemResult<Vec<f32>>
pub fn search(&self, query: &[f32], top_k: usize) -> MemResult<Vec<(String, f32)>>
```

## ruvector
`github.com/ruvnet/ruvector`
- GNN-based vector store
- Real types: `GraphStore`, `VectorEntry`, `SearchResult`

## mempalace
`github.com/milla-jovovich/mempalace`
- Method of loci for AI agents
- MCP tool interface (YAML config)
- Real types: `Palace`, `MemoryEntry`, `AgentDiary`

## benchmark.rs (template)
```rust
use chaotic_semantic_memory::{Framework, SemanticHash};

fn bench_inject(c: &mut Criterion) {
    let mut framework = Framework::new(8192);
    let vector = Hypervector::random(256);
    c.bench_function("inject_concept", |b| b.iter(|| {
        framework.inject_concept("test", &vector).unwrap()
    }));
}

fn bench_recall(c: &mut Criterion) {
    let mut framework = Framework::new(8192);
    let vector = Hypervector::random(256);
    framework.inject_concept("test", &vector).unwrap();
    c.bench_function("recall", |b| b.iter(|| {
        black_box(framework.recall("test").unwrap())
    }));
}
```
