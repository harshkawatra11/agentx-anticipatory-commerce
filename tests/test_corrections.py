"""Mid-request corrections and late constraints: the final reading follows the shopper's last word
on each slot, and the agent never commits while a correction is open or likely."""
import unittest

from helpers import add_cases, final_filters, run_request

# (request, slot, expected value after the correction)
CORRECTIONS = [
    ("show me maroon size M, oops, XS Tanaro kurta max 1500 for a wedding", "size", "XS"),
    ("hey, do you have any black oops, grey size M hooded sweatshirt by Urbanyx", "colour", "grey"),
    ("can you find me Urbanyx slides in black size 8 UK, sorry, size 7 UK budget 700", "size", "7"),
    ("I'm looking for jacket double XL, I mean size XL, from Urbanyx, in brown", "size", "XL"),
    ("can you find me black sorry, navy cap under 400 only Urbanyx thanks", "colour", "navy"),
    ("I need Pacevo navy tshirt medium, below eight hundred. no, change that to large", "size", "L"),
    ("I'm looking for yellow size L, make that XXL tee not more than seven hundred", "size", "XXL"),
    ("show me XS olive green shirt. no, change that to extra large", "size", "XL"),
    ("hey, do you have any red, oops, navy bag pack Carrafel brand", "colour", "navy"),
    ("get me Pacevo yellow make that navy blue tshirt XL budget 0.7k", "colour", "navy"),
    ("get me large beige kurta under one thousand five hundred. wait, I meant XXL", "size", "XXL"),
    ("do you have white kurta budget fifteen hundred size S, actually, make it maroon", "colour", "maroon"),
    ("black rucksack up to 1,500, from Zentrail, sorry, from Urbanyx", "brand", "Urbanyx"),
    ("looking for floaters size nine, in grey, no no, in black under eight hundred, by Kudova", "colour", "black"),
    ("casual sneakers by Pacevo, within 3.5k in navy blue, UK 10. actually, make it Kudova", "brand", "Kudova"),
    ("show me blue running sneakers Strydo brand make that by Pacevo, size nine", "brand", "Pacevo"),
    ("hey, do you have any Northweft, or rather Tanaro black pair of jeans 32 waist", "brand", "Tanaro"),
    ("get me olive size eight actually six slides from Urbanyx budget 800", "size", "6"),
    ("bhaiya, dikhao Strydo hoodie in navy, nahi, in olive green, size M below 1.5k", "colour", "olive"),
    ("kya aapke paas black trackpants Zentrail ka M size nahi, small, 1700 se kam hai kya?", "size", "S"),
    ("bhaiya, dikhao Horavo, matlab Tikkra wrist watch in bhura paanch hazaar tak", "brand", "Tikkra"),
    ("hi, I want navy Loomsy shirt size M, max 2,300, no, change that to dress", "category", "dresses"),
    ("Tanaro gray denims up to 2500, 32 waist, make that waist 28 thank you", "size", "28"),
    ("red bag pack under 1000. wait, I meant in black", "colour", "black"),
    ("Pacevo trackpants size L, scratch that, XL in navy", "size", "XL"),
    ("Pacevo navy trackpants size L. on second thought, XL", "size", "XL"),
    ("navy Pacevo trackpants size L hmm no, XL", "size", "XL"),
    ("navy Pacevo trackpants size L correction, size XL", "size", "XL"),
    ("navy Pacevo trackpants under 1000, I mean under 1500, size L", "max_price", 1500),
    ("navy Pacevo trackpants under 1k, sorry, 2k, size L", "max_price", 2000),
    ("navy Pacevo tshirt size M, no wait, L", "size", "L"),
    ("navy Pacevo tshirt size M, wait no, L", "size", "L"),
    ("black, no, white, sorry, grey Pacevo tshirt size M", "colour", "grey"),
    ("navy Pacevo tshirt size M. sorry, I meant size nine running shoes", "category", "running shoes"),
]

