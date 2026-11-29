"""Builds outputs/results.json: every number the README, the demo's benchmark page and the abstract
quote. Nothing in those places is typed by hand.

    python tools/make_results.py            (about two minutes)
"""
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import KIT, OUT, Tools, by_tag, load_requests, replay, summarise  # noqa: E402
import agent as A  # noqa: E402
import synth  # noqa: E402
import risk_table  # noqa: E402

sys.path.insert(0, str(KIT))
import evaluate as kit_evaluate  # noqa: E402  the organiser's baseline agent


def rnd(d):
    if isinstance(d, dict):
        return {k: rnd(v) for k, v in d.items()}
    if isinstance(d, list):
        return [rnd(v) for v in d]
    if isinstance(d, float):
        return round(d, 4)
    return d


def run(agent_cls_or_obj, reqs, **params):
    tools = Tools()
    agent = agent_cls_or_obj(tools, **params) if callable(agent_cls_or_obj) else agent_cls_or_obj
    if not callable(agent_cls_or_obj):
        agent.tools = tools
    return replay(agent, tools, reqs)


def lexicon_ablation(reqs, shares=(0.0, 0.1, 0.25, 0.5), seeds=(1, 2, 3)):
    """Remove a share of the agent's synonyms (never the catalogue's own values) and rerun dev."""
    rows = []
    cat_values = set()
    for r in A.load_catalogue_rows():
        for s in ("category", "colour", "brand"):
            cat_values.add(tuple(r[s].lower().split()))
    for share in shares:
        for seed in seeds if share else (0,):
            tools = Tools()
            agent = A.Agent(tools)
            P = agent.parser
            synonyms = sorted(k for k, v in P.phrases.items() if k not in cat_values and v[0] in ("category", "colour"))
            drop = random.Random(seed).sample(synonyms, int(share * len(synonyms)))
            for k in drop:
                del P.phrases[k]
            P.prefixes = {}
            for key in P.phrases:
                for i in range(1, len(key)):
                    P.prefixes.setdefault(key[:i], set()).add(P.phrases[key][:2])
            s = summarise(replay(agent, tools, reqs))
            rows.append({"share_removed": share, "seed": seed, "removed": len(drop), "score": s["score"],
                         "accuracy": s["accuracy"], "wrong_commits": s["wrong_commits"],
                         "early_share": s["early_share"]})
    return rows


def main():
    t0 = time.time()
    dev = load_requests()
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M"), "dev": {}, "notes": {}}

    # policies and the organiser's baseline on dev
    results = {}
    for pol in ("best", "safe", "eager", "always", "never"):
        results[pol] = run(A.Agent, dev, policy=pol)
    results["baseline"] = run(kit_evaluate.BaselineAgent, dev)
    for k, res in results.items():
        out["dev"][k] = {"summary": summarise(res), "by_tag": by_tag(res)}
    n = len(dev)
    out["dev"]["theoretical_max_score"] = 100 * sum(0.4 + 0.6 * (len(r["words"]) - r["earliest"]) / len(r["words"]) for r in dev) / n

    # per-request view for charts (safe policy)
    rows = []
    for r, req in zip(results["best"], dev):
        first = r["commits"][0][0] if r["commits"] else None
        rows.append({"id": r["id"], "tags": r["tags"], "n": r["words"], "earliest": req["earliest"],
                     "commit_at": first, "early_words": r["early_words"], "correct": r["correct"],
                     "oracle_words": r["words"] - req["earliest"]})
    out["dev"]["requests"] = rows
    hist = {}
    for row in rows:
        hist[row["early_words"]] = hist.get(row["early_words"], 0) + 1
    out["dev"]["early_words_histogram"] = [{"early_words": k, "requests": v} for k, v in sorted(hist.items())]
    ohist = {}
    for row in rows:
        ohist[row["oracle_words"]] = ohist.get(row["oracle_words"], 0) + 1
    out["dev"]["oracle_words_histogram"] = [{"early_words": k, "requests": v} for k, v in sorted(ohist.items())]

    # latency per word on dev
    agent = A.Agent(Tools())
    times = []
    for req in dev:
        agent.start(req["id"])
        for w in req["words"]:
            a = time.perf_counter()
            agent.observe(w)
            times.append(time.perf_counter() - a)
        agent.finish()
    times.sort()
    out["latency_ms_per_word_in_process"] = {"mean": 1000 * statistics.mean(times),
                                             "p95": 1000 * times[int(0.95 * (len(times) - 1))],
                                             "max": 1000 * times[-1], "words": len(times)}
    out["latency_ms_per_word"] = dict(out["latency_ms_per_word_in_process"])
    summ = OUT / "dev_summary.txt"  # prefer the organisers' scorer's own measurement when present
    if summ.exists():
        import re
        m = re.search(r"latency\s+([\d.]+) ms/word, p95 ([\d.]+) ms", summ.read_text(encoding="utf-8"))
        if m:
            out["latency_ms_per_word"] = {"mean": float(m.group(1)), "p95": float(m.group(2)),
                                          "source": "kit/evaluate.py on dev.jsonl (outputs/dev_summary.txt)"}

    # synthetic stress, both wording banks
    out["stress"] = {}
    for bank, seed, size in (("seen", 7, 5000), ("held_out", 1007, 5000), ("adversarial", 2007, 5000),
                             ("structure", 3007, 1000)):
        g = synth.Gen(seed, bank)
        make = {"adversarial": g.make_adversarial, "structure": g.make_structure}.get(bank, g.make)
        reqs = [make(i) for i in range(size)]
        res = run(A.Agent, reqs)
        base = run(kit_evaluate.BaselineAgent, reqs[:1000])
        if bank == "adversarial":
            tags = {}
            for r in res:
                for tg in r["tags"]:
                    if tg.startswith("trap_"):
                        row = tags.setdefault(tg, {"requests": 0, "wrong_commits": 0, "correct": 0})
                        row["requests"] += 1
                        row["wrong_commits"] += r["wrong_commits"]
                        row["correct"] += int(r["correct"])
            out.setdefault("adversarial_traps", tags)
        out["stress"][bank] = {"summary": summarise(res), "by_tag": by_tag(res),
                               "baseline_first_1000": summarise(base)}
        eager = run(A.Agent, reqs, policy="eager")
        out["stress"][bank]["eager"] = summarise(eager)

    out["risk_table"] = risk_table.main()
    out["lexicon_ablation"] = lexicon_ablation(dev)
    out["notes"]["runtime_s"] = round(time.time() - t0, 1)
    OUT.mkdir(exist_ok=True)
    with open(OUT / "results.json", "w", encoding="utf-8") as fh:
        json.dump(rnd(out), fh, indent=1)
    s = out["dev"]["best"]["summary"]
    print("dev safe score {:.1f} acc {:.3f} wrong {} | baseline {:.1f} | max {:.1f}".format(
        s["score"], s["accuracy"], s["wrong_commits"], out["dev"]["baseline"]["summary"]["score"],
        out["dev"]["theoretical_max_score"]))
    for b in ("seen", "held_out", "adversarial", "structure"):
        ss = out["stress"][b]["summary"]
        print("stress", b, "score {:.1f} acc {:.4f} wrong {}".format(ss["score"], ss["accuracy"], ss["wrong_commits"]))
    for row in out["lexicon_ablation"]:
        print("ablation", row)
    print("written", OUT / "results.json", "in", out["notes"]["runtime_s"], "s")


if __name__ == "__main__":
    main()
