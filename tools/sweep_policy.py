"""Choose the submitted commit rule ("best") under a hard rule: zero wrong commits.

Every candidate rule is scored on four banks: dev.jsonl, the dev-wording and unseen-wording stress
banks, and the adversarial wording bank (first N of each synthetic bank). A candidate is eligible
only with zero wrong commits on all four and accuracy at least the safe rule's on each. The winner
maximises the smallest score gain over the safe rule across banks; if nothing gains at least
MIN_GAIN, the winner is the safe rule. Writes outputs/policy_sweep.csv and outputs/policy_choice.json.

    python tools/sweep_policy.py [--n 2500]
"""
import argparse
import csv
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, Tools, load_requests, replay, summarise  # noqa: E402

MIN_GAIN = 0.05
SAFE = {"outside_zone": False}


def candidates():
    out = [SAFE]
    for hold, extra, req, mw in itertools.product((2, 3, 4, 5, 6), (0, 2), (True, False), (0, 5)):
        out.append({"outside_zone": True, "hold": hold, "boundary_extra": extra, "require_missing": req,
                    "min_words": mw})
    return out


def banks(n):
    return {"dev": load_requests(), "seen": load_requests(OUT / "synth_seen.jsonl")[:n],
            "held_out": load_requests(OUT / "synth_held_out.jsonl")[:n],
            "adversarial": load_requests(OUT / "synth_adversarial.jsonl")[:n]}


_BANKS = None


def _init(n):
    global _BANKS
    _BANKS = banks(n)


def run_one(cfg):
    from agent import Agent
    rows = []
    for name, reqs in _BANKS.items():
        t = Tools()
        s = summarise(replay(Agent(t, policy="best", policy_cfg=cfg), t, reqs))
        rows.append({"cfg": json.dumps(cfg, sort_keys=True), "bank": name, "score": s["score"],
                     "accuracy": s["accuracy"], "wrong_commits": s["wrong_commits"],
                     "early_share": s["early_share"], "searches": s["searches"]})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2500)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    cands = candidates()
    with Pool(args.workers, initializer=_init, initargs=(args.n,)) as pool:
        results = []
        for k, rows in enumerate(pool.imap_unordered(run_one, cands), 1):
            results += rows
            print("{}/{} {}".format(k, len(cands), rows[0]["cfg"]), flush=True)
    with open(OUT / "policy_sweep.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)
    by = {}
    for r in results:
        by.setdefault(r["cfg"], {})[r["bank"]] = r
    safe = by[json.dumps(SAFE, sort_keys=True)]
    best, best_gain = SAFE, 0.0
    table = []
    for cfg, b in by.items():
        ok = all(b[k]["wrong_commits"] == 0 and b[k]["accuracy"] >= safe[k]["accuracy"] for k in b)
        gain = min(b[k]["score"] - safe[k]["score"] for k in b)
        table.append((cfg, ok, round(gain, 3), {k: (round(b[k]["score"], 2), b[k]["wrong_commits"]) for k in b}))
        if ok and gain > best_gain + 1e-9:
            best, best_gain = json.loads(cfg), gain
    if best_gain < MIN_GAIN:
        best = SAFE
    table.sort(key=lambda x: (-x[1], -x[2]))
    choice = {"winner": best, "min_gain_over_safe": round(best_gain, 3), "rule": __doc__.split("\n\n")[1],
              "per_bank": by[json.dumps(best, sort_keys=True)],
              "top10": [{"cfg": c, "eligible": ok, "min_gain": g, "per_bank": t} for c, ok, g, t in table[:10]]}
    (OUT / "policy_choice.json").write_text(json.dumps(choice, indent=1), encoding="utf-8")
    print("winner", best, "gain", round(best_gain, 3))
    for row in table[:10]:
        print(row)


if __name__ == "__main__":
    main()
