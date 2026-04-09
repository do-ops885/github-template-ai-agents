#!/usr/bin/env python3
"""Test suite for memory-optimize skill. Run with agent-browser for visual verification."""

import sys
import json
import argparse
from benchmark import benchmark_latency, benchmark_concurrent_writes, benchmark_session_resume, benchmark_gc_effectiveness


def run_all_tests(verbose=False):
    tests = [
        ("Latency", benchmark_latency, {"iters": 100}),
        ("Concurrent Writes", benchmark_concurrent_writes, {"agents": 4, "ops_per_agent": 10}),
        ("Session Resume", benchmark_session_resume, {"iterations": 50}),
        ("GC Effectiveness", benchmark_gc_effectiveness, {"entries": 1000, "stale_ratio": 0.2}),
    ]
    results = []
    for name, fn, kwargs in tests:
        r = fn(**kwargs)
        passed = True
        if name == "Latency" and r["avg_ms"] > 10:
            passed = False
        if name == "Concurrent Writes" and not r["safe"]:
            passed = False
        if name == "Session Resume" and r["resume_success_rate"] < 95:
            passed = False
        results.append({"test": name, "passed": passed, "details": r})
        if verbose:
            status = "PASS" if passed else "FAIL"
            print(f"[{status}] {name}: {json.dumps(r)}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Memory-optimize test suite")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    results = run_all_tests(verbose=args.verbose)
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    print(f"\nResults: {passed}/{total} tests passed")
    sys.exit(0 if passed == total else 1)
