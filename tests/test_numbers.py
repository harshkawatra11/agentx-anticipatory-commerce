"""Budgets in every style the shoppers use: digits, k, commas, rupee signs, English words,
Indian English ("forty five hundred") and Hindi ("saadhe teen hazaar", "pandrah sau se kam")."""
import unittest

from helpers import add_cases, final_filters

BUDGETS = [
    ("black Pacevo running shoes under 2000", 2000),
    ("black Pacevo running shoes under 2,000", 2000),
    ("black Pacevo running shoes under 2k", 2000),
    ("black Pacevo running shoes under 2k,", 2000),
    ("black Pacevo running shoes under ₹2000", 2000),
    ("black Pacevo running shoes under ₹2,000.", 2000),
    ("black Pacevo running shoes under rs 2000", 2000),
    ("black Pacevo running shoes under Rs. 2000", 2000),
    ("black Pacevo running shoes under rs.2000", 2000),
    ("black Pacevo running shoes under INR 2000", 2000),
    ("black Pacevo running shoes under 2000 rupees", 2000),
    ("black Pacevo running shoes under 2000/-", 2000),
    ("black Pacevo running shoes under two thousand", 2000),
    ("black Pacevo running shoes under a thousand", 1000),
    ("black Pacevo running shoes under 0.8k", 800),
    ("black Pacevo running shoes under 1.1k", 1100),
    ("black Pacevo running shoes under 1.5k", 1500),
    ("black Pacevo running shoes under 3.5k", 3500),
    ("black Pacevo running shoes under 5.5k", 5500),
    ("black Pacevo running shoes within 7,500,", 7500),
    ("black Pacevo running shoes below forty five hundred", 4500),
    ("black Pacevo running shoes below twenty three hundred", 2300),
    ("black Pacevo running shoes below seventy five hundred", 7500),
    ("black Pacevo running shoes below thirty five hundred", 3500),
    ("black Pacevo running shoes below fifteen hundred", 1500),
    ("black Pacevo running shoes below one thousand five hundred", 1500),
    ("black Pacevo running shoes below one thousand one hundred", 1100),
    ("black Pacevo running shoes below two thousand five hundred", 2500),
    ("black Pacevo running shoes below six thousand five hundred", 6500),
    ("black Pacevo running shoes below seven hundred", 700),
    ("black Pacevo running shoes below nine hundred", 900),
    ("black Pacevo running shoes not more than 3,500", 3500),
    ("black Pacevo running shoes not more than seven hundred", 700),
    ("black Pacevo running shoes no more than 1200", 1200),
    ("black Pacevo running shoes less than 0.8k", 800),
    ("black Pacevo running shoes max 1500", 1500),
    ("black Pacevo running shoes maximum 1500", 1500),
    ("black Pacevo running shoes up to 4k", 4000),
    ("black Pacevo running shoes upto 4000", 4000),
    ("black Pacevo running shoes budget 4000", 4000),
    ("black Pacevo running shoes budget of 4000", 4000),
    ("black Pacevo running shoes at most 4000", 4000),
    ("black Pacevo running shoes for under 2500", 2500),
    ("black Pacevo running shoes within 2k", 2000),
    ("black Pacevo running shoes cheaper than 3000", 3000),
    ("black Pacevo running shoes under 15 hundred", 1500),
    ("black Pacevo running shoes under 2 thousand", 2000),
    ("black Pacevo running shoes under two and a half thousand", 2500),
    ("Pacevo running shoes 2000 tak black", 2000),
    ("Pacevo running shoes 1700 se kam black", 1700),
    ("Pacevo running shoes satrah sau ke andar black", 1700),
    ("Pacevo running shoes pandrah sau se kam black", 1500),
    ("Pacevo running shoes saadhe teen hazaar black", 3500),
    ("Pacevo running shoes budget saadhe teen hazaar black", 3500),
    ("Pacevo running shoes paanch hazaar tak black", 5000),
    ("Pacevo running shoes dhai hazaar tak black", 2500),
    ("Pacevo running shoes dedh hazaar tak black", 1500),
    ("Pacevo running shoes do hazaar tak black", 2000),
    ("Pacevo running shoes teen hazaar se kam black", 3000),
    ("Pacevo running shoes gyarah sau tak black", 1100),
    ("Pacevo running shoes chhe hazaar ke andar black", 6000),
    ("Pacevo running shoes sava do hazaar tak black", 2250),
    ("Pacevo running shoes paune do hazaar tak black", 1750),
    ("Pacevo running shoes ek hazaar tak black", 1000),
    ("Pacevo running shoes under two thousand, size 9 black", 2000),
    ("Pacevo running shoes under 4k, size 9 black", 4000),
    ("I need black Pacevo running shoes size nine under four thousand please", 4000),
    ("Pacevo running shoes max three thousand das number black", 3000),
    ("black Pacevo running shoes under 2k please", 2000),
    ("black Pacevo running shoes budget one thousand", 1000),
    ("black Pacevo running shoes and um less than two thousand", 2000),
]

NO_BUDGET = [
    "black Pacevo running shoes size 9",
    "black Pacevo running shoes one more thing size 9",
    "ek black Pacevo running shoes size 9",
    "do you have black Pacevo running shoes size 9",
    "black Pacevo running shoes size eleven ek aur baat",
    "black Pacevo running shoes for my brother",
    "black Pacevo running shoes need it this week",
]


class TestBudgets(unittest.TestCase):
    pass


def check_budget(self, text, value):
    self.assertEqual(final_filters(text)["max_price"], value, text)


def check_none(self, text):
    self.assertIsNone(final_filters(text)["max_price"], text)


add_cases(TestBudgets, "budget", BUDGETS, check_budget)
add_cases(TestBudgets, "nobudget", NO_BUDGET, check_none)


class TestNumberParserUnits(unittest.TestCase):
    def test_k_suffix_ends_the_number(self):
        f = final_filters("navy Kudova sandals under 4k aath number")
        self.assertEqual(f["max_price"], 4000)
        self.assertEqual(f["size"], "8")

    def test_hindi_tees_is_a_tee_not_thirty(self):
        f = final_filters("searching for yellow Pacevo XXL tees thanks")
        self.assertEqual(f["category"], "t-shirts")
        self.assertEqual(f["size"], "XXL")

    def test_postfix_rupees_is_not_a_prefix(self):
        f = final_filters("mere liye grey Urbanyx sliders upto 700 rupees nau number")
        self.assertEqual(f["max_price"], 700)
        self.assertEqual(f["size"], "9")

    def test_thousand_then_size_word(self):
        f = final_filters("beige Loomsy casual shoes max three thousand das number")
        self.assertEqual(f["max_price"], 3000)
        self.assertEqual(f["size"], "10")

    def test_number_value_is_int(self):
        self.assertIsInstance(final_filters("black Pacevo running shoes under 1.5k")["max_price"], int)


if __name__ == "__main__":
    unittest.main()