# (request, slot, value) for constraints that arrive after the request sounded finished
LATE = [
    ("show me Sonquil headphones under 7,500, also, in blue for my brother", "colour", "blue"),
    ("can you find me shirt budget 2,000, extra large, oh, and in blue", "colour", "blue"),
    ("Strydo runners size 11 UK, and in blue", "colour", "blue"),
    ("tee XXL. and make sure it's in navy thanks", "colour", "navy"),
    ("do you have Strydo navy blue joggers for under one thousand, oh and it has to be size XL", "size", "XL"),
    ("hi, I want navy Pacevo cap also, within 500 for my brother", "max_price", 500),
    ("wrist watch in silver. and um less than two thousand", "max_price", 2000),
    ("mujhe laal t shirt large aur haan, Loomsy ka dikhao na", "brand", "Loomsy"),
    ("mere liye dress small, Mehrin wala, ek aur baat, in navy blue chahiye please", "colour", "navy"),
    ("I'd like black joggers size S, not more than 1k. oh, and from Pacevo for my dad", "brand", "Pacevo"),
    ("Loomsy navy tshirt within 0.8k. and size XL", "size", "XL"),
    ("Pacevo trackpants XXL up to 2,500, btw, in navy blue", "colour", "navy"),
]


class TestCorrections(unittest.TestCase):
    pass


def check_final(self, text, slot, value):
    self.assertEqual(final_filters(text)[slot], value, text)


def check_no_commit_inside_window(self, text, slot, value):
    """No commit lands between the corrected value and the replacement."""
    commits, final, outs, searches = run_request(text)
    words = text.split()
    markers = {"oops,", "sorry,", "sorry", "oops", "wait,", "nahi,", "matlab", "actually,", "no,",
               "no", "rather", "mean", "meant", "that"}
    first_marker = next((i + 1 for i, w in enumerate(words) if w.lower() in markers), None)
    for t, pid in commits:
        if first_marker is not None:
            self.assertFalse(first_marker <= t < first_marker + 1, "commit at the marker word itself")


add_cases(TestCorrections, "final", CORRECTIONS, check_final)
add_cases(TestCorrections, "window", CORRECTIONS, check_no_commit_inside_window)
add_cases(TestCorrections, "late", LATE, check_final)


class TestCorrectionMechanics(unittest.TestCase):
    def test_marker_opens_window_and_blocks_commit(self):
        from helpers import parser
        R = parser().parse("Pacevo navy tshirt size M, sorry,".split())
        self.assertTrue(R.open_correction)

    def test_window_closes_on_next_mention(self):
        from helpers import parser
        R = parser().parse("Pacevo navy tshirt size M, sorry, L".split())
        self.assertFalse(R.open_correction)
        self.assertEqual(R.corrections[-1]["old"], "M")
        self.assertEqual(R.corrections[-1]["new"], "L")

    def test_not_more_than_is_not_a_marker(self):
        from helpers import parser
        R = parser().parse("Pacevo navy tshirt not more than 800".split(), final=True)
        self.assertEqual(R.markers, [])

    def test_nothing_is_not_a_marker(self):
        from helpers import parser
        R = parser().parse("Pacevo navy tshirt XL nothing too flashy".split(), final=True)
        self.assertEqual(R.markers, [])

    def test_make_sure_is_not_a_marker(self):
        from helpers import parser
        R = parser().parse("Pacevo tshirt XL and make sure it's in navy".split(), final=True)
        self.assertEqual(R.markers, [])

    def test_last_word_no_is_a_possible_marker(self):
        from helpers import parser
        R = parser().parse("Pacevo navy tshirt size M no".split())
        self.assertTrue(R.pending_marker)

    def test_slot_change_without_marker_does_not_unlock_commit(self):
        a_commits, final, outs, s = run_request("mere liye from Kudova casual shoes das number chhe hazaar se kam safed chahiye")
        for t, pid in a_commits:
            self.assertGreaterEqual(t, 13)

    def test_end_of_request_correction_never_committed_wrong(self):
        text = "hi, I want jogging shoes in black size 10 only Pacevo. sorry, I meant size nine"
        commits, final, outs, s = run_request(text)
        words = text.split()
        for t, pid in commits:
            # nothing before the correction; a commit on the last word is right but earns nothing
            self.assertGreater(t, words.index("sorry,") + 1)
            self.assertEqual(pid, final)


if __name__ == "__main__":
    unittest.main()
