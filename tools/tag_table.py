"""Per-tag table (n, accuracy, wrong commits, score) from evaluate.py --log files, as Markdown.

    python -X utf8 tools/tag_table.py eval/finals_blind.jsonl best=outputs/finals_first_run.jsonl \
        strict=outputs/finals_first_run_strict.jsonl
"""
import json
import sys


def read(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


data = read(sys.argv[1])
runs = [(name, {r["id"]: r for r in read(path)}) for name, path in (a.split("=", 1) for a in sys.argv[2:])]
print("| Tag | n | " + " | ".join("{0} accuracy | {0} wrong commits | {0} score".format(n) for n, _ in runs) + " |")
print("|---|" + "---:|" * (1 + 3 * len(runs)))
for tag in ["all"] + list(dict.fromkeys(t for q in data for t in q["tags"])):
    ids = [q["id"] for q in data if tag == "all" or tag in q["tags"]]
    cells = []
    for _, log in runs:
        rows = [log[i] for i in ids]
        cells.append("{:.1%} | {} | {:.1f}".format(sum(r["correct"] for r in rows) / len(rows),
                     sum(r["wrong_commits"] for r in rows), 100 * sum(r["score"] for r in rows) / len(rows)))
    print("| {} | {} | {} |".format(tag, len(ids), " | ".join(cells)))
