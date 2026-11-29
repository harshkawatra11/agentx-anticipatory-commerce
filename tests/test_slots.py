"""Category, colour, size and brand in the wording shoppers use, English and Hindi."""
import unittest

import agent as A
from helpers import add_cases, final_filters, parser

SIZES = [
    ("Pacevo black running shoes size 9", "9"), ("Pacevo black running shoes size nine", "9"),
    ("Pacevo black running shoes 9 UK", "9"), ("Pacevo black running shoes UK 9", "9"),
    ("Pacevo black running shoes size 9 UK", "9"), ("Pacevo black running shoes UK 10.", "10"),
    ("Pacevo black running shoes size eleven", "11"), ("Pacevo black running shoes size six", "6"),
    ("Pacevo black running shoes das number", "10"), ("Pacevo black running shoes aath number", "8"),
    ("Pacevo black running shoes nau number", "9"), ("Pacevo black running shoes saat number", "7"),
    ("Pacevo black tshirt XS", "XS"), ("Pacevo black tshirt size S", "S"),
    ("Pacevo black tshirt S size", "S"), ("Pacevo black tshirt M,", "M"),
    ("Pacevo black tshirt size L", "L"), ("Pacevo black tshirt XL", "XL"),
    ("Pacevo black tshirt XXL.", "XXL"), ("Pacevo black tshirt 2XL", "XXL"),
    ("Pacevo black tshirt double XL", "XXL"), ("Pacevo black tshirt extra small", "XS"),
    ("Pacevo black tshirt small", "S"), ("Pacevo black tshirt medium", "M"),
    ("Pacevo black tshirt large", "L"), ("Pacevo black tshirt extra large", "XL"),
    ("Pacevo black tshirt like XL for office", "XL"), ("Pacevo black tshirt medium size", "M"),
    ("Tanaro black jeans 32 waist", "32"), ("Tanaro black jeans waist 28", "28"),
    ("Tanaro black pair of jeans size 34", "34"), ("Tanaro black denims 36 waist", "36"),
]
CATEGORIES = [
    ("runners", "running shoes"), ("jogging shoes", "running shoes"),
    ("running sneakers", "running shoes"), ("running shoes", "running shoes"),
    ("casual shoes", "sneakers"), ("casual sneakers", "sneakers"), ("sneakers", "sneakers"),
    ("slides", "sandals"), ("floaters", "sandals"), ("flip flops", "sandals"), ("chappals", "sandals"),
    ("tee", "t-shirts"), ("tshirt", "t-shirts"), ("t-shirt", "t-shirts"), ("t shirt", "t-shirts"),
    ("tees", "t-shirts"), ("shirt", "shirts"), ("casual shirt", "shirts"), ("jeans", "jeans"),
    ("denims", "jeans"), ("pair of jeans", "jeans"), ("dress", "dresses"), ("kurta", "kurtas"),
    ("kurti", "kurtas"), ("hoodie", "hoodies"), ("hooded sweatshirt", "hoodies"),
    ("sweatshirt", "hoodies"), ("jacket", "jackets"), ("windcheater", "jackets"),
    ("trackpants", "track pants"), ("track pants", "track pants"), ("joggers", "track pants"),
    ("sweatpants", "track pants"), ("backpack", "backpacks"), ("rucksack", "backpacks"),
    ("bag pack", "backpacks"), ("laptop bag", "backpacks"), ("cap", "caps"),
    ("baseball cap", "caps"), ("headphones", "headphones"), ("headset", "headphones"),
    ("earphones", "headphones"), ("wrist watch", "watches"), ("watch", "watches"),
    ("wristwatch", "watches"), ("wallet", "wallets"), ("card holder", "wallets"),
]
COLOURS = [
    ("navy blue", "navy"), ("navy", "navy"), ("olive green", "olive"), ("olive", "olive"),
    ("gray", "grey"), ("grey", "grey"), ("golden", "gold"), ("kaala", "black"), ("kala", "black"),
    ("laal", "red"), ("gulabi", "pink"), ("bhura", "brown"), ("safed", "white"), ("neela", "blue"),
    ("hara", "green"), ("peela", "yellow"), ("beige", "beige"), ("maroon", "maroon"),
    ("silver", "silver"), ("tan", "tan"), ("काला", "black"),
    ("लाल", "red"),
]


class TestSlots(unittest.TestCase):
    pass


def check_size(self, text, value):
    self.assertEqual(final_filters(text)["size"], value, text)


def check_category(self, phrase, value):
    self.assertEqual(final_filters("show me Pacevo black {} please".format(phrase))["category"], value, phrase)


def check_colour(self, phrase, value):
    self.assertEqual(final_filters("show me Pacevo {} tshirt please".format(phrase))["colour"], value, phrase)


def check_brand(self, brand):
    for form in ("{}", "by {}", "from {}", "{} brand", "only {}", "{}'s"):
        f = final_filters("show me black " + form.format(brand) + " shirt")
        self.assertEqual(f["brand"], brand, form)


add_cases(TestSlots, "size", SIZES, check_size)
add_cases(TestSlots, "category", CATEGORIES, check_category)
add_cases(TestSlots, "colour", COLOURS, check_colour)
add_cases(TestSlots, "brand", sorted({r["brand"] for r in A.load_catalogue_rows()}), check_brand)


class TestLexiconIntegrity(unittest.TestCase):
    def test_every_category_value_exists_in_catalogue(self):
        cats = {r["category"] for r in A.load_catalogue_rows()}
        for key, (slot, value, tier) in parser().phrases.items():
            if slot == "category":
                self.assertIn(value, cats, key)

    def test_every_colour_value_exists_in_catalogue(self):
        cols = {r["colour"] for r in A.load_catalogue_rows()}
        for key, (slot, value, tier) in parser().phrases.items():
            if slot == "colour":
                self.assertIn(value, cols, key)

    def test_catalogue_values_are_their_own_tier_a_phrase(self):
        P = parser()
        for r in A.load_catalogue_rows():
            for slot in ("category", "colour", "brand"):
                key = tuple(r[slot].lower().split())
                self.assertEqual(P.phrases[key][:2], (slot, r[slot]))
                self.assertEqual(P.phrases[key][2], "A")

    def test_ambiguous_words_are_tier_b(self):
        P = parser()
        for w in ("shoes", "pants", "trainers", "bag"):
            self.assertEqual(P.phrases[(w,)][2], "B", w)

    def test_lowercase_letters_are_not_sizes_without_cue(self):
        f = final_filters("it's a black Pacevo tshirt")
        self.assertIsNone(f["size"])

    def test_size_ignored_for_unsized_category(self):
        f = final_filters("black Urbanyx backpack large")
        self.assertIsNone(f["size"])


if __name__ == "__main__":
    unittest.main()
