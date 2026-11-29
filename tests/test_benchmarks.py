"""End-to-end: the dev set and synthetic stress sets, with the acceptance targets."""
import json
import tempfile
import unittest
from pathlib import Path

import agent as A
from helpers import ROOT, Tools, by_tag, load_requests, replay, summarise


class TestDev(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tools = Tools()
        cls.res = replay(A.Agent(tools), tools, load_requests())
        cls.s = summarise(cls.res)
        cls.tags = by_tag(cls.res)

    def test_zero_wrong_commits(self):
        self.assertEqual(self.s["wrong_commits"], 0)

    def test_accuracy(self):
        self.assertGreaterEqual(self.s["accuracy"], 0.99)

    def test_beats_baseline_by_a_wide_margin(self):
        self.assertGreater(self.s["score"], 43.0)

    def test_accuracy_per_tag(self):
        for tag, s in self.tags.items():
            self.assertGreaterEqual(s["accuracy"], 0.98, tag)
            self.assertEqual(s["wrong_commits"], 0, tag)

    def test_corrections_score_at_least_plain(self):
        self.assertGreaterEqual(self.tags["correction"]["score"], 40.0)

    def test_commits_only_target(self):
        for r in self.res:
            for t, pid in r["commits"]:
                self.assertEqual(pid, r["target"], r["id"])


class TestStress(unittest.TestCase):
    """Fresh synthetic requests generated here, in both wording banks."""

    @classmethod
    def setUpClass(cls):
        import synth
        cls.results = {}
        for bank, seed in (("seen", 101), ("held_out", 202)):
            g = synth.Gen(seed, bank)
            reqs = [g.make(i) for i in range(400)]
            tools = Tools()
            cls.results[bank] = summarise(replay(A.Agent(tools), tools, reqs))

    def test_seen_bank_zero_wrong(self):
        self.assertEqual(self.results["seen"]["wrong_commits"], 0)

    def test_held_out_bank_zero_wrong(self):
        self.assertEqual(self.results["held_out"]["wrong_commits"], 0)

    def test_seen_bank_accuracy(self):
        self.assertGreaterEqual(self.results["seen"]["accuracy"], 0.99)

    def test_held_out_bank_accuracy(self):
        self.assertGreaterEqual(self.results["held_out"]["accuracy"], 0.98)


class TestPolicies(unittest.TestCase):
    def test_policy_order(self):
        """never < safe on score, safe has zero wrong commits, eager earns more earliness."""
        reqs = load_requests()
        out = {}
        for pol in ("never", "safe", "eager"):
            tools = Tools()
            out[pol] = summarise(replay(A.Agent(tools, policy=pol), tools, reqs))
        self.assertEqual(out["never"]["early_share"], 0.0)
        self.assertGreater(out["safe"]["score"], out["never"]["score"])
        self.assertEqual(out["safe"]["wrong_commits"], 0)
        self.assertGreater(out["eager"]["early_share"], out["safe"]["early_share"])


if __name__ == "__main__":
    unittest.main()
