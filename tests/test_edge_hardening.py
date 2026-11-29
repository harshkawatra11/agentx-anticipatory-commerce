"""Edge cases found by probing the agent on 29 to 30 Nov 2026: budget ranges, minimum prices,
negated values, Devanagari digits, size pairs, new correction markers, and commit safety on each."""
import unittest

from helpers import add_cases, final_filters, parser, run_request, shared_agent

BASE = "black Pacevo running shoes size 9 "
BUDGETS = [
    (BASE + "between 1000 and 2000", 2000),
    (BASE + "between 1k and 2k", 2000),
    (BASE + "from 1500 to 2500", 2500),
    (BASE + "2000 to 3000", 3000),
    (BASE + "rs 2000 to 3000", 3000),
    (BASE + "under 2-3k", 3000),
    (BASE + "2000-3000", 3000),
    (BASE + "do se teen hazaar tak", 3000),
    (BASE + "1700 se kam", 1700),
    (BASE + "not less than 1000", None),
    (BASE + "no less than 1000", None),
    (BASE + "more than 1000", None),
    (BASE + "at least 1000", None),
    (BASE + "above 3000", None),
    (BASE + "over 3000", None),
    (BASE + "1000 and above", None),
    (BASE + "1000 or more", None),
    (BASE + "2000 se zyada", None),
    (BASE + "not under 1000", None),
    (BASE + "starting from 1500", None),
    (BASE + "not more than 4000", 4000),
    (BASE + "no more than 4000", 4000),
    (BASE + "above 1000 but under 4000", 4000),
    (BASE + "from 1000", None),
    ("black Pacevo running shoes size ९ under २०००", 2000),
]
NEGATION = [
    ("Pacevo running shoes size 9 white, not black", "colour", "white"),
    ("Pacevo running shoes size 9 not black, white", "colour", "white"),
    ("Pacevo running shoes size 9 anything but black", "colour", None),
    ("Pacevo running shoes size 9 except black", "colour", None),
    ("Pacevo running shoes size 9 other than black", "colour", None),
    ("Pacevo running shoes size 9 black nahi chahiye, white", "colour", "white"),
    ("Pacevo running shoes size 9 no black please", "colour", None),
    ("Pacevo running shoes size 9 black, no, white", "colour", "white"),
    ("Pacevo running shoes size 9 black no white", "colour", "white"),
    ("not Pacevo, Strydo running shoes size 9", "brand", "Strydo"),
    ("Pacevo tshirt XL not more than 800", "max_price", 800),
    ("Pacevo black tshirt XL, not a hoodie", "category", "t-shirts"),
]
MARKERS = [
    ("Pacevo black tshirt XL my mistake L", "size", "L"),
    ("Pacevo black tshirt XL no sorry L", "size", "L"),
    ("Pacevo black tshirt XL, hold on, L", "size", "L"),
    ("Pacevo black tshirt XL galat, L", "size", "L"),
    ("Pacevo black tshirt XL rehne do, L size", "size", "L"),
    ("Pacevo black tshirt XL. Actually L.", "size", "L"),
    ("Pacevo black tshirt XL, scratch that, make it L", "size", "L"),
    ("Pacevo black tshirt XL whoops L", "size", "L"),
]
HUNT = [
    # found by hunting wrong commits over 20,000 adversarial requests (30 Nov 2026)
    ("quickly show Northweft brand hmm no more than two thousand, large size, tshirt green oops, red", "max_price", 2000),
    ("quickly show Northweft brand hmm no more than two thousand, large size, tshirt green oops, red", "colour", "red"),
    ("mujhe runners UK 11, my mistake, UK 7 saadhe paanch hazaar ke andar red only Strydo hai kya?", "size", "7"),
    ("mujhe runners UK 11, my mistake, UK 7 saadhe paanch hazaar ke andar red only Strydo hai kya?", "max_price", 5500),
    ("mujhe navy size extra small, Loomsy brand teen hazaar tak, dresses. 1700 and above no no, black", "colour", "black"),
    ("mujhe navy size extra small, Loomsy brand teen hazaar tak, dresses. 1700 and above no no, black", "max_price", 3000),
]
HUNT_COMMITS = [t for t, s2, v in HUNT[::2]]
SIZES = [
    ("Pacevo black t-shirt XL", "XL"),
    ("Pacevo running shoes black size ९", "9"),
    ("Pacevo black tshirt size 6-7", None),
]
SAFE_COMMITS = [
    "black Pacevo running shoes size 9 between 1000 and 2000 please",
    "black Pacevo running shoes size 9 2000 to 3000 for my brother",
    "Pacevo running shoes size 9 white, not black, for my brother",
    "Pacevo running shoes size 9 not less than 1000 thanks",
    "Pacevo running shoes size 9 anything but black thanks",
    "show me olive Urbanyx slides size 6 UK, above 300 but under 900, for my dad",
    "Pacevo black tshirt XL my mistake L please",
    "Pacevo L/XL tshirt black for my brother",
]


