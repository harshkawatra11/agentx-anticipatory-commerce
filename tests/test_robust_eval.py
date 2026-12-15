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
    # from the external stress suite (6 Dec)
    ("Tanaro jeans waist 30 navy blue Tanaro make, forget that, 34 ki waist", "size", "34"),
    ("Mehrin ka S size safed jeans, let me rephrase, frock", "category", "dresses"),
    ("Tanaro navy jeans not size 32 this time, 34 ki waist", "size", "34"),
    ("Pacevo black running shoes uk11 under 8000", "size", "11"),
    ("Pacevo black running shoes size10 under 8000", "size", "10"),
    ("olive Strydo sandals 11UK", "size", "11"),
    ("Pacevo black running shoes size 9, won't go over 8000", "max_price", 8000),
    ("Urbanyx olive jacket size S price cap 3500", "max_price", 3500),
    ("Urbanyx olive jacket size S price cap 3500", "category", "jackets"),
    ("Urbanyx olive jacket size S with a cap of 7500", "max_price", 7500),
    ("Pacevo red caps under 900", "category", "caps"),
    ("black running shoes size 9 any brand but Pacevo under 9000", "brand", None),
    ("black running shoes size 9 Pacevo ke alawa under 9000", "brand", None),
    ("Urbanyx olive jacket XX-large", "size", "XXL"),
    ("Urbanyx olive jacket XX-L", "size", "XXL"),
    ("Urbanyx olive jacket x-large", "size", "XL"),
    ("Urbanyx olive jacket lrg", "size", "L"),
    ("olive Strydo sandals size 7 1000 se zyada nahi", "max_price", 1000),
    ("Kesar Loom green kurta size L 2700 and above not over 3k", "max_price", 3000),
    ("navy jean jacket by Northweft size L under 2000", "category", "jackets"),
    ("Kudova make size 7 sliders 3500 bucks max navy-blue, ugh, I mean number 9", "size", "9"),
    ("Tanaro navy blue jeans 1500 bucks max 36 inch waist", "size", "36"),
    ("beige size L kurta max 300, scratch that, sub 700", "max_price", 700),
    ("help me find price below 2500 sz S neeli office shrt", "category", "shirts"),
    ("sliders oive green Urbanyx uk8 below 700", "colour", "olive"),
    ("bhaiya lrge fit navy not more than 500 t shirt Northweft", "size", "L"),
    ("Kudova green trainers size 8", "category", "sneakers"),
    # 600-request retest (5 Dec): typo correction must not rewrite real words; general size and running rules
    ("Mehrin frock at most 1500 pure white size M", "category", "dresses"),
    ("Loomsy regular shirt size M 2000 max, no hang on, pure white", "category", "shirts"),
    ("Wavlo gold watch to catch the eye", "category", "watches"),
    ("Tanaro maroon kurta size M under 1500 to match the dresser", "category", "kurtas"),
    ("Pacevo sneakers size 8, small change, navy colour", "size", "8"),
    ("black Urbanyx windcheater in size medium correction less than 3200/-", "size", "M"),
    ("Strydo running kicks size 9 navy", "category", "running shoes"),
    ("Strydo shoes to run in size 9 navy", "category", "running shoes"),
    ("Strydo navy runnig shoes UK eigt", "size", "8"),
    ("Strydo navy runnig shoes UK eigt", "category", "running shoes"),
    ("navy Strydo jogging shoes within seventy five hundred 7 UK", "size", "7"),
    ("navy Strydo jogging shoes within seventy five hundred 7 UK", "max_price", 7500),
    ("Urbanyx beige jacket small budget 5000", "size", "S"),
    ("Mehrin white dress large budget 2000", "size", "L"),
    ("Mehrin silvery dress large. correction, yellow", "size", "L"),
    ("Tanaro maroon XS budget pandrah sau one piece", "max_price", 1500),
    ("Tanaro maroon XS budget pandrah sau one piece", "category", "dresses"),
    # 6 Dec gen4 report: unknown hyphenated words are read as their parts; known ones stay whole
    ("Pacevo jet-black sneakers size 9", "colour", "black"),
    ("Urbanyx olive jacket large-sized", "size", "L"),
    ("Urbanyx olive jacket extra small-sized", "size", "XS"),
    ("Urbanyx olive jacket double XL-sized", "size", "XXL"),
    ("Urbanyx olive jacket S-sized", "size", "S"),
    ("Loomsy navy t-shirt size M", "category", "t-shirts"),
    ("Loomsy navy-blue tshirt M size", "colour", "navy"),
    ("Loomsy navy tshirt L/XL", "size", "XL"),
    ("Pacevo black sneakers size 9 2000-3000", "max_price", 3000),
    ("Mehrin one-piece pink S", "category", "dresses"),
    # a clear category word beats a weak one next to it, in either order
    ("Pacevo navy 7 number shoe runners", "category", "running shoes"),
    ("Pacevo navy runners shoe size 7", "category", "running shoes"),
    ("black Pacevo running shoes size 7, I need it in 3 days", "size", "7"),
    ("black Pacevo running shoes size 7, I live on floor 11", "size", "7"),
    # sizes
    ("navy Kudova sneakers size 7, I mean in a 8", "size", "8"),
    ("grey Pacevo sneakers under 3000 size number 11", "size", "11"),
    ("navy Strydo sandals size ten, let me change that size uh 7", "size", "7"),
    # refusals said last
    ("grey Tanaro jeans size 32, black nahi", "colour", "grey"),
    ("pink Northweft shirt size S under 1500, no black please", "colour", "pink"),
    # finals blind bank (14 Dec): more garment words
    ("Pacevo black plimsoll size 8", "category", "sneakers"),
    ("Mehrin red sundresses size M", "category", "dresses"),
    ("Mehrin maxi in red size M", "category", "dresses"),
    ("Northweft olive wind cheater size M", "category", "jackets"),
    ("Loomsy grey knapsack under 2000", "category", "backpacks"),
    ("black hoodie size M maxi 1500", "category", "hoodies"),
    # a budget cue glued to its price
    ("Strydo black running shoes size 9 within4500", "max_price", 4500),
    ("black Pacevo running shoes size 9 below2,500", "max_price", 2500),
    ("black Pacevo running shoes size 9 max3k", "max_price", 3000),
    # swapped or doubled letters in four-letter colour words; real words and stated colours stay
    ("Pacevo gery t-shirts size M", "colour", "grey"),
    ("Pacevo nayv t-shirts size M", "colour", "navy"),
    ("Pacevo pinnk t-shirts size M", "colour", "pink"),
    ("Pacevo blue t-shirts size M grye", "colour", "blue"),
    ("Pacevo t-shirts size M for my friend gary", "colour", None),
    ("Pacevo t-shirts size M, the sky blues", "max_price", None),
    # an aside about what the shopper already has never fills a slot
    ("Northweft navy shirt size M, I have a black jacket already", "colour", "navy"),
    ("Northweft navy shirt size M, I have a black jacket already", "category", "shirts"),
    ("white sneakers size 8 I already own red sandals", "colour", "white"),
    ("white sneakers size 8 I already own red sandals", "category", "sneakers"),
    ("I own a brown wallet, show me Loomsy caps", "category", "caps"),
    ("olive Zentrail track pants size L, my red scooter is outside", "colour", "olive"),
    ("I have a size 9 foot, black Pacevo running shoes", "size", "9"),
    ("show me my navy Pacevo running shoes size 9", "colour", "navy"),
    # typed Devanagari shopping words, as the voice normaliser spells them
    ("black Pacevo running shoes size 9 साढ़े 3,000 तक", "max_price", 3500),
    ("लाल कुर्ता साइज़ एल ढाई हज़ार से कम", "max_price", 2500),
    ("लाल कुर्ता साइज़ एल ढाई हज़ार से कम", "size", "L"),
    ("Tanaro hoodie पौने दो हजार तक", "max_price", 1750),
    ("Pacevo grey जूते साइज़ ९ सवा दो हज़ार तक", "max_price", 2250),
    ("नीली टी-शर्ट साइज़ एम डेढ़ हज़ार तक।", "category", "t-shirts"),
    ("सफेद shirt पंद्रह सौ तक", "max_price", 1500),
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


