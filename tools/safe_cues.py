"""Find words and word pairs that, in dev.jsonl, are never followed by a correction marker.

A word is a candidate closing or late-constraint cue when it appears after the first filter value
at least MIN_COUNT times and no correction marker ever comes later in the same request. Output:
outputs/safe_cue_candidates.csv (word or pair, occurrences, later corrections), sorted by count.
Only add a candidate to SAFE_WORDS / SAFE_PAIRS in agent.py if it is closing or late-constraint
language (see the plan); slot words and bare prepositions are never added.

    python tools/safe_cues.py
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import KIT, OUT  # noqa: E402
import agent as A  # noqa: E402

MIN_COUNT = 4


def main():
    P = A.Parser(A.load_catalogue_rows())
    seen, later = Counter(), Counter()
    with open(KIT / "dev.jsonl", encoding="utf-8") as fh:
        reqs = [json.loads(x) for x in fh if x.strip()]
    for r in reqs:
        toks = A.tokenize(r["words"])
        R = P.parse(r["words"], final=True)
        first = min((m.end for m in R.mentions), default=len(toks))
        marks = [m[0] for m in R.markers]
        in_mention = {k for m in R.mentions for k in range(m.start, m.end)}
        for k in range(first, len(toks)):
            if k in in_mention:
                continue
            keys = [(toks[k].w,)]
            if k + 1 < len(toks):
                keys.append((toks[k].w, toks[k + 1].w))
            after = any(p > k for p in marks)
            for key in keys:
                seen[key] += 1
                later[key] += after
    rows = []
    for key, c in seen.items():
        if c < MIN_COUNT or later[key]:
            continue
        known = (len(key) == 1 and key[0] in A.SAFE_WORDS) or (len(key) == 2 and key in A.SAFE_PAIRS)
        rows.append((" ".join(key), c, later[key], "already" if known else "new"))
    rows.sort(key=lambda x: -x[1])
    OUT.mkdir(exist_ok=True)
    with open(OUT / "safe_cue_candidates.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cue", "occurrences", "later_corrections", "status"])
        w.writerows(rows)
    for row in rows:
        if row[3] == "new":
            print(row)
    return rows


if __name__ == "__main__":
    main()
