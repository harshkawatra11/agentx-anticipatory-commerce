"""The agent against the kit's interface and rules: return types, no crashes on any input, every
product id from a counted search, no reading of dev or test data, Python 3.9 syntax, stdlib only,
latency, and the search limit."""
import ast
import builtins
import random
import sys
import time
import unittest

import agent as A
from helpers import ROOT, Tools, run_request, shared_agent

STDLIB_OK = {"csv", "difflib", "os", "re", "pathlib", "search", "json", "math", "sys", "unicodedata"}


class TestInterface(unittest.TestCase):
    def test_observe_returns_none_or_dict(self):
        a = shared_agent()
        a.start("x")
        for w in "black Pacevo running shoes size 9 under 4000 please".split():
            o = a.observe(w)
            self.assertTrue(o is None or isinstance(o, dict))
            if o:
                self.assertTrue(set(o) <= {"commit", "filters", "confidence"})

    def test_filters_have_gold_shape(self):
        a = shared_agent()
        a.start("x")
        o = None
        for w in "black Pacevo running shoes size nine under four thousand".split():
            o = a.observe(w)
        self.assertEqual(set(o["filters"]), {"category", "colour", "size", "brand", "max_price"})
        self.assertIsInstance(o["filters"]["max_price"], int)
        self.assertIsInstance(o["filters"]["size"], str)

    def test_confidence_in_unit_interval(self):
        a = shared_agent()
        a.start("x")
        for w in "show me olive Urbanyx size 6 UK slides not more than seven hundred".split():
            c = a.observe(w)["confidence"]
            self.assertGreaterEqual(c, 0.0)
            self.assertLessEqual(c, 1.0)

    def test_finish_returns_str_or_none(self):
        a = shared_agent()
        a.start("x")
        a.observe("hello")
        r = a.finish()
        self.assertTrue(r is None or isinstance(r, str))

    def test_finish_with_no_words(self):
        a = shared_agent()
        a.start("x")
        self.assertIsNone(a.finish())

    def test_start_resets_state(self):
        a = shared_agent()
        run_request("show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy", a)
        a.start("next")
        self.assertEqual(a.words, [])
        self.assertIsNone(a.committed)
        self.assertEqual(a.searches_used, 0)

    def test_repeated_start_without_finish(self):
        a = shared_agent()
        a.start("a")
        a.observe("black")
        a.start("b")
        commits, final, outs, s = run_request("I need Pacevo navy tshirt medium, below eight hundred. no, change that to large", a)
        self.assertEqual(final, "P0278")

    def test_commit_repeats_same_id_after_commit(self):
        a = shared_agent()
        commits, final, outs, s = run_request(
            "show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy", a)
        ids = [o.get("commit") for o in outs if o.get("commit")]
        self.assertTrue(ids)
        self.assertEqual(len(set(ids)), 1)

    def test_empty_and_odd_words(self):
        a = shared_agent()
        a.start("x")
        for w in ["", "   ", ",", "...", "₹", "!!!", "\U0001F45F", "black", None]:
            try:
                o = a.observe(w)
            except Exception as e:  # pragma: no cover
                self.fail("observe crashed on {!r}: {}".format(w, e))
            self.assertTrue(o is None or isinstance(o, dict))
        a.finish()


class TestFuzz(unittest.TestCase):
    def test_ten_thousand_random_requests_never_crash(self):
        rng = random.Random(42)
        vocab = ("black navy blue size 9 UK XL M under 2000 2k forty five hundred sorry oops no wait I mean "
                 "Pacevo Strydo Urbanyx tshirt shirt slides jeans 32 waist hoodie dekho kaala saadhe teen hazaar "
                 "tak se kam ke andar, . ? ₹500 rs 1,500 0.8k also oh and make that actually rather nahi "
                 "matlab for my brother please काला xx 3xl lakh grand a half point").split()
        a = shared_agent()
        for i in range(10000):
            words = [rng.choice(vocab) for _ in range(rng.randint(1, 18))]
            a.tools.searches = 0
            a.start(str(i))
            for w in words:
                o = a.observe(w)
                assert o is None or isinstance(o, dict)
            r = a.finish()
            assert r is None or isinstance(r, str)
            assert a.tools.searches <= a.params["max_searches"]


