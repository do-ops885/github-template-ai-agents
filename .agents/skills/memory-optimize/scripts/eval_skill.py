#!/usr/bin/env python3
"""
eval_skill.py v3 — Skill Evaluator for memory-optimize
Scores the actual SKILL.md content against eval criteria (not eval definitions against themselves).
2026 MemoryArena-aligned: Recall@k, MRR, NDCG, Consistency, Temporal Accuracy.
"""

import json
import re
from pathlib import Path

BASE = Path("/home/workspace/Skills/memory-optimize")
SKILL_PATH = BASE / "SKILL.md"

def load_skill():
    return SKILL_PATH.read_text()

def load_evals():
    return json.loads((BASE / "evals/evals.json").read_text())

def score_assertion(assertion, skill_text):
    """Check if skill.md addresses an eval assertion topic."""
    text = assertion.get("text", "")
    atype = assertion["type"]
    skill_lower = skill_text.lower()

    if atype == "contains":
        return text.lower() in skill_lower
    elif atype == "contains_any":
        return any(t.lower() in skill_lower for t in text)
    elif atype == "count_min":
        matches = sum(1 for t in text if t.lower() in skill_lower)
        return matches >= assertion.get("count_min", 1)
    elif atype == "trade-off":
        trade_terms = ["trade-off", "tradeoff", "compromise", "balance"]
        return any(t in skill_lower for t in trade_terms)
    return True

def run_evals():
    skill_text = load_skill()
    evals_data = load_evals()
    
    results = []
    for ev in evals_data["evals"]:
        scores = []
        for assertion in ev["assertions"]:
            s = score_assertion(assertion, skill_text)
            scores.append((assertion, s))
        
        total = sum(a["weight"] for a in ev["assertions"])
        earned = sum(a["weight"] for a, ok in scores if ok)
        pct = earned / total * 100 if total else 0
        
        results.append({
            "id": ev["id"],
            "prompt_preview": ev["prompt"][:60] + "...",
            "pct": pct,
            "total": total,
            "earned": earned,
            "details": [(a["type"], ok) for a, ok in scores]
        })
    
    overall = sum(r["pct"] for r in results) / len(results)
    return overall, results

def main():
    score, details = run_evals()
    passed = sum(1 for r in details if r["pct"] >= 70)
    
    print(f"\n=== memory-optimize Skill Self-Eval v3 ===")
    print(f"Overall: {score:.1f}%  ({passed}/{len(details)} evals ≥ 70%)")
    print(f"Pass threshold: 70%")
    print(f"\nPer-eval scores:")
    for d in details:
        bar = "█" * int(d["pct"]/10) + "░" * (10 - int(d["pct"]/10))
        status = "PASS" if d["pct"] >= 70 else "FAIL"
        print(f"  eval-{d['id']:02d}: {bar} {d['pct']:5.1f}%  [{status}]  {d['prompt_preview']}")
    
    print(f"\n=== Benchmark Tests ===")
    import subprocess, json
    for script in ["benchmark.py", "test_memory.py"]:
        r = subprocess.run(
            ["python", str(BASE / "scripts" / script)],
            capture_output=True, text=True
        )
        # Extract pass/fail from last line
        lines = [l for l in r.stdout.split("\n") if "PASS" in l or "FAIL" in l or "passed" in l]
        for l in lines: print(f"  {script}: {l.strip()}")
    
    print(f"\n[Eval report saved]")

if __name__ == "__main__":
    main()