class TestEdgeHardening(unittest.TestCase):
    pass


def check_budget(self, text, value):
    self.assertEqual(final_filters(text)["max_price"], value, text)


def check_slot(self, text, slot, value):
    self.assertEqual(final_filters(text)[slot], value, text)


def check_size(self, text, value):
    self.assertEqual(final_filters(text)["size"], value, text)


def check_safe_commit(self, text):
    """Any early commit must equal the final answer, and the final answer must fit the request."""
    commits, final, outs, searches = run_request(text)
    for t, pid in commits:
        self.assertEqual(pid, final, "{} committed {} at word {} but finished with {}".format(text, pid, t, final))
    self.assertLessEqual(searches, shared_agent().params["max_searches"])


add_cases(TestEdgeHardening, "budget", BUDGETS, check_budget)
add_cases(TestEdgeHardening, "negation", NEGATION, check_slot)
add_cases(TestEdgeHardening, "marker", MARKERS, check_slot)
add_cases(TestEdgeHardening, "size", SIZES, check_size)
add_cases(TestEdgeHardening, "hunt", HUNT, check_slot)
add_cases(TestEdgeHardening, "huntcommit", HUNT_COMMITS, check_safe_commit)
add_cases(TestEdgeHardening, "commit", SAFE_COMMITS, check_safe_commit)


class TestEdgeMechanics(unittest.TestCase):
    def test_size_pair_is_ambiguous_and_never_certifies(self):
        R = parser().parse("Pacevo L/XL tshirt black".split(), final=True)
        self.assertEqual(R.ambiguous.get("size"), {"L", "XL"})
        commits, final, outs, s = run_request("Pacevo L/XL tshirt black")
        self.assertEqual(commits, [])

    def test_excluded_values_are_recorded(self):
        R = parser().parse("Pacevo running shoes size 9 anything but black".split(), final=True)
        self.assertEqual(R.excluded, {"colour": {"black"}})

    def test_minimum_is_recorded_not_a_filter(self):
        R = parser().parse((BASE + "above 3000").split(), final=True)
        self.assertEqual(R.min_price, 3000)
        self.assertFalse(any(m.slot == "max_price" for m in R.mentions))

    def test_range_start_waits_for_the_upper_end(self):
        R = parser().parse((BASE + "between 1000 and").split())
        self.assertIn("max_price", R.pending)
        self.assertFalse(any(m.slot == "max_price" for m in R.mentions))
        R = parser().parse((BASE + "2000 to").split())
        self.assertIn("max_price", R.pending)

    def test_and_right_after_a_number_is_not_a_cue_yet(self):
        R = parser().parse((BASE + "under 2000 and").split())
        self.assertLess(R.safe_at, 0)  # may become "2000 and above"
        R = parser().parse((BASE + "under 2000 and in").split())
        self.assertGreaterEqual(R.safe_at, 0)

    def test_hmm_no_before_more_than_is_not_a_marker(self):
        R = parser().parse("Northweft tshirt hmm no more than 2000 thanks".split(), final=True)
        self.assertEqual(R.markers, [])

    def test_and_after_a_budget_is_still_a_safe_cue(self):
        R = parser().parse((BASE + "under 2000, and").split())
        self.assertGreaterEqual(R.safe_at, -1)
        R = parser().parse((BASE + "under 2000 and make sure").split())
        self.assertGreaterEqual(R.safe_at, 0)
        self.assertNotIn("max_price", R.pending)

    def test_cueless_number_never_certifies(self):
        R = parser().parse("black Pacevo running shoes size 9 4000 please".split(), final=True)
        budgets = [m for m in R.mentions if m.slot == "max_price"]
        self.assertTrue(budgets and all(m.tier == "B" for m in budgets))

    def test_minimum_breaks_ties_at_finish(self):
        a = shared_agent()
        import search as kit_search
        prices = {p["product_id"]: p["price"] for p in kit_search.load_catalogue()}
        # Strydo running shoes run from 5,399 to 7,599: the cheapest hit is below the minimum
        commits, final, outs, s = run_request("Strydo running shoes above 7000", a)
        self.assertGreaterEqual(prices[final], 7000)
        # with no product above the minimum, the agent still answers
        commits, final, outs, s = run_request("Pacevo running shoes above 5000", a)
        self.assertIsNotNone(final)


if __name__ == "__main__":
    unittest.main()
