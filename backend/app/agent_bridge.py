"""Runs the scored agent (agent.py at the repo root) word by word and returns a full trace for the
web demo. The demo never changes the agent: it calls the same class the scorer loads."""
import csv
import sys
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "kit"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import search as kit_search  # noqa: E402  the organiser's local search
from agent import Agent  # noqa: E402

POLICIES = ("best", "strict", "safe", "eager", "always", "never")


class LoggedTools:
    """The harness Tools, plus a log of every search for the UI."""

    def __init__(self) -> None:
        self.searches = 0
        self.log: list[dict[str, Any]] = []
        self.word_index = 0

    def search(self, query: str = "", filters: dict | None = None, k: int = 10) -> list[dict]:
        self.searches += 1
        hits = kit_search.search(query, filters, k)
        self.log.append({"at_word": self.word_index, "query": query, "filters": dict(filters or {}),
                         "k": k, "hits": len(hits), "phase": "finish" if self.word_index < 0 else "live"})
        return hits

    def record_search(self, n: int = 1) -> None:
        self.searches += n


@lru_cache(maxsize=1)
def catalogue() -> dict[str, dict]:
    with open(ROOT / "kit" / "catalogue.csv", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["price"] = int(r["price"])
    return {r["product_id"]: r for r in rows}


_agents: dict[tuple, Agent] = {}
_lock = threading.Lock()


def _agent(policy: str, max_searches: int) -> Agent:
    key = (policy, max_searches)
    with _lock:
        if key not in _agents:
            _agents[key] = Agent(None, policy=policy, max_searches=max_searches, trace=True)
        return _agents[key]


def run_trace(words: list[str], policy: str = "best", max_searches: int = 4) -> dict[str, Any]:
    if policy not in POLICIES:
        policy = "best"
    max_searches = max(1, min(10, int(max_searches)))
    words = [w for w in (str(x) for x in words) if w.strip()][:80]
    tools = LoggedTools()
    with _lock:
        a = _agents.get((policy, max_searches)) or None
    a = _agent(policy, max_searches)
    with _lock:  # one agent object per setting, so replays must not interleave
        a.tools = tools
        a.start("live")
        steps = []
        for i, w in enumerate(words, 1):
            tools.word_index = i
            out = a.observe(w)
            step = dict(a.last_trace or {})
            step["out"] = out
            steps.append(step)
        before = tools.searches
        tools.word_index = -1
        final_id = a.finish() if words else None
        committed_id = a.committed["product_id"] if a.committed else None
        commit_t = a.commit_t
    cat = catalogue()
    n = len(words)
    final_check = None
    if committed_id is not None:
        final_check = "verified" if final_id == committed_id and tools.searches == before else "re-searched"
    return {
        "words": words,
        "policy": policy,
        "max_searches": max_searches,
        "steps": steps,
        "committed": {"product": cat.get(committed_id), "at": commit_t,
                      "words_early": (n - commit_t) if commit_t else 0} if committed_id else None,
        "final": cat.get(final_id) if final_id else None,
        "final_check": final_check,
        "searches": tools.searches,
        "search_log": tools.log,
    }
