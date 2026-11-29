"""Writes the web demo's static data, so replays and the benchmark page work with no backend:
  web/public/traces/index.json            the dev requests (text, tags, gold) for the list
  web/public/traces/<policy>/<id>.json    the agent's word-by-word trace for each dev request
  web/public/results.json                 a copy of outputs/results.json

    python tools/export_traces.py
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "tools"))
from app.agent_bridge import run_trace  # noqa: E402
from common import load_requests  # noqa: E402

WEB = ROOT / "web" / "public"


def slim(trace):
    """Drop fields the replay view does not read, to keep the files small."""
    for s in trace["steps"]:
        s.pop("out", None)
        s["candidates"] = {"total": s["candidates"]["total"], "top": s["candidates"]["top"][:3]}
    return trace


def main():
    reqs = load_requests()
    (WEB / "traces").mkdir(parents=True, exist_ok=True)
    index = [{"id": r["id"], "text": r["text"], "tags": r["tags"], "target": r["target"],
              "earliest": r["earliest"], "n": len(r["words"]), "filters": r["filters"]} for r in reqs]
    (WEB / "traces" / "index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    for policy in ("best", "safe", "eager"):
        d = WEB / "traces" / policy
        d.mkdir(parents=True, exist_ok=True)
        for r in reqs:
            t = slim(run_trace(r["words"], policy, 4))
            (d / "{}.json".format(r["id"])).write_text(json.dumps(t, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copy(ROOT / "outputs" / "results.json", WEB / "results.json")
    size = sum(p.stat().st_size for p in (WEB / "traces").rglob("*.json"))
    print("wrote {} traces, {:.1f} MB".format(3 * len(reqs), size / 1e6))


if __name__ == "__main__":
    main()
