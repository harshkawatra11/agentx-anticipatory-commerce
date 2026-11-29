"""Writes the results tables into README.md (between <!-- RESULTS START --> and <!-- RESULTS END -->)
and docs/architecture.md's figures, from outputs/results.json. Run after tools/make_results.py.

    python tools/readme_tables.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def pct(x, d=1):
    return "{:.{}f}%".format(100 * x, d)


def main():
    r = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
    d = r["dev"]
    s, b = d["best"]["summary"], d["baseline"]["summary"]
    lat = r["latency_ms_per_word"]
    # prefer the organisers' scorer's own latency line (outputs/dev_summary.txt) when present
    summ = ROOT / "outputs" / "dev_summary.txt"
    if summ.exists():
        m = re.search(r"latency\s+([\d.]+) ms/word, p95 ([\d.]+) ms", summ.read_text(encoding="utf-8"))
        if m:
            lat = {"mean": float(m.group(1)), "p95": float(m.group(2))}
    out = []
    out.append("| On the public dev set (300 requests) | This agent | Kit baseline |")
    out.append("|---|---|---|")
    out.append("| **Score** (organisers' formula) | **{:.1f}** | {:.1f} |".format(s["score"], b["score"]))
    out.append("| Accuracy of the final answer | {} | {} |".format(pct(s["accuracy"]), pct(b["accuracy"])))
    out.append("| Wrong commits | **{}** | {} |".format(s["wrong_commits"], b["wrong_commits"]))
    out.append("| Earliness (share of the request still to come at the commit) | {} | {} |".format(pct(s["early_share"]), pct(b["early_share"])))
    out.append("| Best possible earliness (oracle) | {} | {} |".format(pct(s["oracle_share"]), pct(b["oracle_share"])))
    out.append("| Searches per request | {:.2f} | {:.2f} |".format(s["searches"], b["searches"]))
    out.append("| Agent time per word (evaluate.py) | {:.2f} ms mean, {:.2f} ms p95 | |".format(lat["mean"], lat["p95"]))
    out.append("")
    out.append("Score ceiling if every request were committed at its oracle word with one search: {:.1f}.".format(d["theoretical_max_score"]))
    out.append("")
    out.append("| By tag | n | Accuracy | Wrong commits | Earliness | Score | Baseline score |")
    out.append("|---|---|---|---|---|---|---|")
    for t in ("plain", "correction", "late_constraint", "code_mixed"):
        x, y = d["best"]["by_tag"][t], d["baseline"]["by_tag"][t]
        out.append("| {} | {} | {} | {} | {} | {:.1f} | {:.1f} |".format(
            t.replace("_", " "), x["requests"], pct(x["accuracy"]), x["wrong_commits"], pct(x["early_share"]), x["score"], y["score"]))
    out.append("")
    out.append("| Commit policy | Score | Accuracy | Wrong commits | Earliness |")
    out.append("|---|---|---|---|---|")
    for k, label in (("best", "best (submitted)"), ("safe", "safe"), ("eager", "eager (option)"),
                     ("always", "commit at one product left"), ("never", "wait for the end")):
        x = d[k]["summary"]
        out.append("| {} | {:.1f} | {} | {} | {} |".format(label, x["score"], pct(x["accuracy"]), x["wrong_commits"], pct(x["early_share"])))
    out.append("")
    out.append("| Synthetic stress (tools/synth.py) | n | Score | Accuracy | Wrong commits | Eager policy wrong commits |")
    out.append("|---|---|---|---|---|---|")
    for k, label in (("seen", "phrasing from dev"), ("held_out", "phrasing not in dev"),
                     ("adversarial", "adversarial wording (ranges, minimums, negation, new markers)"),
                     ("structure", "structures dev never has (second correction, correction after a closing cue)")):
        x = r["stress"][k]["summary"]
        out.append("| {} | {:,} | {:.1f} | {} | {} | {} |".format(label, x["requests"], x["score"], pct(x["accuracy"], 2),
                                                               x["wrong_commits"], r["stress"][k]["eager"]["wrong_commits"]))
    out.append("")
    out.append("| Synonyms removed from the lexicon | Mean accuracy | Wrong commits (worst of 3 seeds) | Mean earliness |")
    out.append("|---|---|---|---|")
    by = {}
    for a in r["lexicon_ablation"]:
        by.setdefault(a["share_removed"], []).append(a)
    for share in sorted(by):
        rows = by[share]
        out.append("| {} | {} | {} | {} |".format(pct(share, 0), pct(sum(x["accuracy"] for x in rows) / len(rows)),
                                                max(x["wrong_commits"] for x in rows),
                                                pct(sum(x["early_share"] for x in rows) / len(rows))))
    out.append("")
    out.append("| Correction risk when one product is left (dev, tools/risk_table.py) | Commits | Later made wrong | Risk |")
    out.append("|---|---|---|---|")
    for k, label in (("past_zone", "after a closing or late-constraint cue, or a resolved correction"),
                     ("slots_left", "some filters still unnamed"), ("all_slots_said", "every filter already named")):
        x = r["risk_table"][k]
        out.append("| {} | {} | {} | {} |".format(label, x["commits"], x["wrong"], pct(x["risk"])))
    block = "\n".join(out)
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(r"<!-- RESULTS START -->.*<!-- RESULTS END -->",
                  "<!-- RESULTS START -->\n" + block.replace("\\", "\\\\") + "\n<!-- RESULTS END -->", text, flags=re.S)
    readme.write_text(text, encoding="utf-8")
    (ROOT / "outputs" / "readme_tables.md").write_text(block + "\n", encoding="utf-8")
    print(block)


if __name__ == "__main__":
    main()