class SpyTools(Tools):
    """Records every product id any search returned."""

    def __init__(self):
        Tools.__init__(self)
        self.seen_ids = set()

    def search(self, query="", filters=None, k=10):
        hits = Tools.search(self, query, filters, k)
        self.seen_ids |= {h["product_id"] for h in hits}
        return hits


class TestSearchAccounting(unittest.TestCase):
    def test_every_id_comes_from_a_counted_search(self):
        from helpers import load_requests
        tools = SpyTools()
        a = A.Agent(tools)
        for req in load_requests()[:120]:
            tools.searches = 0
            tools.seen_ids = set()
            a.start(req["id"])
            ids = []
            for w in req["words"]:
                o = a.observe(w)
                if o and o.get("commit"):
                    ids.append(o["commit"])
            ids.append(a.finish())
            for pid in ids:
                if pid is not None:
                    self.assertIn(pid, tools.seen_ids, req["id"])
            self.assertGreaterEqual(tools.searches, 1)

    def test_search_limit_is_respected(self):
        for limit in (1, 2, 3):
            tools = Tools()
            a = A.Agent(tools, max_searches=limit)
            a.start("x")
            for w in "zzz qqq unknown words that match nothing at all".split():
                a.observe(w)
            a.finish()
            self.assertLessEqual(tools.searches, limit)

    def test_one_search_per_request_on_dev(self):
        from helpers import load_requests, replay, summarise
        tools = Tools()
        res = replay(A.Agent(tools), tools, load_requests())
        self.assertLessEqual(summarise(res)["searches"], 1.01)


class TestRules(unittest.TestCase):
    def test_agent_never_opens_dev_or_test_data(self):
        opened = []
        real_open = builtins.open

        def spy(path, *a, **k):
            opened.append(str(path))
            return real_open(path, *a, **k)

        builtins.open = spy
        try:
            a = A.Agent(Tools())
            run_request("black Pacevo running shoes size nine under four thousand please", a)
        finally:
            builtins.open = real_open
        for p in opened:
            low = p.lower().replace("\\", "/")
            self.assertNotIn("dev.jsonl", low)
            self.assertNotIn("test", low.split("/")[-1])
            self.assertNotIn("synth", low)

    def test_source_does_not_mention_dev_data(self):
        src = (ROOT / "agent.py").read_text(encoding="utf-8")
        self.assertNotIn("dev.jsonl\"", src)
        self.assertNotIn("open(\"dev", src)

    def test_python39_syntax(self):
        src = (ROOT / "agent.py").read_text(encoding="utf-8")
        ast.parse(src, feature_version=(3, 9))

    def test_standard_library_only(self):
        tree = ast.parse((ROOT / "agent.py").read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names |= {n.name.split(".")[0] for n in node.names}
            elif isinstance(node, ast.ImportFrom):
                names.add((node.module or "").split(".")[0])
        stdlib = getattr(sys, "stdlib_module_names", None)
        for n in names:
            if stdlib is not None and n != "search":
                self.assertIn(n, stdlib, n)
            self.assertIn(n, STDLIB_OK | (set(stdlib) if stdlib else set()), n)

    def test_no_dashes_in_agent_source(self):
        src = (ROOT / "agent.py").read_text(encoding="utf-8")
        self.assertNotIn(chr(0x2014), src)  # em dash
        self.assertNotIn(chr(0x2013), src)  # en dash


class TestLatency(unittest.TestCase):
    def test_p95_under_two_ms_per_word(self):
        from helpers import load_requests
        a = A.Agent(Tools())
        times = []
        for req in load_requests()[:100]:
            a.tools.searches = 0
            a.start(req["id"])
            for w in req["words"]:
                t0 = time.perf_counter()
                a.observe(w)
                times.append(time.perf_counter() - t0)
            a.finish()
        times.sort()
        self.assertLess(times[int(0.95 * (len(times) - 1))], 0.002)


if __name__ == "__main__":
    unittest.main()
