"""The kit's evaluate.py does not catch exceptions: one error would stop the whole hidden run.
The agent's public methods must never raise."""
import unittest

import agent as A
from helpers import Tools


class Boom(A.Agent):
    def _observe_impl(self, word):
        if word == "boom":
            raise RuntimeError("x")
        return A.Agent._observe_impl(self, word)


class BoomFinish(A.Agent):
    def _finish_impl(self):
        raise RuntimeError("x")


class TestCrashShield(unittest.TestCase):
    def test_observe_never_raises(self):
        a = Boom(Tools())
        a.start("r")
        for w in "black Pacevo boom running shoes size nine".split():
            out = a.observe(w)
            self.assertTrue(out is None or isinstance(out, dict))
        self.assertEqual(a.errors, 1)
        self.assertIn("boom", a.words)
        r = a.finish()
        self.assertTrue(r is None or isinstance(r, str))

    def test_finish_falls_back_to_search(self):
        a = BoomFinish(Tools())
        a.start("r")
        for w in "black Pacevo running shoes size nine".split():
            a.observe(w)
        self.assertIsInstance(a.finish(), str)

    def test_parser_exception_is_contained(self):
        a = A.Agent(Tools())
        real = a.parser.parse

        def bad(*x, **k):
            raise ValueError("bad")

        a.parser.parse = bad
        a.start("r")
        self.assertIsNone(a.observe("black"))
        self.assertEqual(a.words, ["black"])
        a.parser.parse = real

    def test_commit_survives_a_later_error(self):
        a = Boom(Tools())
        a.start("r")
        out = None
        for w in "show me olive Urbanyx size 6 UK slides nothing too flashy".split():
            out = a.observe(w)
        self.assertIn("commit", out)
        out = a.observe("boom")
        self.assertEqual(out, {"commit": a.committed["product_id"]})


if __name__ == "__main__":
    unittest.main()
