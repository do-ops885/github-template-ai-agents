#!/usr/bin/env python3
"""eval_skill.py — Skill Evaluator for benchmark-builder skill."""
import re, json, os, sys

def score_assertion(text, assertion):
    if assertion["type"] == "contains_all":
        words = assertion["text"]
        found = sum(1 for w in words if w.lower() in text.lower())
        return found / len(words), f"{found}/{len(words)}"
    elif assertion["type"] == "contains_any":
        found = sum(1 for w in assertion["text"] if w.lower() in text.lower())
        return found / len(assertion["text"]), f"{found}/{len(assertion['text'])}"
    elif assertion["type"] == "regex":
        return 1.0 if re.search(assertion["pattern"], text) else 0.0, "found" if re.search(assertion["pattern"], text) else "not found"
    return 0.0, "unknown"

def eval_skill(skill_path):
    skill_md = open(f"{skill_path}/SKILL.md").read().lower()
    evals = json.load(open(f"{skill_path}/scripts/evals/evals.json"))

    results = []
    for e in evals["evals"]:
        combined = (e["prompt"].lower() + " " + e.get("context", "").lower() + " " + skill_md)
        scores_list = [score_assertion(combined, a) for a in e["assertions"]]
        # fix: zip scores with assertions
        scores_zipped = list(zip(e["assertions"], scores_list))
        weighted = sum(s * assertion["weight"] for assertion, (s, _) in scores_zipped) / sum(a["weight"] for a in e["assertions"])
        name = e["prompt"].split("\n")[0][:50]
        status = "PASS" if weighted >= (e.get("threshold") or 0.7) else "FAIL"
        bar = "█" * int(weighted * 10) + "░" * (10 - int(weighted * 10))
        print(f"  eval-{e['id']:02d}: {bar} {weighted*100:5.1f}%  [{status}] {name}")
        results.append({"id": e["id"], "score": weighted, "status": status})

    overall = sum(r["score"] for r in results) / len(results)
    total_pass = sum(1 for r in results if r["status"] == "PASS")
    threshold = evals.get("pass_threshold", 0.7)
    print(f"\nOverall: {overall*100:.1f}%  ({total_pass}/{len(results)} evals >= {threshold*100:.0f}%)")
    print("Pass" if overall >= threshold else "FAIL")

    # Write report
    os.makedirs("/home/.z/workspaces/con_hR7KMcov1vHe0682/benchmark-builder-workspace", exist_ok=True)
    with open("/home/.z/workspaces/con_hR7KMcov1vHe0682/benchmark-builder-workspace/eval_report.md", "w") as f:
        f.write(f"# benchmark-builder Skill Eval Report\n\nOverall: {overall*100:.1f}%\n\n")
        for r in results:
            f.write(f"- eval-{r['id']:02d}: {r['score']*100:.1f}% [{r['status']}]\n")
    print(f"\n[Eval report saved]")
    return overall >= threshold

if __name__ == "__main__":
    skill_path = sys.argv[1] if len(sys.argv) > 1 else "/home/workspace/Skills/benchmark-builder"
    eval_skill(skill_path)
