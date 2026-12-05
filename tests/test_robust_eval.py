"""Regressions found by the independent 1,000-request evaluations (tools/robust_eval.py), and the
evaluation itself."""
import unittest

from helpers import ROOT, Tools, agent_mod, final_filters, load_requests, replay, run_request, shared_agent, summarise

BASE = "black Pacevo running shoes size 9 "
CASES = [
    # budget wording
    (BASE + "no higher than 2500", "max_price", 2500),
    (BASE + "not greater than 2500", "max_price", 2500),
    (BASE + "capped at 2500", "max_price", 2500),
    (BASE + "my limit is 2500", "max_price", 2500),
    (BASE + "lower than 3000", "max_price", 3000),
    (BASE + "2500 or below", "max_price", 2500),
    (BASE + "up to \u20b9 2000", "max_price", 2000),
    (BASE + "\u20b9 2000", "max_price", 2000),
    (BASE + "less than uh 1500", "max_price", 1500),
    (BASE + "no um higher than 4500", "max_price", 4500),
    # words that look like other things
    ("Urbanyx olive jacket size S lower than 3000", "category", "jackets"),
    (BASE + "under 5000, my lower back hurts", "category", "running shoes"),
    (BASE + "under 5000, keep the top quality", "category", "running shoes"),
    (BASE + "under 5000, I run a coffee shop", "colour", "black"),
    (BASE + "under 5000, for the steel plant", "colour", "black"),
    ("Tanaro black t-shirt XL 2000 max no rush, I already own a bag", "category", "t-shirts"),
    ("Mehrin yellow gown size XS under 3000", "category", "dresses"),
    ("Strydo blue shoes for running size 8", "category", "running shoes"),
    # numbers that are not filters
    (BASE + "under 5000, the sale ends at 9 pm", "size", "9"),
    ("black Pacevo running shoes size 7, I need it in 3 days", "size", "7"),
    ("black Pacevo running shoes size 7, I live on floor 11", "size", "7"),
    # sizes
    ("navy Kudova sneakers size 7, I mean in a 8", "size", "8"),
    ("grey Pacevo sneakers under 3000 size number 11", "size", "11"),
    ("navy Strydo sandals size ten, let me change that size uh 7", "size", "7"),
    # refusals said last
    ("grey Tanaro jeans size 32, black nahi", "colour", "grey"),
    ("pink Northweft shirt size S under 1500, no black please", "colour", "pink"),
]


class TestRegressions(unittest.TestCase):
    def test_cases(self):
        for text, slot, want in CASES:
            with self.subTest(text=text):
                self.assertEqual(final_filters(text).get(slot), want)

    def test_or_below_is_not_a_correction(self):
        R = agent_mod.Parser(agent_mod.load_catalogue_rows()).parse("green sneakers 1900 or below".split(), final=True)
        self.assertEqual(R.markers, [])

    def test_or_below_does_not_license_an_early_commit(self):
        commits, final, outs, s = run_request(
            "navy Urbanyx jeans Rs 1900 or below thirty four waist. change of mind, 36 waist", shared_agent())
        self.assertEqual([c for c in commits if c[1] != final], [])


class TestRobustEval(unittest.TestCase):
    def test_thousand_requests(self):
        reqs = load_requests(ROOT / "eval" / "robust1000.jsonl")
        self.assertEqual(len(reqs), 1000)
        tools = Tools()
        results = replay(agent_mod.Agent(tools), tools, reqs)
        self.assertEqual(summarise(results)["accuracy"], 1.0)
        # wrong commits only where the shopper corrects after sounding finished (see docs/robust-eval.md)
        outside = [r["id"] for r in results if r["wrong_commits"] and "trap" not in r["tags"]]
        self.assertEqual(outside, [])

    def test_unknown_word_after_a_closing_phrase_blocks_the_commit(self):
        a = shared_agent()
        commits, final, outs, s = run_request(
            "send me black Horavo watch under 2400 please. ugh, brown", a)
        self.assertEqual([c for c in commits if c[1] != final], [])

    def test_late_bank_is_measured_not_hidden(self):
        reqs = load_requests(ROOT / "eval" / "late_corrections.jsonl")
        self.assertEqual(len(reqs), 1000)
        tools = Tools()
        s = summarise(replay(agent_mod.Agent(tools), tools, reqs))
        self.assertEqual(s["accuracy"], 1.0)
        self.assertLessEqual(s["wrong_commits"], 251)  # docs/robust-eval.md; must not get worse


if __name__ == "__main__":
    unittest.main()
