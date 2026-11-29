"""Shared helpers for the offline tools: paths, data loading, and an in-process replay that
mirrors kit/evaluate.py (same scoring formula, same search accounting)."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "kit"
OUT = ROOT / "outputs"
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(ROOT))

import search as kit_search  # noqa: E402  (the organiser's search over catalogue.csv)

W_CORRECT, W_EARLY, P_WRONG, P_WASTE = 0.4, 0.6, 1.0, 0.02


class Tools(object):
    def __init__(self):
        self.searches = 0

    def search(self, query="", filters=None, k=10):
        self.searches += 1
        return kit_search.search(query, filters, k)

    def record_search(self, n=1):
        self.searches += n


def load_requests(path=None):
    path = Path(path) if path else KIT / "dev.jsonl"
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def score_one(req, commits, final, searches):
    n, target = len(req["words"]), req["target"]
    correct = final == target
    wrong = sum(1 for _, c in commits if c != target)
    first_right = next((t for t, c in commits if c == target), None)
    early = n - first_right if correct and not wrong and first_right else 0
    wasted = max(0, searches - 1)
    score = (W_CORRECT + W_EARLY * early / n if correct else 0) - P_WRONG * wrong - P_WASTE * min(wasted, 10)
    return {"id": req["id"], "tags": req.get("tags", []), "words": n, "target": target, "final": final,
            "correct": correct, "commits": commits, "wrong_commits": wrong, "early_words": early,
            "early_share": early / n, "oracle_share": (n - req["earliest"]) / n if "earliest" in req else None,
            "searches": searches, "wasted": wasted, "score": score}


def replay(agent, tools, requests, keep_trace=False):
    results = []
    for req in requests:
        tools.searches = 0
        agent.start(req["id"])
        commits, current = [], None
        for t, word in enumerate(req["words"], 1):
            out = agent.observe(word)
            if out and out.get("commit") and out["commit"] != current:
                current = out["commit"]
                commits.append((t, current))
        final = agent.finish() or current
        r = score_one(req, commits, final, tools.searches)
        if keep_trace:
            r["trace"] = list(agent.trace)
            r["text"] = req.get("text")
            r["gold"] = req.get("filters")
            r["earliest"] = req.get("earliest")
        results.append(r)
    return results


def summarise(results):
    n = len(results) or 1
    oracle = [r["oracle_share"] for r in results if r["oracle_share"] is not None]
    return {
        "requests": len(results),
        "accuracy": sum(r["correct"] for r in results) / n,
        "wrong_commits": sum(r["wrong_commits"] for r in results),
        "requests_with_wrong_commit": sum(1 for r in results if r["wrong_commits"]),
        "early_share": sum(r["early_share"] for r in results) / n,
        "oracle_share": sum(oracle) / len(oracle) if oracle else None,
        "searches": sum(r["searches"] for r in results) / n,
        "score": 100 * sum(r["score"] for r in results) / n,
    }


def by_tag(results):
    tags = sorted({t for r in results for t in r["tags"]}) + ["plain"]
    out = {}
    for tag in tags:
        rows = [r for r in results if (tag in r["tags"]) or (tag == "plain" and not r["tags"])]
        if rows:
            out[tag] = summarise(rows)
    return out