class TestTypoSafety(unittest.TestCase):
    def test_a_typo_guess_never_overrules_a_commit(self):
        commits, final, outs, s = run_request("Loomsy regular shirt size M 2000 max, no hang on, pure white", shared_agent())
        self.assertEqual([c for c in commits if c[1] != final], [])

    def test_an_empty_corrected_reading_falls_back(self):
        import search as kit_search
        cat = {p["product_id"]: p["category"] for p in kit_search.load_catalogue()}
        commits, final, outs, s = run_request("Mehrin pure white frock at most 1500", shared_agent())
        self.assertEqual(cat[final], "dresses")


class TestAsidesAndHindi(unittest.TestCase):
    def test_no_wrong_commit_around_an_aside_or_typed_hindi(self):
        for text in ("Northweft navy shirts size S under 1300, I have a black bag already",
                     "grey Zentrail track pants size XXL, my blue car is parked outside",
                     "मुझे काला Urbanyx जैकेट एम साइज़ साढ़े तीन हज़ार तक"):
            with self.subTest(text=text):
                commits, final, outs, s = run_request(text, shared_agent())
                self.assertEqual([c for c in commits if c[1] != final], [])


class TestCommitWaits(unittest.TestCase):
    """Late corrections from the external stress suite: none may produce a wrong commit."""
    TEXTS = [
        "Pacevo sneakers size 9 in green, no, beige, actually green is fine",
        "green Loomsy sneakers size 8 under 4500 for my brother, he prefers navy though",
        "Pacevo sneakers in yellow, change it to no more than 3500 size 9",
        "Mehrin beige kurta under 700 if possible, ideally in XS size",
    ]

    def test_no_wrong_commit(self):
        for text in self.TEXTS:
            with self.subTest(text=text):
                commits, final, outs, s = run_request(text, shared_agent())
                self.assertEqual([c for c in commits if c[1] != final], [])

    def test_strict_waits_past_an_unfinished_phrase(self):
        a = agent_mod.Agent(Tools(), policy="strict")
        for text in ("Loomsy grey hoodie XL under 3500 for the weekend, wait no, sz L",
                     "send me black Horavo watch under 2400 if you would. sorry, brown"):
            with self.subTest(text=text):
                commits, final, outs, s = run_request(text, a)
                self.assertEqual([c for c in commits if c[1] != final], [])

    def test_ranges_and_floors_never_answer_below_the_floor(self):
        import search as kit_search
        prices = {p["product_id"]: p["price"] for p in kit_search.load_catalogue()}
        for text, floor in (("Strydo running shoes size 9 between 5500 to 6500", 5500),
                            ("black headphones 1500-2500", 1500), ("brown wallets starting from 2000", 2000)):
            with self.subTest(text=text):
                commits, final, outs, s = run_request(text, shared_agent())
                self.assertGreaterEqual(prices[final], floor)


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
        self.assertLessEqual(s["wrong_commits"], 215)  # docs/robust-eval.md; must not get worse


if __name__ == "__main__":
    unittest.main()
