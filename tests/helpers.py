"""Shared test helpers. Tests use only the standard library (unittest)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "kit"), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

import agent as agent_mod  # noqa: E402
from common import Tools, load_requests, replay, summarise, by_tag  # noqa: E402,F401

_PARSER = None
_AGENT = None


def parser():
    global _PARSER
    if _PARSER is None:
        _PARSER = agent_mod.Parser(agent_mod.load_catalogue_rows())
    return _PARSER


def shared_agent(**params):
    """One agent instance reused across tests, like the harness does across requests."""
    global _AGENT
    if params:
        return agent_mod.Agent(Tools(), **params)
    if _AGENT is None:
        _AGENT = agent_mod.Agent(Tools())
    return _AGENT


def final_filters(text):
    """What the agent reads from a complete request."""
    words = text.split()
    P = parser()
    R = P.parse(words, final=True)
    a = shared_agent()
    a.start("t")
    a.words = list(words)
    return a._final_filters(R)


def run_request(text, agent=None, target=None):
    """Feed a request word by word; return (commits, final_id, outputs)."""
    a = agent or shared_agent()
    tools = a.tools
    tools.searches = 0
    a.start("t")
    commits, outs, current = [], [], None
    for t, w in enumerate(text.split(), 1):
        o = a.observe(w)
        outs.append(o)
        if o and o.get("commit") and o["commit"] != current:
            current = o["commit"]
            commits.append((t, current))
    final = a.finish() or current
    return commits, final, outs, tools.searches


def add_cases(cls, name, cases, fn):
    """Attach one test method per case so every case is reported on its own."""
    for i, case in enumerate(cases):
        def make(c):
            def test(self):
                fn(self, *c) if isinstance(c, tuple) else fn(self, c)
            return test
        slug = "".join(ch if ch.isalnum() else "_" for ch in str(case[0] if isinstance(case, tuple) else case))[:40]
        setattr(cls, "test_{}_{:03d}_{}".format(name, i, slug), make(case))
