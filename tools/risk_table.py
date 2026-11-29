"""Measure the correction risk used by the commit rule (RISK_* constants in agent.py).

Replays dev.jsonl with policy "always" (commit the moment one product is left) and, for every
early commit, records which risk bucket the agent was in and whether a correction later turned
that commit wrong. Writes outputs/risk_table.json.

    python tools/risk_table.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUT, Tools, load_requests  # noqa: E402
from agent import Agent  # noqa: E402


def bucket(agent, R):
    if (bool(R.markers) and not R.open_correction) or R.safe_at >= 0:
        return "past_zone"
    return "slots_left" if agent._missing_slots(R) >= 1 else "all_slots_said"


def main(path=None):
    reqs = load_requests(path)
    tools = Tools()
    agent = Agent(tools, policy="always")
    table = {}
    for req in reqs:
        tools.searches = 0
        agent.start(req["id"])
        first = None
        for t, w in enumerate(req["words"], 1):
            out = agent.observe(w)
            if first is None and out.get("commit"):
                first = (t, out["commit"], bucket(agent, agent.reading))
        agent.finish()
        if first is None or first[0] >= len(req["words"]):
            continue
        t, pid, b = first
        row = table.setdefault(b, {"commits": 0, "wrong": 0, "earliness_if_right": 0.0})
        row["commits"] += 1
        if pid != req["target"]:
            row["wrong"] += 1
        else:
            row["earliness_if_right"] += (len(req["words"]) - t) / len(req["words"])
    for b, row in table.items():
        row["risk"] = round(row["wrong"] / row["commits"], 3) if row["commits"] else None
        row["mean_earliness_if_right"] = round(row["earliness_if_right"] / max(1, row["commits"] - row["wrong"]), 3)
        row["net_value"] = round(0.6 * row["earliness_if_right"] - 1.0 * row["wrong"], 2)
        del row["earliness_if_right"]
    OUT.mkdir(exist_ok=True)
    with open(OUT / "risk_table.json", "w", encoding="utf-8") as fh:
        json.dump(table, fh, indent=2)
    for b in ("past_zone", "slots_left", "all_slots_said"):
        print(b, table.get(b))
    return table


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
