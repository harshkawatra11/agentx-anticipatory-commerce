"""Anticipatory shopping agent for Techfest IIT Bombay 2026-27, AgentX Challenge 1.

A shopping request arrives one word at a time. After every word the agent re-reads the whole
request, works out which values of category, colour, size, brand and budget are settled, which
are still open, and which could still change, and counts how many catalogue products remain
consistent with every way the sentence could still finish. It commits only when that count is
exactly one, no correction is open, and the learned risk that a correction is still coming is
lower than what an early commit would earn. Any slot the agent does not understand is treated as
"could be anything", so a word missing from its vocabulary delays a commit. A late correction
can still make an early commit wrong.

Rules of the kit that this file follows:
  * Python 3.9+, standard library only.
  * It never reads dev.jsonl or any test data. It reads catalogue.csv once at start-up to build
    vocabularies and per-attribute price lists (allowed by the kit README), but every product id it
    shows or returns comes from a search counted through tools.search.

Usage (from the kit folder):  python evaluate.py --agent ../agent.py
"""
import csv
import difflib
import os
import re
import unicodedata
from pathlib import Path

__all__ = ["Agent", "Parser", "Reading", "load_catalogue_rows", "DEFAULT_PARAMS"]

FIELDS = ("category", "colour", "size", "brand")
SIZED_NONE = ""

# --------------------------------------------------------------------------------------------
# Tunable parameters. Chosen by tools/sweep.py with zero wrong commits as a hard constraint.
# --------------------------------------------------------------------------------------------
DEFAULT_PARAMS = {
    # commit policy
    # "best": the submitted rule (default; see POLICIES and tools/sweep_policy.py)
    # "safe": commit only when one product is left and no correction risk was measured
    # "eager": also commit while slots are still unnamed (more earliness, a few wrong commits)
    # "always": commit the moment one product is left; "never": wait for the end
    "policy": os.environ.get("AGENTX_POLICY", "best"),
    "max_searches": int(os.environ.get("AGENTX_MAX_SEARCHES", "4")),
    "fuzzy_cutoff": 0.84,      # Tier B typo matching at finish only
    "trace": False,            # keep a per-word trace for the web demo (off in scored runs)
    "policy_cfg": None,        # a commit-rule dict that overrides POLICIES[policy] (used by the sweep)
}

# Cues that a request has moved past the part where shoppers correct themselves. Learned offline on
# dev.jsonl by tools/safe_cues.py: in dev, none of these words was ever followed by a correction
# marker (each seen at least 4 times). They mark late constraints ("oh, and in blue", "and make sure
# it's large") and closing phrases ("for my brother", "if you have it", "thanks", "chahiye").
SAFE_WORDS = {"and", "oh", "also", "please", "pls", "plz", "thanks", "thank", "thx", "if", "as",
              "nothing", "chahiye", "milega", "it", "sure", "aur", "haan", "plus", "btw", "baat",
              "baat"}
SAFE_PAIRS = {("for", "my"), ("for", "the"), ("for", "a"), ("for", "office"), ("for", "work"),
              ("for", "gym"), ("for", "party"), ("for", "college"), ("for", "daily"), ("for", "me"),
              ("for", "him"), ("for", "her"), ("for", "wedding"), ("for", "travel"), ("for", "school"),
              ("for", "everyday"), ("for", "running"), ("for", "home"), ("for", "son"),
              ("for", "daughter"), ("for", "wife"), ("for", "husband"), ("for", "mom"), ("for", "dad"),
              ("for", "brother"), ("for", "sister"), ("for", "friend"), ("for", "diwali"),
              ("for", "festive"), ("need", "it"), ("hai", "kya"), ("dikhao", "na"), ("one", "more"),
              ("make", "sure"), ("ek", "aur"), ("too", "flashy"), ("this", "week")}


# --------------------------------------------------------------------------------------------
# Catalogue (offline model). Only attributes and prices, never used to emit a product id.
# --------------------------------------------------------------------------------------------
def load_catalogue_rows():
    try:  # the scorer's own module, so we read exactly the catalogue it searches
        import search as _kit_search  # noqa: F401
        rows = _kit_search.load_catalogue()
        if rows:
            return rows
    except Exception:
        pass
    here = Path(__file__).resolve().parent
    for p in (here / "catalogue.csv", here / "kit" / "catalogue.csv", here.parent / "kit" / "catalogue.csv"):
        if p.exists():
            with open(p, newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            for r in rows:
                r["price"] = int(r["price"])
            return rows
    raise FileNotFoundError("catalogue.csv not found")


def _kit_search_fn():
    try:
        import search as _kit_search
        return _kit_search.search
    except Exception:
        return None


# --------------------------------------------------------------------------------------------
# Lexicon. Tier A may settle a slot and certify a commit. Tier B only informs the display and the
# final answer. Category and colour entries pointing at values absent from the catalogue are
# dropped at start-up.
# --------------------------------------------------------------------------------------------
CATEGORY_SYNONYMS = {
    "running shoes": ["jogger shoes", "sports running shoes", "running shoes", "running shoe", "runners", "runner", "jogging shoes",
                      "jogging shoe", "shoes for running", "running kicks", "jogging kicks", "shoes to run in",
                      "shoes to run", "shoes for jogging", "kicks for running", "sneakers for running",
                      "sneakers for jogging", "running footwear", "running sneakers", "running sneaker", "running trainers",
                      "running trainer", "run shoes", "jogging sneakers", "sports shoes",
                      "sport shoes", "training shoes", "marathon shoes"],
    "sneakers": ["sneakers", "sneaker", "casual shoes", "casual shoe", "casual sneakers",
                 "casual sneaker", "kicks", "everyday shoes", "lifestyle shoes", "canvas shoes", "plimsolls", "plimsoll"],
    "sandals": ["slider", "slides sandals", "floater sandals", "sandals", "sandal", "slides", "slide", "floaters", "floater", "flip flops",
                "flip flop", "flip-flops", "flip-flop", "flipflops", "slippers", "slipper", "sliders",
                "chappals", "chappal", "chappal", "slip ons", "slip-ons"],
    "t-shirts": ["tee-shirt", "round neck tshirt", "round neck t-shirt", "t-shirts", "t-shirt", "tshirts", "tshirt", "t shirt", "t shirts", "tee", "tees",
                 "tee shirt", "tee shirts", "t-shirt", "teeshirt", "tshrt"],
    "shirts": ["shirts", "shirt", "casual shirt", "casual shirts", "formal shirt", "formal shirts",
               "button down", "button-down shirt"],
    "jeans": ["jeans pant", "jeans pants", "jeans", "jean", "denims", "denim", "pair of jeans", "pair of denims", "denim jeans",
              "denim pants"],
    "dresses": ["dresses", "dress", "frock", "frocks", "gown", "gowns", "one piece", "one-piece",
                "sundress", "sundresses", "maxi"],
    "kurtas": ["kurtas", "kurta", "kurti", "kurtis"],
    "hoodies": ["zip hoodie", "zip-up hoodie", "pullover hoodie", "hoodies", "hoodie", "hoody", "hooded sweatshirt", "hooded sweatshirts", "hoodie",
                "sweatshirt", "sweatshirts", "hooded jacket", "hoodi", "hoodys"],
    "jackets": ["jackets", "jacket", "windcheater", "windcheaters", "bomber jacket", "bomber",
                "puffer jacket", "denim jacket", "jean jacket", "jean jackets", "jeans jacket", "denim jackets",
                "windbreaker", "windbreakers", "wind breaker", "wind breakers", "wind cheater", "wind cheaters"],
    "track pants": ["jogging pants", "track pants", "trackpants", "track pant", "trackpant", "joggers", "jogger",
                    "sweatpants", "sweat pants", "track bottoms", "track lowers", "lowers", "lower",
                    "jogger pants", "joggers pants", "trackies"],
    "backpacks": ["back pack", "back-pack", "travel backpack", "backpacks", "backpack", "bag pack", "bag packs", "bagpack", "bagpacks", "rucksack",
                  "rucksacks", "school bag", "college bag", "laptop bag", "laptop backpack", "bag",
                  "bags", "daypack", "knapsack", "knapsacks"],
    "caps": ["sports cap", "cricket cap", "caps", "cap", "baseball cap", "baseball caps", "topi", "snapback", "peak cap"],
    "headphones": ["head phones", "head-phones", "over-ear headphones", "on-ear headphones", "headphones", "headphone", "headset", "headsets", "earphones", "earphone",
                   "earbuds", "ear buds", "buds", "over ear headphones", "wireless headphones",
                   "headphones wireless", "cans"],
    "watches": ["analog watch", "analogue watch", "hand watch", "wrist-watch", "watches", "watch", "wrist watch", "wrist watches", "wristwatch", "wristwatches",
                "ghadi", "ghari", "timepiece"],
    "wallets": ["card wallet", "leather wallet", "wallets", "wallet", "card holder", "cardholder", "billfold", "purse", "batua"],
}
# Synonyms that are plausible but not certain in this catalogue: they help the final answer only.
CATEGORY_TIER_B = {"lower", "lowers", "purse", "cans", "bomber", "buds", "kicks", "frock", "frocks", "gown", "gowns",
                   "one piece", "one-piece", "slipper", "slippers", "sports shoes", "sport shoes",
                   "training shoes", "bag", "bags", "hooded jacket", "denim pants",
                   "timepiece", "daypack", "maxi"}
# A bare "shoes" or "pants" is ambiguous: Tier B guesses for the final answer.
CATEGORY_AMBIGUOUS_B = {"shoes": "sneakers", "shoe": "sneakers", "pants": "track pants",
                        "trousers": "track pants", "footwear": "sneakers", "top": "t-shirts",
                        "tops": "t-shirts", "sweater": "hoodies", "trainers": "sneakers",
                        "trainer": "sneakers", "kurta pajama": "kurtas", "bottoms": "track pants"}

COLOUR_SYNONYMS = {
    "beige": ["beige"],
    "black": ["black", "kaala", "kala", "kaali", "kali", "kaale", "kale", "jet black", "pitch black",
              "काला", "काली"],
    "blue": ["blue", "neeley", "neela", "nila", "neeli", "nili", "neele", "royal blue",
             "नीला", "नीली"],
    "brown": ["brown", "bhura", "bhoora", "bhuri", "bhoori", "bhure", "chocolate brown",
              "भूरा", "भूरी"],
    "gold": ["gold", "golden", "sunehra", "sunehri", "sunahra", "sunahri"],
    "green": ["green", "hara", "hari", "hare", "हरा", "हरी"],
    "grey": ["grey", "gray", "greys", "grays", "slate grey", "ash grey", "graphite"],
    "maroon": ["maroon", "maroons"],
    "navy": ["navy", "navy blue", "navyblue", "navy-blue"],
    "olive": ["olive", "olive green", "olive-green"],
    "pink": ["pink", "gulabi", "गुलाबी"],
    "red": ["red", "laal", "lal", "लाल"],
    "silver": ["silver", "chandi", "chaandi", "silvery"],
    "tan": ["tan"],
    "white": ["white", "sufed", "safed", "safaid", "safaed", "sufaid", "सफेद",
              "सफ़ेद"],
    "yellow": ["yellow", "peela", "pila", "peeli", "pili", "पीला",
               "पीली"],
}
COLOUR_TIER_B = {"grei": "grey", "cream": "beige", "off white": "white", "off-white": "white", "khaki": "beige",
                 "camel": "tan", "charcoal": "grey", "ash": "grey", "wine": "maroon",
                 "burgundy": "maroon", "dark blue": "navy", "midnight blue": "navy",
                 "sky blue": "blue", "light blue": "blue", "baby blue": "blue", "dark green": "green",
                 "bottle green": "green", "army green": "olive", "light brown": "tan",
                 "dark brown": "brown", "aasmani": "blue", "asmani": "blue", "rose": "pink",
                 "mustard": "yellow", "dark grey": "grey", "light grey": "grey", "dark red": "maroon",
                 "coffee": "brown", "ivory": "white", "metallic": "silver", "steel": "silver"}

# Size words and letter sizes.
LETTER_SIZES = {"xs": "XS", "xl": "XL", "xxl": "XXL", "2xl": "XXL", "xxs": None, "xxxl": None,
                "3xl": None}
SINGLE_LETTER_SIZES = {"s": "S", "m": "M", "l": "L"}
SIZE_WORD_PHRASES = {
    ("extra", "small"): "XS", ("x", "small"): "XS", ("xsmall",): "XS", ("extra-small",): "XS",
    ("small",): "S", ("medium",): "M", ("med",): "M", ("large",): "L",
    ("extra", "large"): "XL", ("x", "large"): "XL", ("xlarge",): "XL", ("extra-large",): "XL",
    ("double", "xl"): "XXL", ("double", "extra", "large"): "XXL", ("xx", "large"): "XXL",
    ("xxlarge",): "XXL", ("2", "xl"): "XXL", ("double", "x", "l"): "XXL",
    ("xx-large",): "XXL", ("xx-l",): "XXL", ("xx", "l"): "XXL", ("2x-large",): "XXL", ("xxl",): "XXL",
    ("x-large",): "XL", ("x-l",): "XL", ("x-small",): "XS", ("xx-small",): None, ("lrg",): "L", ("lg",): "L",
    ("sml",): "S", ("medm",): "M", ("xtra", "large"): "XL", ("xtra", "small"): "XS",
    ("chhota",): "S", ("chota",): "S", ("bada",): "L", ("badaa",): "L",
}
SIZE_CUES_BEFORE = {"size", "uk", "waist", "sz", "sizes"}
SIZE_CUES_AFTER = {"uk", "size", "waist", "number", "no", "no.", "sizes", "wala", "waala", "inch", "inches", "sized"}
# "34 ki waist", "10 ka size": a Hindi particle between the number and its cue
HINDI_PARTICLES = {"ki", "ka", "ke", "wali", "wala"}

# Numbers.
EN_UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
            "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
            "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
            "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fourty": 40, "fifty": 50,
            "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
HI_UNITS = {"ek": 1, "do": 2, "teen": 3, "tin": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5,
            "paanc": 5, "chhe": 6, "chhah": 6, "che": 6, "chah": 6, "saat": 7, "sat": 7, "aath": 8,
            "ath": 8, "nau": 9, "das": 10, "dus": 10, "gyarah": 11, "gyaarah": 11, "gyara": 11,
            "barah": 12, "baarah": 12, "bara": 12, "terah": 13, "chaudah": 14, "chaudha": 14,
            "pandrah": 15, "pandra": 15, "pandhrah": 15, "solah": 16, "sola": 16, "satrah": 17,
            "satra": 17, "atharah": 18, "athaarah": 18, "athara": 18, "unnis": 19, "unees": 19,
            "bees": 20, "bis": 20, "pachees": 25, "pachchis": 25, "pachis": 25, "tees": 30,
            "chalis": 40, "chaalis": 40, "pachaas": 50, "pachas": 50}
HI_FRACTION_UNITS = {"dedh": 1.5, "derh": 1.5, "dhai": 2.5, "dhaai": 2.5, "adhai": 2.5,
                     "adhaai": 2.5}
HI_MODIFIERS = {"saadhe": 0.5, "sadhe": 0.5, "saade": 0.5, "sade": 0.5, "sava": 0.25, "savaa": 0.25,
                "paune": -0.25, "pone": -0.25}
HUNDREDS = {"hundred", "hundreds", "sau", "so"}
THOUSANDS = {"thousand", "thousands", "hazaar", "hazar", "hajar", "hazaar", "hajaar", "grand", "k"}
LAKHS = {"lakh", "lakhs", "lac", "lacs"}
MULTIPLIERS = HUNDREDS | THOUSANDS | LAKHS

CURRENCY_WORDS = {"rs", "rs.", "inr", "rupees", "rupee", "rupaye", "rupay", "rupiya", "rupaiya",
                  "₹", "/-", "bucks"}
CURRENCY_PREFIX = {"rs", "rs.", "inr", "₹"}
BUDGET_CUES = [
    ("not", "more", "than"), ("no", "more", "than"), ("not", "over"), ("not", "above"),
    ("not", "exceeding"), ("less", "than"), ("lesser", "than"), ("cheaper", "than"),
    ("lower", "than"), ("under",), ("below",), ("within",), ("max",), ("maximum",), ("upto",),
    ("up", "to"), ("budget",), ("budget", "of"), ("budget", "is"), ("budget", "around"),
    ("at", "most"), ("till",), ("max", "price"), ("price", "under"), ("price", "below"),
    ("under", "a"), ("not", "exceeding"), ("budget", "hai"), ("max", "budget"), ("within", "a"),
    ("for", "under"), ("for", "below"), ("for", "less", "than"), ("in", "budget", "of"),
    ("no", "more", "then"), ("less", "then"), ("price", "range"), ("range",), ("between",),
    ("upper", "limit"), ("limit",), ("ceiling",),
    ("no", "higher", "than"), ("not", "higher", "than"), ("no", "greater", "than"), ("not", "greater", "than"),
    ("not", "beyond"), ("no", "costlier", "than"), ("not", "costlier", "than"), ("capped", "at"), ("cap", "of"),
    ("limit", "is"), ("limit", "of"), ("at", "max"),
    ("won't", "go", "over"), ("wont", "go", "over"), ("will", "not", "go", "over"), ("not", "going", "over"),
    ("won't", "go", "above"), ("wont", "go", "above"), ("won't", "spend", "more", "than"),
    ("price", "cap"), ("price", "cap", "of"), ("price", "cap", "is"), ("with", "a", "cap", "of"), ("a", "cap", "of"),
    ("cap", "is"), ("budget", "cap"), ("budget", "cap", "of"), ("sub",), ("sub", "rs"),
]
BUDGET_CUES = [c for c in BUDGET_CUES if c not in (("between",), ("range",), ("price", "range"))]
BUDGET_CUE_SET = {c for c in BUDGET_CUES}
# Openings of an aside about something the shopper already owns; its words never fill a slot.
# ("i", "have") counts only when "already" follows.
OWNED_CUES = (("i", "already", "own"), ("i", "already", "have"), ("i", "already", "got"), ("i've", "already", "got"),
              ("i", "own"), ("i", "have"))
# Ranges: the upper end is the budget ("between 1000 and 2000", "2000 to 3000", "1500 se 2000 tak")
RANGE_JOINERS = {"and", "to", "se", "till", "until", "-"}
RANGE_LEADS = {"between", "from", "range", "ranging"}
# Minimum prices are never a maximum ("not less than 1000", "1000 and above", "2000 se zyada")
MIN_PHRASES = {("more", "than"), ("not", "less", "than"), ("no", "less", "than"), ("at", "least"),
               ("atleast",), ("minimum",), ("min",), ("above",), ("over",), ("starting", "from"),
               ("starting", "at"), ("upwards", "of"), ("not", "below"), ("not", "under"),
               ("greater", "than"), ("higher", "than")}
MIN_POSTFIX = {("and", "above"), ("or", "more"), ("and", "more"), ("plus",), ("+",), ("se", "zyada"),
               ("se", "jyada"), ("se", "upar"), ("ke", "upar"), ("se", "adhik"), ("onwards",),
               ("or", "above"), ("and", "up"), ("se", "zyaada")}
# Negated values never set their slot ("white, not black", "anything but red", "black nahi chahiye")
NEG_BEFORE = {("not",), ("no",), ("not", "a"), ("not", "an"), ("no", "more"), ("anything", "but"), ("except",), ("other", "than"), ("but", "not"),
              ("without",), ("excluding",), ("avoid",), ("dont", "want"), ("don't", "want"),
              ("not", "in"), ("nothing", "in"), ("anything", "except"), ("brand", "but"), ("brand", "except"),
              ("but", "not"), ("apart", "from"), ("except", "for"), ("other", "brand", "than")}
NEG_AFTER = {("nahi", "chahiye"), ("nahin", "chahiye"), ("nai", "chahiye"), ("mat", "dikhao"),
             ("nahi", "dikhao"), ("not", "needed"), ("nahi", "chaiye"), ("nahi", "chahie"),
             ("ke", "alawa"), ("ke", "alaawa"), ("ke", "alava"), ("ke", "siva"), ("ke", "siwa"),
             ("ko", "chhodke"), ("ko", "chhod", "ke"), ("chhodke",)}
BUDGET_CUE_B = {("around",), ("about",), ("approx",), ("approximately",), ("roughly",),
                ("near",), ("nearly",), ("lagbhag",)}
MIN_CUES = {"above", "over", "more", "zyada", "jyada", "upar", "plus", "+", "starting", "minimum",
            "min", "atleast", "least"}
BUDGET_POSTPOSITIONS = [("tak",), ("se", "kam"), ("ke", "andar"), ("ke", "neeche"), ("ke", "niche"),
                        ("se", "neeche"), ("se", "niche"), ("tak", "ka"), ("tak", "ki"),
                        ("ke", "under"), ("ke", "bheetar"), ("ke", "bhitar"), ("mein",), ("me",),
                        ("max",), ("or", "less"), ("or", "below"), ("or", "under"), ("and", "below"),
                        ("and", "under"), ("ya", "kam"), ("budget",)]

# Correction markers. A marker opens a window: the next slot mention replaces the latest value of
# its slot (which last-mention-wins already does) and no commit happens while the window is open.
CORRECTION_MARKERS = [
    ("oops",), ("sorry",), ("no", "wait"), ("wait", "no"), ("wait",), ("no", "no"), ("no",),
    ("nope",), ("i", "mean"), ("i", "meant"), ("i", "mean,"), ("actually",), ("change", "that", "to"),
    ("change", "it", "to"), ("change", "to"), ("make", "it"), ("make", "that"), ("make", "this"),
    ("or", "rather"), ("rather",), ("instead",), ("scratch", "that"), ("correction",),
    ("matlab",), ("nahi",), ("nahin",), ("nai",), ("na", "na"), ("galti",), ("arre",), ("arey",),
    ("sorry,",), ("my", "bad"), ("let", "me", "change"), ("on", "second", "thought"),
    ("not", "that"), ("or",), ("err",), ("uh", "no"), ("hmm", "no"), ("i", "think"),
    ("better",), ("prefer",), ("swap",), ("switch", "to"), ("ya", "phir"), ("balki",),
    ("my", "mistake"), ("no", "sorry"), ("sorry", "no"), ("i", "mean", "to", "say"), ("let", "me", "correct"),
    ("correct", "that"), ("wait", "wait"), ("hold", "on"), ("not", "that", "one"), ("instead", "of", "that"),
    ("change", "of", "plan"), ("nahi", "nahi"), ("galat",), ("galti", "se"), ("ek", "minute"),
    ("rehne", "do"), ("chhodo",), ("oh", "no"), ("whoops",), ("oopsie",), ("pardon",),
    ("forget", "that"), ("forget", "it"), ("let", "me", "rephrase"), ("rephrase",), ("scrap", "that"),
    ("strike", "that"), ("ignore", "that"), ("cancel", "that"), ("hang", "on"), ("nah",), ("ugh",),
    ("my", "error"), ("wrong", "one"), ("come", "to", "think", "of", "it"), ("on", "reflection"), ("erm",),
    ("rewind",), ("you", "know", "what"), ("swap", "that"), ("change", "it"),
]
HINDI_FUNCTION_WORDS = {"mujhe", "mere", "liye", "chahiye", "chaiye", "dikhao", "kya", "hai", "aapke", "paas",
                        "bhaiya", "milega", "ka", "ki", "ke", "wala", "waala", "nahi", "nahin", "tak",
                        "aur", "matlab", "haan", "na", "se", "kam", "andar", "hazaar", "sau"}
# Words that, as the last word heard, might be the start of a marker.
MARKER_STARTS = {m[0] for m in CORRECTION_MARKERS} | {"oh"}
# "no" followed by these is a budget cue or filler, never a correction.
NO_FOLLOWERS_NOT_MARKER = {"more", "than", "then", "hidden", "extra", "higher", "greater", "costlier",
                           "rush", "hurry", "problem", "issue", "issues", "worries", "pressure"}
# A number next to one of these is a time, an age or a count of something else, never a filter.
NOT_A_FILTER_AFTER = {"pm", "am", "days", "day", "years", "year", "yrs", "months", "month", "weeks", "week",
                      "hours", "hour", "times", "friends", "people", "minutes"}
NOT_A_FILTER_BEFORE = {"room", "floor", "flat"}
# "make" followed by these is a late constraint, never a correction.
MAKE_FOLLOWERS_NOT_MARKER = {"sure"}
MARKER_NEVER_BEFORE = {"wala", "waala"}
BARE_SIZE_WORDS = {"small", "large", "medium", "big", "chhota", "chota", "bada", "badaa", "med"}
HESITATIONS = {"um", "uh", "umm", "uhh", "hmm"}
# Words that signal a change of mind even inside a phrase the marker list does not know
# ("forget that", "let me rephrase", "go with"); used only to let a later value replace an earlier one.
CORRECTION_HINTS = {"forget", "rephrase", "change", "changed", "instead", "switch", "swap", "rather", "scrap",
                    "ignore", "cancel", "undo", "redo", "correction", "correct", "mistake", "wrong", "oops", "sorry",
                    "actually", "mean", "meant", "nah", "nope", "ugh", "wait", "hang", "strike", "rewind", "erase",
                    "replace", "prefer", "prefers", "rethink", "reconsider", "matlab", "nahi", "galat", "badal", "balki"}

# Phrases that usually close a request (what follows is not a filter). Used as a soft signal for
# the commit policy.
CLOSING_STARTS = {"for", "if", "need", "thanks", "thank", "please", "pls", "plz", "nothing",
                  "as", "chahiye", "milega", "milega?", "hai", "dikhao", "de", "dena", "do",
                  "asap", "urgent", "urgently", "today", "tomorrow", "kindly", "bro", "bhai",
                  "na", "ji", "thx", "ty", "ok", "okay"}
# Ordinary words of a closing phrase ("if you have it", "for my brother's wedding"). Generic English,
# not taken from dev.jsonl.
CLOSING_WORDS = set("""i me my mine you your we our us he him his she her they them it its it's that this
these those a an the some any one two of to in on at by with from for as is am are was were be been
have has had do does did can could would should will shall may might must get got need needs want
wants like looking look find show give send buy order deliver delivery available stock possible
please thanks thank pls plz kindly ok okay sure yes yeah ji bro bhai yaar today tomorrow soon now
asap urgent urgently week weekend month day night morning evening birthday gift present wedding
party festival diwali holi office work gym college school trip travel vacation holiday daily
everyday casual formal use wear brother sister mom mother dad father son daughter wife husband
friend friends cousin uncle aunt boss colleague kid kids child baby family girlfriend boyfriend
too very really quite nice good great best fine just only also too much more less nothing fancy
flashy loud simple plain thing things all that's what which who if then so and or but not""".split())
# Words that announce another filter is coming ("but in green", "ideally XS", "though in navy").
ZONE_OPENERS = {"in", "but", "though", "although", "ideally", "preferably", "maybe", "with", "without", "not",
                "no", "and", "or", "also", "plus", "size", "colour", "color", "brand", "by", "from", "of", "only",
                "except", "instead", "rather", "make", "change", "go", "won't", "wont", "under", "below", "within",
                "max", "budget", "upto", "up", "to", "aur", "lekin", "par", "magar", "ya",
                "he", "she", "they", "we", "his", "her", "their", "prefers", "prefer", "likes", "wants"}
# Words that cannot end a phrase: an article, a preposition, a possessive, "if". A commit never lands
# on one, so a correction that follows the phrase ("for the weekend, wait no, ...") is heard first.
CONTINUES = {"the", "a", "an", "my", "your", "his", "her", "their", "our", "for", "if", "to", "of", "at", "on",
             "as", "this", "that", "these", "those", "some", "any", "is", "are", "was", "be", "you", "have", "has",
             "need", "want", "so", "too", "very", "just", "ke", "ka", "ki", "liye", "mere", "meri", "apne", "it's"}
# Ordinary English words one keystroke from a product word ("pure" / "purse", "safe" / "safed"):
# never corrected.
TYPO_STOP = set("""pure pures came late live safe seen seat side sides sort sorts spot spots port ports tree there
thee rock rocks pans pats ants even older olden hood hoods hoes lack rack kick mall itch pith bottom phone fort
rays shes sued peel ream cram slat sate tack lower owns round writ wist seven trouser sweater golden holder
piece steel reel sell seal real sale sole soles sold shoe shot shut shirk hire hive rush rust bast best cast gary navvy
cart card cards bold bolt boot boots book books loot look loom loose lose loss mild mile mind mint mist
""".split())
FILLERS = {"um", "uh", "hmm", "er", "erm", "like", "matlab", "basically", "so", "ok", "okay", "hm",
           "uhh", "umm", "ah", "acha", "achha", "haan", "ha"}


# --------------------------------------------------------------------------------------------
# Tokens
# --------------------------------------------------------------------------------------------
_NUM_RE = re.compile(r"^(?:(?:rs\.?|inr|₹)\s*)?(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)"
                     r"(k|thousand|rs|/-|rupees)?(?:/-)?$")
_BOUNDARY_CHARS = ",.!?;:"
_DEV_DIGITS = str.maketrans("\u0966\u0967\u0968\u0969\u096a\u096b\u096c\u096d\u096e\u096f\u0964",
                            "0123456789.")
_RANGE_RE = re.compile(r"^(?:rs\.?|inr|\u20b9)?(\d+(?:\.\d+)?)(k)?[-\u2010\u2011/](\d+(?:\.\d+)?)(k)?$")

# Common Devanagari shopping words, read as their Latin spelling (the same mapping as the voice
# normaliser in backend/app/voice/normalise.py), so typed Hindi is understood too.
_DEV_WORDS = {unicodedata.normalize("NFC", k): v for k, v in {
    "\u091c\u0948\u0915\u0947\u091f": "jacket", "\u091c\u0942\u0924\u0947": "shoes", "\u091c\u0942\u0924\u093e": "shoes", "\u0936\u0930\u094d\u091f": "shirt", "\u091f\u0940\u0936\u0930\u094d\u091f": "tshirt",
    "\u091f\u0940-\u0936\u0930\u094d\u091f": "tshirt", "\u091c\u0940\u0902\u0938": "jeans", "\u0915\u0941\u0930\u094d\u0924\u093e": "kurta", "\u0915\u0941\u0930\u094d\u0924\u0940": "kurti", "\u0939\u0941\u0921\u0940": "hoodie",
    "\u0921\u094d\u0930\u0947\u0938": "dress", "\u091f\u094b\u092a\u0940": "cap", "\u0915\u0948\u092a": "cap", "\u0918\u0921\u093c\u0940": "watch", "\u092c\u091f\u0941\u0906": "wallet", "\u0935\u0949\u0932\u0947\u091f": "wallet",
    "\u092c\u0948\u0917": "bag", "\u092c\u0948\u0915\u092a\u0948\u0915": "backpack", "\u091a\u092a\u094d\u092a\u0932": "chappal", "\u0938\u0948\u0902\u0921\u0932": "sandals", "\u0938\u094d\u0928\u0940\u0915\u0930\u094d\u0938": "sneakers",
    "\u0939\u0947\u0921\u092b\u093c\u094b\u0928": "headphones", "\u0939\u0947\u0921\u092b\u094b\u0928": "headphones", "\u091f\u094d\u0930\u0948\u0915": "track", "\u092a\u0948\u0902\u091f": "pants", "\u091c\u0949\u0917\u0930\u094d\u0938": "joggers",
    "\u0938\u093e\u0907\u091c\u093c": "size", "\u0938\u093e\u0907\u091c": "size", "\u0928\u0902\u092c\u0930": "number", "\u090f\u092e": "M", "\u090f\u0932": "L", "\u090f\u0938": "S", "\u090f\u0915\u094d\u0938\u090f\u0932": "XL",
    "\u090f\u0915\u094d\u0938\u090f\u0938": "XS", "\u0921\u092c\u0932": "double", "\u0938\u094d\u092e\u0949\u0932": "small", "\u092e\u0940\u0921\u093f\u092f\u092e": "medium", "\u0932\u093e\u0930\u094d\u091c": "large",
    "\u0915\u093e\u0932\u093e": "kaala", "\u0915\u093e\u0932\u0940": "kaali", "\u0932\u093e\u0932": "laal", "\u0938\u092b\u0947\u0926": "safed", "\u0938\u092b\u093c\u0947\u0926": "safed", "\u0928\u0940\u0932\u093e": "neela",
    "\u0928\u0940\u0932\u0940": "neeli", "\u0939\u0930\u093e": "hara", "\u092a\u0940\u0932\u093e": "peela", "\u0917\u0941\u0932\u093e\u092c\u0940": "gulabi", "\u092d\u0942\u0930\u093e": "bhura", "\u0928\u0947\u0935\u0940": "navy",
    "\u0917\u094d\u0930\u0947": "grey", "\u092e\u0930\u0942\u0928": "maroon", "\u092c\u0947\u091c": "beige", "\u0911\u0932\u093f\u0935": "olive",
    "\u090f\u0915": "ek", "\u0926\u094b": "do", "\u0924\u0940\u0928": "teen", "\u091a\u093e\u0930": "chaar", "\u092a\u093e\u0902\u091a": "paanch", "\u092a\u093e\u0901\u091a": "paanch", "\u091b\u0939": "chhe",
    "\u091b\u0903": "chhe", "\u0938\u093e\u0924": "saat", "\u0906\u0920": "aath", "\u0928\u094c": "nau", "\u0926\u0938": "das", "\u0917\u094d\u092f\u093e\u0930\u0939": "gyarah",
    "\u092c\u093e\u0930\u0939": "barah", "\u092a\u0902\u0926\u094d\u0930\u0939": "pandrah", "\u0938\u094b\u0932\u0939": "solah", "\u0938\u0924\u094d\u0930\u0939": "satrah", "\u092c\u0940\u0938": "bees",
    "\u0938\u094c": "sau", "\u0938\u093e\u0925\u0947": "saadhe", "\u0938\u093e\u0920\u0947": "saadhe", "\u0938\u093e\u0921\u093c\u0947": "saadhe", "\u0939\u091c\u093c\u093e\u0930": "hazaar", "\u0939\u091c\u093e\u0930": "hazaar",
    "\u0938\u093e\u0922\u093c\u0947": "saadhe", "\u0938\u093e\u0922\u0947": "saadhe", "\u0921\u0947\u0922\u093c": "dedh", "\u0922\u093e\u0908": "dhai", "\u0938\u0935\u093e": "sava", "\u092a\u094c\u0928\u0947": "paune",
    "\u0924\u0915": "tak", "\u0938\u0947": "se", "\u0915\u092e": "kam", "\u0915\u0947": "ke", "\u0905\u0902\u0926\u0930": "andar", "\u0928\u0940\u091a\u0947": "neeche",
    "\u0930\u0941\u092a\u092f\u0947": "rupees", "\u0930\u0941\u092a\u090f": "rupees", "\u092c\u091c\u091f": "budget",
    "\u092e\u0941\u091d\u0947": "mujhe", "\u091a\u093e\u0939\u093f\u090f": "chahiye", "\u092e\u0947\u0930\u0947": "mere", "\u0932\u093f\u090f": "liye", "\u0926\u093f\u0916\u093e\u0913": "dikhao", "\u0915\u093e": "ka",
    "\u0915\u0940": "ki", "\u0935\u093e\u0932\u093e": "wala", "\u0914\u0930": "aur", "\u0928\u0939\u0940\u0902": "nahi", "\u092e\u0924\u0932\u092c": "matlab", "\u092c\u094d\u0930\u093e\u0902\u0921": "brand",
    "\u092a\u094d\u0932\u0940\u091c\u093c": "please", "\u092a\u094d\u0932\u0940\u091c": "please", "\u092e\u0947\u0902": "mein", "\u0939\u0948": "hai", "\u0915\u094d\u092f\u093e": "kya", "\u092e\u093f\u0932\u0947\u0917\u093e": "milega",
}.items()}
_DEV_RE = re.compile(r"[\u0900-\u097f]")
_EDGE_RE = re.compile(r"^([\"'(\[]*)(.*?)([.,!?;:\u0964\"')\]]*)$", re.S)


def _latin(raw):
    """A known Devanagari word becomes its Latin spelling, punctuation kept."""
    lead, core, tail = _EDGE_RE.match(raw.strip()).groups()
    word = _DEV_WORDS.get(unicodedata.normalize("NFC", core))
    return raw if word is None else lead + word + tail.replace("\u0964", ".")


class Token(object):
    __slots__ = ("raw", "w", "boundary", "num", "num_kind", "currency", "upper", "lo")

    def __init__(self, raw):
        if _DEV_RE.search(raw):
            raw = _latin(raw)
        self.raw = raw
        s = raw.strip().translate(_DEV_DIGITS)  # Devanagari digits and danda
        self.boundary = bool(s) and s[-1] in _BOUNDARY_CHARS
        # strip quotes and trailing punctuation, keep internal hyphen and apostrophe
        s = s.strip("\"'()[]{}")
        while s and s[-1] in _BOUNDARY_CHARS + "\"')]":
            s = s[:-1]
        while s and s[0] in "\"'([":
            s = s[1:]
        self.upper = s.isupper()
        w = s.lower()
        if w.endswith("'s") and len(w) > 3:
            w = w[:-2]
        if w.endswith("/-"):
            w = w[:-2]
        self.currency = False
        if w.startswith("₹"):
            self.currency = True
            w = w[1:] or "₹"  # a lone rupee sign ("Rs 2000" typed with a space) stays a currency word
        elif re.match(r"^(rs\.?|inr)\d", w):
            self.currency = True
            w = re.sub(r"^(rs\.?|inr)", "", w)
        self.w = w
        self.num = None
        self.lo = None
        self.num_kind = None  # "digits", "k", "decimal", "grouped", "range"
        rm = _RANGE_RE.match(w)
        if rm:
            lo, lk, hi, hk = float(rm.group(1)), rm.group(2), float(rm.group(3)), rm.group(4)
            self.num = hi * (1000 if (hk or lk) else 1)  # "2-3k" is up to 3000
            self.lo = lo * (1000 if (hk or lk) else 1)
            self.num_kind = "range"
            return
        m = _NUM_RE.match(w)
        if m and m.group(1):
            digits = m.group(1).replace(",", "")
            try:
                val = float(digits)
            except ValueError:
                val = None
            if val is not None:
                suffix = m.group(2)
                if suffix in ("k", "thousand"):
                    self.num = val * 1000
                    self.num_kind = "k"
                else:
                    self.num = val
                    self.num_kind = "decimal" if "." in digits else "digits"
                    if suffix in ("rs", "/-", "rupees"):
                        self.currency = True
                if "," in m.group(1):
                    self.num_kind = "grouped"


def _one_edit(a, b):
    """True when a and b differ by one insertion, deletion or adjacent swap."""
    if a == b:
        return False
    if len(a) == len(b):
        # an adjacent swap ("runnign"); a substitution is not a typo here ("catch" is not "watch")
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]
    if len(a) > len(b):
        a, b = b, a
    if len(b) - len(a) != 1:
        return False
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def tokenize(words):
    out = []
    for raw in words:
        if raw is None:
            continue
        raw = str(raw)
        gm = re.match(r"^(uk|size|sz|waist)(\d{1,2})([,.!?;:]?)$", raw.strip(), re.I)
        if gm:  # "uk11", "size10,": a cue and a number written together
            out.append(Token(gm.group(1)))
            out.append(Token(gm.group(2) + gm.group(3)))
            continue
        gm = re.match(r"^(\d{1,2})(uk|no)([,.!?;:]?)$", raw.strip(), re.I)
        if gm:  # "11UK", "36UK"
            out.append(Token(gm.group(1)))
            out.append(Token(gm.group(2) + gm.group(3)))
            continue
        # "under5400", "within2k": a budget cue and a price written together
        gm = re.match(r"^(under|below|within|upto|max|budget|sub)((?:rs\.?|₹)?(?:\d{1,3}(?:,\d{2,3})+|\d{3,}|\d+(?:\.\d+)?k)(?:/-)?[,.!?;:]?)$",
                      raw.strip(), re.I)
        if gm:
            out.append(Token(gm.group(1)))
            out.append(Token(gm.group(2)))
            continue
        if not raw.strip():
            continue
        # a single "word" from the harness may still hold a space (voice or typed input)
        for piece in raw.split():
            out.append(Token(piece))
    return out


# --------------------------------------------------------------------------------------------
# Reading of the request so far
# --------------------------------------------------------------------------------------------
class Mention(object):
    __slots__ = ("slot", "value", "tier", "start", "end", "text")

    def __init__(self, slot, value, tier, start, end, text):
        self.slot, self.value, self.tier = slot, value, tier
        self.start, self.end, self.text = start, end, text

    def as_dict(self):
        return {"slot": self.slot, "value": self.value, "tier": self.tier, "start": self.start,
                "end": self.end, "text": self.text}


class Reading(object):
    """What the words so far say, and what they might still turn into."""

    def __init__(self):
        self.mentions = []            # Mention, in order
        self.markers = []             # (start, end, text)
        self.pending = {}             # slot -> set of possible values, or None meaning any value
        self.pending_marker = False   # the last word may start a correction marker
        self.open_correction = False  # a marker was heard and no slot mention followed yet
        self.corrections = []         # (slot, old, new, marker_text, position)
        self.closing = False          # the last word looks like the start of a closing phrase
        self.n_tokens = 0
        self.last_slot_change = -1    # token index of the latest change to a slot value
        self.safe_at = -1             # token index of the first safe cue (past the correction zone)
        self.tentative = {}           # slot -> value of a phrase that may still grow (display only)
        self.resolved = None          # slot -> Mention chosen for that slot
        self.ambiguous = {}           # slot -> set of values when it changed without a marker
        self.excluded = {}            # slot -> values the shopper rejected ("not black")
        self.min_price = None         # a minimum price ("above 1000"): tie-break only, never a filter
        self.hinglish = False         # the request uses Hindi function words

    def values(self, tiers=("A",)):
        """Latest value per slot among mentions of the given tiers (last mention wins)."""
        out = {}
        for m in self.mentions:
            out[m.slot] = m
        return {s: (m.value if m.tier in tiers else None) for s, m in out.items()}

    def latest(self):
        """The mention that stands for each slot (set by the parser's resolution rules)."""
        if self.resolved is not None:
            return dict(self.resolved)
        out = {}
        for m in self.mentions:
            out[m.slot] = m
        return out


class Parser(object):
    """Turns the word buffer into a Reading. Re-run on every word: requests are short."""

    def __init__(self, catalogue_rows):
        self._final = False
        cats = sorted({r["category"] for r in catalogue_rows})
        cols = sorted({r["colour"] for r in catalogue_rows if r["colour"]})
        brands = sorted({r["brand"] for r in catalogue_rows if r["brand"]})
        self.categories, self.colours, self.brands = cats, cols, brands
        self.sizes_by_cat = {}
        for r in catalogue_rows:
            self.sizes_by_cat.setdefault(r["category"], set()).add(r["size"])
        self.all_sizes = {s for v in self.sizes_by_cat.values() for s in v if s}
        self.numeric_sizes = {s for s in self.all_sizes if s.isdigit()}

        self.phrases = {}  # tuple(words) -> (slot, value, tier)
        self.max_len = 1

        def add(text, slot, value, tier):
            key = tuple(text.lower().split())
            if not key:
                return
            if key in self.phrases and self.phrases[key][2] == "A" and tier == "B":
                return
            self.phrases[key] = (slot, value, tier)
            self.max_len = max(self.max_len, len(key))

        for cat in cats:
            add(cat, "category", cat, "A")
        for cat, syns in CATEGORY_SYNONYMS.items():
            if cat not in cats:
                continue
            for s in syns:
                add(s, "category", cat, "B" if s in CATEGORY_TIER_B else "A")
        for s, cat in CATEGORY_AMBIGUOUS_B.items():
            if cat in cats:
                add(s, "category", cat, "B")
        for col in cols:
            add(col, "colour", col, "A")
        for col, syns in COLOUR_SYNONYMS.items():
            if col not in cols:
                continue
            for s in syns:
                add(s, "colour", col, "A")
        for s, col in COLOUR_TIER_B.items():
            if col in cols:
                add(s, "colour", col, "B")
        for b in brands:
            add(b, "brand", b, "A")
            add(b.replace(" ", ""), "brand", b, "A")
        for key, val in SIZE_WORD_PHRASES.items():
            if val is not None and val in self.all_sizes:
                tier = "B" if key[0] in ("chhota", "chota", "bada", "badaa") else "A"
                self.phrases[key] = ("size", val, tier)
                self.max_len = max(self.max_len, len(key))
        # prefixes: tuple -> set of (slot, value) reachable by extending it
        self.prefixes = {}
        for key, (slot, value, tier) in self.phrases.items():
            for i in range(1, len(key)):
                self.prefixes.setdefault(key[:i], set()).add((slot, value))
        self.brand_lower = {b.lower(): b for b in brands}
        self.brand_lower.update({b.lower().replace(" ", ""): b for b in brands})
        self.fuzzy_words = {}
        for key, (slot, value, tier) in self.phrases.items():
            if len(key) == 1 and len(key[0]) >= 5 and key[0].isalpha():
                self.fuzzy_words[key[0]] = (slot, value)
        self.marker_set = {tuple(m) for m in CORRECTION_MARKERS}
        self.phrase_heads = {p[0] for p in self.phrases}
        # every word the parser has a reading for, plus ordinary closing words: used by the zone
        # rule to tell "for my brother" (known) from an unfamiliar word that may open a correction
        known = {w for p in self.phrases for w in p} | {w for m in CORRECTION_MARKERS for w in m}
        known |= {w for c in BUDGET_CUES for w in c} | {w for c in MIN_PHRASES | MIN_POSTFIX for w in c}
        known |= {w for c in BUDGET_POSTPOSITIONS for w in c} | {w for c in SAFE_PAIRS for w in c}
        known |= {w for k in SIZE_WORD_PHRASES for w in k} | set(LETTER_SIZES) | set(SINGLE_LETTER_SIZES)
        known |= SAFE_WORDS | CLOSING_STARTS | FILLERS | HINDI_FUNCTION_WORDS | CURRENCY_WORDS
        known |= SIZE_CUES_BEFORE | SIZE_CUES_AFTER | set(EN_UNITS) | set(HI_UNITS) | MULTIPLIERS
        known |= set(HI_FRACTION_UNITS) | set(HI_MODIFIERS) | CLOSING_WORDS
        self.known_words = known
        self.marker_max = max(len(m) for m in CORRECTION_MARKERS)

    # ---- numbers ---------------------------------------------------------------------------
    @staticmethod
    def _is_num_word(t, nxt=None):
        w = t.w
        if t.num is not None:
            return True
        if w in EN_UNITS or w in HI_FRACTION_UNITS or w in HI_MODIFIERS:
            return True
        if w in MULTIPLIERS - {"k", "so", "grand"}:
            return True
        if w in HI_UNITS:
            return True
        return False

    def parse_number(self, toks, i):
        """Greedy number phrase starting at i. Returns (value, j_exclusive, words_used, open_end)
        or None. open_end is True when the phrase could still grow with the next word."""
        total, cur, frac = 0.0, None, 0.0
        j = i
        used_mult = False
        has_digit_terminal = False
        n = len(toks)
        last_kind = None
        last_unit = 0
        while j < n:
            t = toks[j]
            w = t.w
            if j > i and toks[j - 1].boundary:
                break
            if j > i and j + 1 < n and (w, toks[j + 1].w) in self.phrases:
                break  # "pandrah sau | one piece": the number stops where a product phrase starts
            if has_digit_terminal and j > i:
                break  # "4k aath number", "700 nau": a finished price is not followed by more digits
            if t.num is not None:
                if last_kind in ("num", "unit") and cur is not None:
                    break  # "2000 1500" two numbers
                if last_kind == "mult" and total > 0 and t.num >= 100:
                    break  # "2 grand 1300", "ek hazaar 600": a finished price, then another number
                if last_kind == "mult" and (total > 0 or (cur or 0) > 0) and j + 1 < n and toks[j + 1].w in SIZE_CUES_AFTER:
                    break  # "two thousand 32 waist": the 32 is a size
                if t.num_kind in ("k", "range"):
                    total += t.num
                    cur = None
                    has_digit_terminal = True
                    last_kind = "mult"
                    used_mult = True
                else:
                    step = 1
                    if frac and t.num >= 100:
                        # "saadhe 3,000" is 3,500: the half applies to the leading unit
                        step = 1000 if t.num % 1000 == 0 else 100 if t.num % 100 == 0 else 1
                    cur = (cur or 0) + t.num + frac * step
                    frac = 0.0
                    last_kind = "num"
                    if t.num >= 100 or t.num_kind == "grouped" or t.currency:
                        has_digit_terminal = True
                j += 1
                continue
            if w in HI_MODIFIERS and j + 1 < n and (toks[j + 1].w in HI_UNITS or toks[j + 1].w in EN_UNITS
                                                    or toks[j + 1].num is not None):
                if j > i:
                    break  # "UK 7 saadhe paanch hazaar": saadhe starts a new number
                frac = HI_MODIFIERS[w]
                j += 1
                last_kind = "mod"
                continue
            unit = None
            if w in EN_UNITS:
                unit = EN_UNITS[w]
            elif w in HI_FRACTION_UNITS:
                unit = HI_FRACTION_UNITS[w]
            elif w in HI_UNITS and (w,) in self.phrases:
                # "tees" is a plural of tee and Hindi for thirty: a number only before a multiplier
                if j + 1 < n and toks[j + 1].w in MULTIPLIERS:
                    unit = HI_UNITS[w]
            elif w in HI_UNITS:
                # Hindi units double as English words ("do", "teen", "sat"): only count them when a
                # multiplier or size cue follows or they sit inside an already started number
                if (j + 1 < n and (toks[j + 1].w in MULTIPLIERS or toks[j + 1].w in ("number", "no.", "size"))) \
                        or (last_kind in ("mult",) and cur is None) or (j > i) \
                        or (j > 0 and toks[j - 1].w in SIZE_CUES_BEFORE):
                    unit = HI_UNITS[w]
                elif j + 1 == n and not self._final:
                    unit = HI_UNITS[w]  # last word: may still become a number
            if unit is not None and last_kind == "mult" and cur is None and total > 0:
                # after "thousand", a number word joins only as "... five hundred"
                if not any(toks[k].w in HUNDREDS for k in range(j + 1, min(n, j + 3))):
                    unit = None
            if unit is not None:
                if last_kind == "num" and cur is not None:
                    break  # "9 ek": a digit is not followed by a number word
                if last_kind == "unit" and not (last_unit >= 20 and last_unit % 10 == 0 and unit < 10):
                    break  # only tens + ones join ("twenty five"); "eleven ek" is two things
                last_unit = unit
                cur = (cur or 0) + unit + frac
                frac = 0.0
                last_kind = "unit"
                j += 1
                continue
            if w in HUNDREDS and (last_kind in ("unit", "num") or (w == "hundred" and j > i)):
                if w == "so" and last_kind != "unit":
                    break
                cur = (cur if cur is not None else 1) * 100
                last_kind = "mult"
                used_mult = True
                j += 1
                continue
            if w in THOUSANDS and w != "k" and (last_kind in ("unit", "num", "mult") or w == "thousand"):
                if w == "grand" and last_kind not in ("unit", "num"):
                    break
                total += (cur if cur is not None else 1) * 1000
                cur = None
                last_kind = "mult"
                used_mult = True
                j += 1
                continue
            if w == "k" and last_kind in ("unit", "num"):
                total += (cur or 0) * 1000
                cur = None
                last_kind = "mult"
                used_mult = True
                j += 1
                continue
            if w in LAKHS and last_kind in ("unit", "num"):
                total += (cur or 1) * 100000
                cur = None
                last_kind = "mult"
                used_mult = True
                j += 1
                continue
            if w == "a" and j + 1 < n and toks[j + 1].w in MULTIPLIERS and j == i:
                cur = 1
                last_kind = "unit"
                j += 1
                continue
            if w == "and" and j > i and j + 1 < n and (toks[j + 1].w in EN_UNITS or toks[j + 1].w == "a"):
                j += 1
                continue
            if w == "a" and j + 1 < n and toks[j + 1].w == "half" and last_kind in ("unit", "num"):
                j += 1
                continue
            if w == "half" and last_kind in ("unit", "num", "mult"):
                # "two and a half thousand"
                cur = (cur or 0) + 0.5
                j += 1
                continue
            if w == "point" and j + 1 < n and toks[j + 1].w in EN_UNITS and cur is not None:
                cur = cur + EN_UNITS[toks[j + 1].w] / 10.0
                j += 2
                continue
            break
        if j == i:
            return None
        value = total + (cur or 0)
        if value <= 0:
            return None
        last = toks[j - 1]
        open_end = False
        if j == n and not last.boundary and not self._final:
            # could still grow with the next word
            if last.num is not None:
                open_end = not has_digit_terminal or (last.num < 100 and last.num_kind != "k")
                if last.num_kind == "k" or last.currency or last.num_kind == "grouped":
                    open_end = False
                elif last.num is not None and last.num >= 100 and last.num_kind == "digits":
                    open_end = False
            else:
                open_end = True
        return int(round(value)), j, used_mult, open_end

    # ---- helpers ---------------------------------------------------------------------------
    @staticmethod
    def _match_seq(toks, i, seqs, maxlen=4):
        """Longest sequence from seqs (set of tuples) that starts at i."""
        best = None
        for L in range(min(maxlen, len(toks) - i), 0, -1):
            key = tuple(t.w for t in toks[i:i + L])
            if key in seqs:
                # a marker made of several words should not swallow boundaries in its middle
                best = L
                break
        return best

    @staticmethod
    def _ends_with(toks, j, seqs, maxlen=4):
        """Longest sequence from seqs that ends right before index j."""
        for L in range(min(maxlen, j), 0, -1):
            key = tuple(t.w for t in toks[j - L:j])
            if key in seqs:
                return L
        return 0

    # ---- main ------------------------------------------------------------------------------
    def parse(self, words, final=False):
        """final=True: the request is complete, so nothing at the end is still growing."""
        self._final = final
        try:
            R = self._parse(words, final)
            if final:
                fixed = self._fix_typos(words, R)
                if fixed is not None:
                    R = self._parse(fixed, final)
                    R.typo_fixed = True
            return R
        finally:
            self._final = False

    def _fix_typos(self, words, R):
        """Final reading only, so it never affects a commit: a word the parser does not know, one
        edit away from a category, colour, size or brand word ("shrt", "oive", "medum", "lrge"),
        is read as that word when the slot it would fill is still empty."""
        if not hasattr(self, "_typo_targets"):
            t = {}
            for key, (slot, value, tier) in self.phrases.items():
                for w in key:
                    if len(w) >= 5 and w.isalpha():
                        t.setdefault(w, slot)
            for key, val in SIZE_WORD_PHRASES.items():
                for w in key:
                    if len(w) >= 5 and w.isalpha():
                        t.setdefault(w, "size")
            for w in list(EN_UNITS) + ["running", "jogging"]:
                if len(w) >= 5:
                    t.setdefault(w, "number" if w in EN_UNITS else "category")
            self._short_typo_targets = [w for w in ("blue", "grey", "gray", "navy", "pink", "gold")
                                        if (w,) in self.phrases]
            for w in self._short_typo_targets:
                t.setdefault(w, "colour")
            self._typo_targets = t
        toks = tokenize(words) if words and not isinstance(words[0], Token) else list(words)
        filled = {m.slot for m in R.mentions}
        changed = False
        out = []
        for idx, tk in enumerate(toks):
            w = tk.w
            if len(w) >= 4 and w.isalpha() and w not in self.known_words and tk.num is None \
                    and w not in TYPO_STOP:
                hits = {c for c in self._typo_targets if c[0] == w[0] and abs(len(c) - len(w)) <= 1 and _one_edit(w, c)}
                # four-letter colour words ("grye", "nvay", "bllue"): only swapped or doubled
                # letters, since adding or dropping any other letter too often spells a real word
                hits |= {c for c in self._short_typo_targets if c[0] == w[0] and _one_edit(w, c)
                         and (len(w) == len(c) or (len(w) == len(c) + 1 and
                              any(w[k] == w[k + 1] and w[:k] + w[k + 1:] == c for k in range(len(c)))))}
                nxt = toks[idx + 1].w if idx + 1 < len(toks) else None
                slots = {self._typo_targets[c] for c in hits}
                joins = len(hits) == 1 and (next(iter(hits)), nxt) in self.phrases  # "oive green"
                if len(hits) == 1 and (joins or not (slots & filled)):
                    c = hits.pop()
                    tk = Token(c + (tk.raw[-1] if tk.boundary else ""))
                    changed = True
            out.append(tk)
        return out if changed else None

    def parse_plain(self, words):
        """The final reading without typo correction."""
        self._final = True
        try:
            return self._parse(words, True)
        finally:
            self._final = False

    def _split_hyphens(self, toks):
        """A hyphenated word the vocabulary does not know is read as its parts: "jet-black",
        "XL-sized", "extra small-sized". Known words ("t-shirt", "navy-blue", "xx-l"), price ranges
        ("2000-3000") and size pairs ("L/XL", "S-M") stay whole."""
        out = None
        for idx, tk in enumerate(toks):
            w = tk.w
            if "-" in w and tk.num is None and (w,) not in self.phrases and w not in self.known_words:
                parts = [p for p in tk.raw.strip(_BOUNDARY_CHARS).split("-") if p]
                vals = [LETTER_SIZES.get(p.lower()) or SINGLE_LETTER_SIZES.get(p.lower()) for p in parts]
                if len(parts) >= 2 and not (len(parts) == 2 and all(vals)):
                    if out is None:
                        out = list(toks[:idx])
                    tail = tk.raw[len(tk.raw.rstrip(_BOUNDARY_CHARS)):]
                    for n_, p in enumerate(parts):
                        out.append(Token(p + (tail if n_ == len(parts) - 1 else "")))
                    continue
            if out is not None:
                out.append(tk)
        return out if out is not None else toks

    def _parse(self, words, final):
        toks = tokenize(words) if words and not isinstance(words[0], Token) else list(words)
        toks = self._split_hyphens(toks)
        R = Reading()
        R.n_tokens = n = len(toks)
        mentions = []
        i = 0
        consumed = [False] * n
        budget_cues = BUDGET_CUE_SET
        while i < n:
            t = toks[i]
            w = t.w
            if not w:
                i += 1
                continue
            # 1) correction markers
            L = self._match_seq(toks, i, self.marker_set, self.marker_max)
            if L:
                key = tuple(x.w for x in toks[i:i + L])
                nxt = toks[i + L].w if i + L < n else None
                is_marker = True
                if len(key) > 1 and key[-1] == "no" and nxt in NO_FOLLOWERS_NOT_MARKER:
                    is_marker = False  # "hmm no more than 2000": a budget cue, not "hmm no"
                if key == ("no",) and (nxt in NO_FOLLOWERS_NOT_MARKER or (nxt is None and not t.boundary)):
                    is_marker = False if nxt in NO_FOLLOWERS_NOT_MARKER else None
                if key in (("make", "it"), ("make", "that"), ("make", "this")) and nxt in MAKE_FOLLOWERS_NOT_MARKER:
                    is_marker = False
                if key == ("or",) and not (i > 0 and toks[i - 1].boundary) and nxt is not None:
                    # "black or navy": an alternative, treat like a marker (the later value wins,
                    # but nothing is certain until it arrives)
                    is_marker = True
                if key in (("i", "think"), ("better",), ("prefer",)) and not (i > 0 and toks[i - 1].boundary):
                    is_marker = False
                if key == ("no",) and not t.boundary and nxt is not None and nxt in self.phrase_heads:
                    is_marker = False  # "no black": a negation or an unmarked change, never a marker
                if key in (("wait",),) and nxt is None and not t.boundary:
                    is_marker = None
                if key == ("or",) and nxt in ("below", "less", "under", "lower", "more", "above"):
                    is_marker = False  # "1900 or below": part of the budget, not a correction
                if is_marker:
                    R.markers.append((i, i + L, " ".join(x.raw for x in toks[i:i + L])))
                    for k in range(i, i + L):
                        consumed[k] = True
                    i += L
                    continue
                if is_marker is None:
                    R.pending_marker = True
            # 2) numbers (budget or size)
            num = self.parse_number(toks, i) if self._is_num_word(t) else None
            if num is not None:
                value, j, used_mult, open_end = num
                k2 = i - 1
                while k2 >= 0 and toks[k2].w in CURRENCY_PREFIX:
                    k2 -= 1
                lead = toks[k2].w if k2 >= 0 else None
                joiner = toks[j].w if j < n else None
                if joiner in RANGE_JOINERS and not toks[j - 1].boundary and j + 1 < n \
                        and self._is_num_word(toks[j + 1]):
                    nxt_num = self.parse_number(toks, j + 1)
                    if nxt_num is not None and nxt_num[0] >= 100 and (
                            lead in RANGE_LEADS or joiner != "and" or toks[i].currency):
                        hi, j2, used2, open2 = nxt_num
                        if 100 <= value < hi:
                            R.min_price = value  # "5500 to 6500": never answer below 5500
                        if open2:
                            R.pending["max_price"] = None
                            R.tentative["max_price"] = hi
                        else:
                            mentions.append(Mention("max_price", int(hi), "A", i, j2,
                                                    " ".join(x.raw for x in toks[i:j2])))
                        for kk in range(i, j2):
                            consumed[kk] = True
                        i = j2
                        continue
                if not final and value >= 100 and joiner in RANGE_JOINERS and j + 1 == n and \
                        (joiner != "and" or lead in RANGE_LEADS):
                    # "2000 to", "between 1000 and": the real budget is the number still to come
                    # (the joiner is consumed too, so "and" is not taken as a closing cue)
                    R.pending["max_price"] = None
                    for kk in range(i, j + 1):
                        consumed[kk] = True
                    i = j + 1
                    continue
                if lead in RANGE_LEADS and value >= 100:
                    if j == n and not final:
                        R.pending["max_price"] = None
                    # "from 1000" with no upper end is not a maximum, but it is a floor
                    if not open_end:
                        R.min_price = value
                    for kk in range(i, j):
                        consumed[kk] = True
                    i = j
                    continue
                kind, tier = self._classify_number(toks, i, j, value, used_mult)
                if kind == "size":
                    sv = str(value)
                    if sv in self.numeric_sizes:
                        mentions.append(Mention("size", sv, tier, i, j, " ".join(x.raw for x in toks[i:j])))
                        for k in range(i, j):
                            consumed[k] = True
                        i = j
                        continue
                elif kind == "budget":
                    if toks[i].num_kind == "range" and toks[i].lo and 100 <= toks[i].lo < value:
                        R.min_price = toks[i].lo  # "1500-2500": never answer below 1500
                    if not final and j == n and not toks[-1].boundary and tier == "A":
                        # the last word heard may still become a range ("budget 600 | to 1600")
                        open_end = True
                    if open_end:
                        R.pending["max_price"] = None
                        R.tentative["max_price"] = value
                    else:
                        mentions.append(Mention("max_price", value, tier, i, j,
                                                " ".join(x.raw for x in toks[i:j])))
                    for k in range(i, j):
                        consumed[k] = True
                    i = j
                    continue
                elif kind == "min":
                    if not open_end:
                        R.min_price = value
                    j += self._min_postfix_len(toks, j)  # "and above" is part of the phrase
                    for k in range(i, j):
                        consumed[k] = True
                    i = j
                    continue
                elif kind == "pending":
                    # a bare number at the end of what we heard: size or budget, not known yet
                    R.pending["max_price"] = None
                    R.pending["size"] = None
                    i = j
                    continue
            # 3) lexicon phrases (longest match)
            matched = False
            for L in range(min(self.max_len, n - i), 0, -1):
                key = tuple(x.w for x in toks[i:i + L])
                if key in (("small",), ("large",), ("big",)) and i + 1 < n and not toks[i].boundary and not (i > 0 and toks[i - 1].w in ("size", "in", "sz")) and \
                        toks[i + 1].w in ("change", "changes", "thing", "things", "issue", "request", "doubt",
                                          "question", "favour", "favor", "problem", "detail", "note",
                                          "update", "edit", "tweak"):
                    continue  # "small change, navy colour": not a size
                if key in (("cap",), ("caps",)) and ((i > 0 and toks[i - 1].w in ("price", "budget", "a", "spending"))
                                                     or (i + 1 < n and (toks[i + 1].w in ("of", "is", "at") or toks[i + 1].num is not None))):
                    continue  # "price cap 3500", "with a cap of 7500": a budget, not the caps category
                if key in (("lower",), ("lowers",)) and i + 1 < n and toks[i + 1].w == "than":
                    continue  # "lower than 3000" is a budget cue, not track lowers
                if key in self.phrases:
                    # do not let a phrase cross a comma in its middle ("navy, blue" is still fine)
                    slot, value, tier = self.phrases[key]
                    if slot == "size" and key in (("small",), ("large",), ("medium",)) and i > 0 \
                            and toks[i - 1].w in ("extra", "x"):
                        pass
                    mentions.append(Mention(slot, value, tier, i, i + L, " ".join(x.raw for x in toks[i:i + L])))
                    for k in range(i, i + L):
                        consumed[k] = True
                    # open phrase at the end: could still grow into a different value
                    if i + L == n and not toks[-1].boundary and key in self.prefixes:
                        alts = {sv for sv in self.prefixes[key] if sv[0] == slot or True}
                        if any(v != (slot, value) for v in alts):
                            for s2, v2 in alts:
                                cur = R.pending.get(s2, set())
                                if cur is not None:
                                    cur = set(cur)
                                    cur.add(v2)
                                R.pending[s2] = cur
                            R.pending.setdefault(slot, set())
                            if R.pending[slot] is not None:
                                R.pending[slot].add(value)
                    i += L
                    matched = True
                    break
            if matched:
                continue
            # 4) letter sizes
            sz = self._letter_size(toks, i)
            if sz is not None and isinstance(sz[0], tuple):
                pair = [v for v in sz[0] if v in self.all_sizes]
                for v in pair:
                    mentions.append(Mention("size", v, "B", i, i + 1, toks[i].raw))
                if len(pair) == 2:
                    R.ambiguous.setdefault("size", set()).update(pair)
                consumed[i] = True
                i += 1
                continue
            if sz is not None:
                val, L, tier = sz
                if val in self.all_sizes:
                    mentions.append(Mention("size", val, tier, i, i + L, " ".join(x.raw for x in toks[i:i + L])))
                    for k in range(i, i + L):
                        consumed[k] = True
                i += L
                continue
            # 5) prefix of a longer phrase at the very end
            if i == n - 1 or all(not toks[k].w for k in range(i + 1, n)):
                pass
            i += 1

        # Pending prefixes at the end of the buffer (the last one to three words)
        if n and not toks[-1].boundary and not final:
            for L in range(min(self.max_len - 1, n), 0, -1):
                key = tuple(x.w for x in toks[n - L:n])
                if key in self.prefixes and not any(m.end == n and m.start <= n - L for m in mentions
                                                    if (m.slot, m.value) in self.prefixes[key] and False):
                    # skip if the same words already formed a full phrase whose extensions agree
                    alts = self.prefixes[key]
                    full = self.phrases.get(key)
                    if full is not None and all(a == (full[0], full[1]) for a in alts):
                        continue
                    for s2, v2 in alts:
                        cur = R.pending.get(s2, set())
                        if cur is not None:
                            cur = set(cur)
                            cur.add(v2)
                        R.pending[s2] = cur
                    break
            last = toks[-1].w
            if last in SIZE_CUES_BEFORE and last not in ("number", "no.", "no"):
                R.pending["size"] = None
            if last in ("under", "below", "within", "max", "budget", "upto", "than", "to", "rs", "rs.",
                        "inr", "around", "about", "tak", "se", "ke", "maximum", "between") or \
                    toks[-1].currency and toks[-1].num is None:
                R.pending.setdefault("max_price", None)
                R.pending["max_price"] = None
            if last in MARKER_STARTS:
                R.pending_marker = True
            for L in (2, 3):  # "change it", "let me": the first words of a longer marker
                tail = tuple(x.w for x in toks[n - L:n]) if n >= L else None
                if tail and any(len(mk) > L and mk[:L] == tail for mk in self.marker_set):
                    R.pending_marker = True
            if last in ("i",):
                R.pending_marker = True
            if last in self.brand_prefixes():
                R.pending["brand"] = None
            if last in CLOSING_STARTS:
                R.closing = True

        mentions.sort(key=lambda m: (m.start, m.end))
        aside = self._asides(toks, mentions)
        if aside:
            mentions = [m for idx, m in enumerate(mentions) if idx not in aside]
        # Negated values ("not black", "anything but red", "black nahi chahiye") never set their
        # slot; they are remembered as excluded. A bare "no" before a value whose slot already has
        # an earlier value is read as an unmarked change instead ("black no white").
        negated = set()
        for idx, m in enumerate(mentions):
            if m.slot == "max_price":
                continue
            L = self._ends_with(toks, m.start, NEG_BEFORE, 3)
            if L and not any(mk[1] == m.start for mk in R.markers):
                bare_no = L == 1 and toks[m.start - 1].w == "no"
                earlier = any(o.slot == m.slot and o.end <= m.start - 1 for o in mentions)
                # "navy jeans ... no black please": said apart from the first value, so a refusal
                apart = any(o.slot == m.slot and o.end < m.start - 1 for o in mentions)
                refusal = final and apart and m.end < n and toks[m.end].w in ("please", "pls", "plz")
                if refusal or not (bare_no and earlier):
                    negated.add(idx)
                    continue
            # "grey jeans ... black nahi" as the very last words refuses black (final reading only)
            if final and m.end == n - 1 and toks[m.end].w in ("nahi", "nahin") and any(o.slot == m.slot and o.end < m.start and o.value != m.value for o in mentions):
                negated.add(idx)
                consumed[m.end] = True
                R.markers = [mk for mk in R.markers if mk[0] != m.end]
                continue
            for p in NEG_AFTER:
                if tuple(x.w for x in toks[m.end:m.end + len(p)]) == p:
                    negated.add(idx)
                    # "nahi chahiye" here is a negation: neither a correction marker nor a closing cue
                    for kk in range(m.end, m.end + len(p)):
                        consumed[kk] = True
                    R.markers = [mk for mk in R.markers if not (m.end <= mk[0] < m.end + len(p))]
                    break
        for idx in sorted(negated):
            R.excluded.setdefault(mentions[idx].slot, set()).add(mentions[idx].value)
        if negated:
            mentions = [m for idx, m in enumerate(mentions) if idx not in negated]
        R.mentions = mentions
        R.hinglish = any(t.w in HINDI_FUNCTION_WORDS for t in toks)
        if negated and n and toks[-1].w in MARKER_STARTS:
            # the last word may only have looked like a marker start because of the negation
            R.pending_marker = not consumed[n - 1] or R.pending_marker

        # safe cues heard so far (see SAFE_WORDS): after negation, so "nahi chahiye" is not one
        for k in range(n):
            if consumed[k]:
                continue
            w = toks[k].w
            nxt = toks[k + 1].w if k + 1 < n else None
            if w in SAFE_WORDS and any(m.end <= k for m in mentions):
                if w == "and" and nxt in EN_UNITS:
                    continue
                if w == "it" and k > 0 and toks[k - 1].w in ("change", "make", "swap", "switch", "put", "do"):
                    continue  # "change it to ...": a correction on its way, not a closing phrase
                if w == "and" and nxt is None and not final and k > 0 and                         (toks[k - 1].num is not None or self._is_num_word(toks[k - 1])):
                    continue  # "1700 and": may still become "1700 and above" or a range
                R.safe_at = k if R.safe_at < 0 else R.safe_at
            if nxt is not None and (w, nxt) in SAFE_PAIRS and any(m.end <= k for m in mentions):
                R.safe_at = k + 1 if R.safe_at < 0 else min(R.safe_at, k + 1)
        # corrections and the open window
        last_marker_end = R.markers[-1][1] if R.markers else -1
        R.open_correction = bool(R.markers) and not any(m.start >= last_marker_end for m in mentions)
        # Resolution per slot:
        #   a marked correction ("black, sorry, white")      the later value wins, certain
        #   two values side by side ("navy blue", unknown)  one name, first word wins, uncertain
        #   two values apart with no marker                 an unmarked correction, later wins, uncertain
        # An uncertain slot can still be any of its values, so it never certifies a commit.
        latest = {}
        for m in mentions:
            prev = latest.get(m.slot)
            if prev is not None and prev.value != m.value:
                mk = [mk for mk in R.markers if prev.end <= mk[0] <= m.start]
                weak = m.slot == "category" and m.text.lower().strip(_BOUNDARY_CHARS) in CATEGORY_AMBIGUOUS_B
                between = {x.w for x in toks[prev.end:m.start]}
                hinted = bool(between & CORRECTION_HINTS) or (prev.start > 0 and toks[prev.start - 1].w == "not") or \
                    (prev.start > 1 and toks[prev.start - 2].w == "not" and toks[prev.start - 1].w in SIZE_CUES_BEFORE)
                bare_size = m.slot == "size" and m.end - m.start == 1 and toks[m.start].w in BARE_SIZE_WORDS and \
                    not (m.start > 0 and toks[m.start - 1].w in ("size", "in", "fit")) and \
                    not (m.end < len(toks) and toks[m.end].w in ("size", "fit"))
                if not mk and not hinted and bare_size:
                    # "...size M, nice and small please": a bare size word is description, not a change
                    R.ambiguous.setdefault(m.slot, set()).update({prev.value, m.value})
                    continue
                if not mk and not hinted and m.tier == "B" and m.slot != "max_price" and (prev.tier == "A" or weak):
                    # "...black running shoes, I run a coffee shop": a doubtful word with no correction
                    # marker never replaces a clearly said value; the slot only stops certifying
                    R.ambiguous.setdefault(m.slot, set()).update({prev.value, m.value})
                    continue
                adjacent = m.start == prev.end and not toks[prev.end - 1].boundary
                if mk:
                    R.ambiguous.pop(m.slot, None)
                    latest[m.slot] = m
                elif adjacent and m.slot == "category" and (prev.tier == "B") != (m.tier == "B"):
                    # "shoe runners": the clear word names the product, the weak one is generic
                    if m.tier == "A":
                        latest[m.slot] = m
                    continue
                elif adjacent:
                    R.ambiguous.setdefault(m.slot, set()).update({prev.value, m.value})
                    continue
                else:
                    R.ambiguous.setdefault(m.slot, set()).update({prev.value, m.value})
                    latest[m.slot] = m
                R.corrections.append({"slot": m.slot, "old": prev.value, "new": m.value,
                                      "marker": mk[-1][2] if mk else None, "at": m.start})
                R.last_slot_change = max(R.last_slot_change, m.end - 1)
                continue
            if prev is None:
                R.last_slot_change = max(R.last_slot_change, m.end - 1)
            latest[m.slot] = m
        # A leftover word just before a slot word that starts a phrase for another value of the
        # same slot ("running" + "sneakers" when "running sneakers" is unknown) leaves that slot
        # uncertain between the two readings.
        for slot, m in latest.items():
            if m.start > 0 and not consumed[m.start - 1]:
                alts = self.prefixes.get((toks[m.start - 1].w,), set())
                other = {v for s2, v in alts if s2 == slot and v != m.value}
                if other:
                    R.ambiguous.setdefault(slot, set()).update(other | {m.value})
        R.resolved = latest
        return R

    def _asides(self, toks, mentions):
        """Indices of mentions that describe what the shopper already has, not what they want:
        "I own a black bag already", "my blue car is parked outside"."""
        out = set()
        n = len(toks)
        for k in range(n):
            cue = next((c for c in OWNED_CUES if tuple(x.w for x in toks[k:k + len(c)]) == c), None)
            if cue is None:
                continue
            end = start = k + len(cue)
            # the owned thing: up to the next punctuation, its product word, or four words
            while end < min(n, start + 4) and not toks[end - 1].boundary:
                end += 1
                if any(m.slot == "category" and m.end == end and m.start >= start for m in mentions):
                    break
            if cue == ("i", "have") and not any(t.w == "already" for t in toks[start:end + 1]):
                continue  # "I have a size 9 foot" is about the request
            out.update(i for i, m in enumerate(mentions)
                       if m.slot != "max_price" and start <= m.start < end)
        for i, m in enumerate(mentions):
            # "my blue car is ...": a colour on the shopper's own thing that is not a product
            if m.slot != "colour" or m.start == 0 or toks[m.start - 1].w != "my" or m.end >= n \
                    or toks[m.end - 1].boundary:
                continue
            thing = toks[m.end].w
            if not thing.isalpha() or thing in self.known_words:
                continue
            if any(o.slot == "colour" and o.end < m.start for o in mentions) or \
                    (m.end + 1 < n and toks[m.end + 1].w in ("is", "are", "was")):
                out.add(i)
        return out

    def brand_prefixes(self):
        if not hasattr(self, "_bp"):
            self._bp = {b.lower().split()[0] for b in self.brands if " " in b}
        return self._bp

    def _letter_size(self, toks, i):
        t = toks[i]
        w = t.w
        if ("/" in w or "-" in w) and len(w) <= 8:
            parts = [p for p in re.split(r"[/-]", w) if p]
            vals = [LETTER_SIZES.get(p) or SINGLE_LETTER_SIZES.get(p) for p in parts]
            if len(vals) == 2 and all(vals):
                return tuple(vals), 1, "B"
        if w in LETTER_SIZES and LETTER_SIZES[w]:
            return LETTER_SIZES[w], 1, "A"
        if w in SINGLE_LETTER_SIZES:
            prev_w = toks[i - 1].w if i > 0 else None
            next_w = toks[i + 1].w if i + 1 < len(toks) else None
            raw = t.raw.strip(_BOUNDARY_CHARS + "\"'")
            if raw.isupper() or prev_w == "size" or next_w in ("size", "sized"):
                return SINGLE_LETTER_SIZES[w], 1, "A"
        return None

    @staticmethod
    def _min_postfix_len(toks, j):
        """Length of a minimum phrase right after a number ("and above", "se zyada"), or 0."""
        for pp in sorted(MIN_POSTFIX, key=len, reverse=True):
            if tuple(x.w for x in toks[j:j + len(pp)]) == pp:
                return len(pp)
        return 0

    def _classify_number(self, toks, i, j, value, used_mult):
        """('size'|'budget'|'pending'|None, tier)"""
        if any(t.w in HESITATIONS for t in toks[max(0, i - 4):i]):
            # "less than uh 1500", "size um 7": cues are read across the hesitation
            head = [t for t in toks[:i] if t.w not in HESITATIONS]
            shift = i - len(head)
            toks, i, j = head + list(toks[i:]), i - shift, j - shift
        n = len(toks)
        prev = [toks[k].w for k in range(max(0, i - 3), i)]
        # skip currency words when looking back for a cue
        k = i
        cur_seen = toks[i].currency
        while k > 0 and (toks[k - 1].w in CURRENCY_PREFIX):
            k -= 1
            cur_seen = True
        cue_len = self._ends_with(toks, k, BUDGET_CUE_SET, 4)
        cue_b = self._ends_with(toks, k, BUDGET_CUE_B, 2)
        if toks[i].num_kind == "range" and j == i + 1:
            if value < 100:
                return None, None  # "6-7": a size range, not certain
            return "budget", ("A" if (cue_len or cur_seen) else "B")
        nxt = toks[j].w if j < n else None
        nxt2 = (toks[j].w, toks[j + 1].w) if j + 1 < n else None
        prev1 = toks[i - 1].w if i > 0 else None
        prev2 = toks[i - 2].w if i > 1 else None
        if not cur_seen and not cue_len and not used_mult and value < 100 and (nxt in NOT_A_FILTER_AFTER or prev1 in NOT_A_FILTER_BEFORE):
            return None, None
        size_before = prev1 in SIZE_CUES_BEFORE or (prev1 in ("uk",) ) or \
            (prev2 == "size" and prev1 in ("uk", "of", "is", "number", "no", "no.")) or (prev1 == "number" and str(value) in self.numeric_sizes)
        size_after = nxt in SIZE_CUES_AFTER or (nxt in HINDI_PARTICLES and j + 1 < n and toks[j + 1].w in ("waist", "size", "number"))
        if (size_before or size_after) and not used_mult and value < 100 and not cur_seen:
            if size_after and nxt in ("no", "number") and value not in range(1, 50):
                return None, None
            return "size", "A"
        # a minimum ("above 3000", "1000 and above") is never a maximum; a size cue wins over it
        # ("size seven plus"), and the longer phrase wins over a budget cue ("not less than")
        min_len = self._ends_with(toks, k, MIN_PHRASES, 3)
        post = self._min_postfix_len(toks, j)
        if post and toks[j].w in ("plus", "+") and (cue_len or cur_seen):
            post = 0  # "max 1100 plus Tanaro": after a budget cue, "plus" means "also"
        if post and toks[j].w in ("se", "ke") and j + post < n and toks[j + post].w in ("nahi", "nahin", "nai", "mat"):
            return "budget", "A"  # "1000 se zyada nahi": not more than 1000
        if (min_len and min_len >= cue_len) or post:
            return "min", "B"
        if cue_len or cur_seen:
            # "under 2000", "budget rs 1500", "₹900"
            if value < 100 and not used_mult and not cur_seen:
                # "under 2": too small to be a price; wait (it may become "2 thousand")
                if j == n:
                    return "budget", "A"  # open_end will mark it pending
                return None, None
            return "budget", "A"
        if cue_b:
            return "budget", "B"
        # postpositions: "2000 tak", "1700 se kam", "satrah sau ke andar", "2000 rupees"
        if nxt in CURRENCY_WORDS:
            return "budget", "A"
        for pp in BUDGET_POSTPOSITIONS:
            if tuple(x.w for x in toks[j:j + len(pp)]) == pp:
                if value >= 100:
                    return "budget", "A"
        if value >= 100:
            if j == n:
                return "pending", None
            # a bare price-like number with no cue: most likely the budget, but never certain
            # (dev.jsonl has no cue-less budget, so it may inform the answer, never a commit)
            return "budget", "B"
        if j == n and value < 100 and not used_mult:
            # a bare small number at the end: size or the start of a price
            if self._final and prev2 == "in" and prev1 in ("a", "an") and str(value) in self.numeric_sizes:
                return "size", "B"  # "I mean in a 8", with nothing more to come
            return "pending", None
        if value < 50 and str(value) in self.numeric_sizes:
            return "size", "B"
        return None, None


# --------------------------------------------------------------------------------------------
# The agent
# --------------------------------------------------------------------------------------------
class Agent(object):
    """The kit interface: start(request_id), observe(word), finish()."""

    def __init__(self, tools=None, **params):
        self.tools = tools
        self.params = dict(DEFAULT_PARAMS)
        self.params.update(params)
        rows = load_catalogue_rows()
        self.parser = Parser(rows)
        # offline model: attribute tuples and prices only (no product ids)
        self.items = [(r["category"], r["colour"], r["size"], r["brand"], int(r["price"])) for r in rows]
        self._search_fn = _kit_search_fn()
        self.errors = 0                # internal errors contained by the shield (kept across requests)
        self.start(None)

    # ---- searches (always counted) ---------------------------------------------------------
    def _search(self, query, filters, k):
        filters = {key: v for key, v in (filters or {}).items() if v is not None}
        if self.searches_used >= self.params["max_searches"]:
            return None
        self.searches_used += 1
        if self.tools is not None and hasattr(self.tools, "search"):
            return self.tools.search(query=query, filters=filters, k=k)
        if self._search_fn is not None:  # standalone use outside the harness still counts
            return self._search_fn(query, filters, k)
        return []

    # ---- kit interface ---------------------------------------------------------------------
    def start(self, request_id):
        self.request_id = request_id
        self.words = []
        self.committed = None          # product dict we committed to
        self.commit_t = None
        self.searches_used = 0
        self.blocked_reading = None    # reading signature that failed a certificate search
        self.unique_since = None       # word index since which the certificate has held
        self.reading = None
        self.trace = []
        self.last_trace = None

    def observe(self, word):
        """Kit entry point. Never raises: an internal error must not stop the organisers' run."""
        try:
            return self._observe_impl(word)
        except Exception:  # pragma: no cover - exercised by tests/test_crash_shield.py
            self.errors += 1
            if not self.words or self.words[-1] is not word:
                self.words.append(word)
            if self.committed is not None:
                return {"commit": self.committed["product_id"]}
            return None

    def finish(self):
        """Kit entry point. Never raises; falls back to one plain search on the full text."""
        try:
            return self._finish_impl()
        except Exception:  # pragma: no cover
            self.errors += 1
            if self.committed is not None:
                return self.committed["product_id"]
            try:
                text = " ".join(str(w) for w in self.words if w is not None)
                hits = self._search(text, {}, 1)
                return hits[0]["product_id"] if hits else None
            except Exception:
                return None

    def _observe_impl(self, word):
        self.words.append(word)
        R = self.parser.parse(self.words)
        self.reading = R
        belief = self._belief(R)
        count = self._count(belief, limit=None)
        display = self._display_filters(R)
        hazards = self._hazards(R)
        p_corr = self._p_correction_ahead(R)
        confidence = self._confidence(count, hazards, p_corr)
        out = {"filters": display, "confidence": round(confidence, 4)}
        if count == 1 and not hazards:
            if self.unique_since is None:
                self.unique_since = len(self.words)
        else:
            self.unique_since = None
        action = "wait"
        if self.committed is not None:
            out["commit"] = self.committed["product_id"]
            action = "holding"
        elif count == 1 and not hazards and self._policy_allows(R, p_corr):
            sig = self._signature(belief)
            if sig != self.blocked_reading:
                prod = self._certify(belief)
                if prod is not None:
                    self.committed = prod
                    self.commit_t = len(self.words)
                    out["commit"] = prod["product_id"]
                    action = "commit"
                else:
                    self.blocked_reading = sig
                    action = "certificate_failed"
        if self.params.get("trace"):
            step = {"t": len(self.words), "word": word, "filters": display, "count": count,
                    "confidence": round(confidence, 4), "hazards": hazards,
                    "p_correction_ahead": round(p_corr, 4), "action": action,
                    "searches": self.searches_used,
                    "mentions": [m.as_dict() for m in R.mentions],
                    "markers": [{"start": a, "end": b, "text": c} for a, b, c in R.markers],
                    "corrections": R.corrections,
                    "pending": {k: (sorted(v) if isinstance(v, set) else None) for k, v in R.pending.items()},
                    "candidates": self._preview(belief, 5),
                    "commit": self.committed["product_id"] if self.committed else None}
            self.trace.append(step)
            self.last_trace = step
        return out

    def _finish_impl(self):
        if not any(str(w).strip() for w in self.words if w is not None):
            return self.committed["product_id"] if self.committed else None
        R = self.parser.parse(self.words, final=True)
        final = self._final_filters(R)
        if getattr(R, "typo_fixed", False):
            R0 = self.parser.parse_plain(self.words)
            final0 = self._final_filters(R0)
            if (self.committed is not None and self._matches(self.committed, final0)) or (not self._local_hits(final) and self._local_hits(final0)):
                R, final = R0, final0  # a typo guess never overrules a commit or empties the search
        if self.committed is not None and self._matches(self.committed, final):
            return self.committed["product_id"]
        prod = self._final_search(R, final)
        if prod is not None:
            return prod["product_id"]
        return self.committed["product_id"] if self.committed else None

    # ---- belief and certificate ------------------------------------------------------------
    def _belief(self, R):
        """slot -> set of values the finished request could still name, or None for any value."""
        latest = R.latest()
        belief = {}
        for slot in FIELDS + ("max_price",):
            m = latest.get(slot)
            base = {m.value} if (m is not None and m.tier == "A") else None
            if base is not None and slot in R.ambiguous:
                base = set(R.ambiguous[slot])
            if slot in R.pending:
                p = R.pending[slot]
                # the open phrase may still become any of p (or anything at all when p is None)
                base = None if (p is None or base is None) else (set(base) | set(p))
            belief[slot] = base
        if R.open_correction or R.pending_marker:
            # any slot could still change: nothing is certain
            belief = {s: None for s in belief}
        return belief

    def _count(self, belief, limit=None):
        cat, col, size, brand, budget = (belief["category"], belief["colour"], belief["size"],
                                         belief["brand"], belief["max_price"])
        cap = None
        if budget is not None and len(budget) == 1:
            cap = next(iter(budget))
        elif budget is not None:
            cap = max(budget)
        c = 0
        for (pc, pcol, ps, pb, price) in self.items:
            if cat is not None and pc not in cat:
                continue
            if col is not None and pcol not in col:
                continue
            if size is not None and ps and ps not in size:
                continue
            if brand is not None and pb not in brand:
                continue
            if cap is not None and price > cap:
                continue
            c += 1
            if limit is not None and c >= limit:
                return c
        return c

    def _preview(self, belief, k):
        """Top consistent products by the offline model, as attributes only (for the demo)."""
        out = []
        cap = None
        if belief["max_price"] is not None:
            cap = max(belief["max_price"])
        for (pc, pcol, ps, pb, price) in self.items:
            if belief["category"] is not None and pc not in belief["category"]:
                continue
            if belief["colour"] is not None and pcol not in belief["colour"]:
                continue
            if belief["size"] is not None and ps and ps not in belief["size"]:
                continue
            if belief["brand"] is not None and pb not in belief["brand"]:
                continue
            if cap is not None and price > cap:
                continue
            out.append({"category": pc, "colour": pcol, "size": ps, "brand": pb, "price": price})
        total = len(out)
        return {"total": total, "top": out[:k]}

    @staticmethod
    def _signature(belief):
        return tuple((s, tuple(sorted(map(str, v))) if v is not None else None) for s, v in sorted(belief.items()))

    def _certify(self, belief):
        filters = {}
        for s in FIELDS:
            v = belief[s]
            if v is not None and len(v) == 1:
                filters[s] = next(iter(v))
        if belief["max_price"] is not None and len(belief["max_price"]) == 1:
            filters["max_price"] = next(iter(belief["max_price"]))
        if belief["size"] is not None and len(belief["size"]) == 1 and belief["category"] is None:
            # the size may belong to a sized category only; unsized products ignore it
            filters.pop("size", None)
        hits = self._search("", filters, 50)
        if not hits:
            return None
        ok = [h for h in hits if self._in_belief(h, belief)]
        if len(ok) == 1:
            return ok[0]
        return None

    @staticmethod
    def _in_belief(p, belief):
        for s in FIELDS:
            v = belief[s]
            if v is None:
                continue
            if s == "size" and not p["size"]:
                continue
            if p[s] not in v:
                return False
        if belief["max_price"] is not None and int(p["price"]) > max(belief["max_price"]):
            return False
        return True

    def _hazards(self, R):
        h = []
        if R.open_correction:
            h.append("open_correction")
        if R.pending_marker:
            h.append("possible_marker")
        return h

    # ---- commit policy ---------------------------------------------------------------------
    def _p_correction_ahead(self, R):
        """Measured chance that a correction still arrives later in this request (dev.jsonl,
        tools/risk_table.py). The agent never reads data at run time: these are constants."""
        if R.open_correction or R.pending_marker:
            return 1.0
        # past the correction zone: a marked correction was resolved, or a late-constraint or
        # closing cue was heard. A slot that changes without a marker does not count, since that
        # may be a misreading rather than the shopper correcting themselves.
        if R.safe_at >= 0:
            return RISK_PAST_ZONE
        if bool(R.markers) and not R.open_correction:
            # past a resolved correction. In Hindi word order a negation follows the value
            # ("black | nahi chahiye"), so in a Hinglish request wait one word when the word just
            # heard is itself a filter value.
            if not (R.hinglish and any(m.end == R.n_tokens for m in R.mentions)):
                return RISK_PAST_ZONE
        if self._missing_slots(R) >= 1:
            return RISK_SLOTS_LEFT
        return RISK_ALL_SLOTS_SAID

    def _policy_allows(self, R, p_corr):
        """Commit now or wait: the confidence score against the policy's threshold."""
        pol = self.params["policy"]
        if pol == "always":
            return True
        if pol == "never":
            return False
        if R.open_correction or R.pending_marker:
            return False
        cfg = self.params.get("policy_cfg") or POLICIES.get(pol, POLICIES["safe"])
        if p_corr == RISK_PAST_ZONE:
            return self._zone_settled(R, cfg)
        if cfg.get("threshold") is not None:
            return (1.0 - p_corr) >= cfg["threshold"]
        if not cfg.get("outside_zone"):
            return False
        # outside the zone: the certificate must have held for `hold` words with no marker,
        # longer after punctuation, and (optionally) only while a filter is still unnamed
        if cfg.get("require_missing", True) and self._missing_slots(R) == 0:
            return False
        if cfg.get("min_words") and len(self.words) < cfg["min_words"]:
            return False
        last = str(self.words[-1]) if self.words else ""
        hold = cfg.get("hold", 0) + (cfg.get("boundary_extra", 0) if last[-1:] in ",.;:!?" else 0)
        return self.unique_since is not None and len(self.words) - self.unique_since >= hold

    def _zone_settled(self, R, cfg):
        """Inside the zone, optionally wait `zone_hold` words past the cue, and (zone_known) only
        commit on a word the parser has a reading for, so an unfamiliar correction word ("ugh",
        "hang on") arriving after a closing phrase is never committed through."""
        hold = cfg.get("zone_hold", 0)
        if hold:
            cue = R.safe_at
            if R.markers:
                last_end = R.markers[-1][1]
                fix = [m.end - 1 for m in R.mentions if m.start >= last_end]
                if fix:
                    cue = max(cue, min(fix))  # wait past the value that resolved the correction
            if R.n_tokens - 1 - cue < hold:
                return False
        if cfg.get("zone_known") and self.words:
            last = str(self.words[-1])
            tok = tokenize([last])
            w = tok[0].w if tok else ""
            if last[-1:] in ".!?" and cfg.get("zone_stop", True):
                return False  # a full stop: what follows may be "sorry, ..."
            if last[-1:] in ",;:" and cfg.get("zone_comma"):
                return False  # "for the weekend, | nahi yaar, M": a clause just ended
            if cfg.get("zone_openers") and w in ZONE_OPENERS:
                return False  # "though in | navy", "ideally | XS": more filters are on the way
            if cfg.get("zone_value_late") and R.safe_at >= 0 and                     any(m.end == R.n_tokens and m.start > R.safe_at for m in R.mentions):
                return False  # a value inside a late clause ("and also Pacevo | brand")
            if cfg.get("zone_value") and any(m.end == R.n_tokens for m in R.mentions):
                return False  # "and also Pacevo | brand": a value just arrived; let the clause finish
            if cfg.get("zone_grammar") and w in CONTINUES:
                return False  # "for the | weekend", "if you | have it": the phrase is not finished
            if w and tok[0].num is None and w not in self.parser.known_words:
                return False
        return True

    def _missing_slots(self, R):
        """How many filters the shopper has not named yet (size only counts for sized categories)."""
        latest = R.latest()
        cat = latest["category"].value if "category" in latest else None
        slots = ["category", "colour", "brand", "max_price"]
        if cat is None or "" not in self.parser.sizes_by_cat.get(cat, {""}):
            slots.append("size")
        return sum(1 for s in slots if s not in latest)

    @staticmethod
    def _confidence(count, hazards, p_corr):
        """Chance that committing to the best candidate now is right: one over the number of
        products still consistent, times the chance no correction is still coming."""
        if count == 0 or hazards:
            return 0.0
        return (1.0 / count) * (1.0 - p_corr)

    # ---- display and final -----------------------------------------------------------------
    def _display_filters(self, R):
        latest = R.latest()
        out = {"category": None, "colour": None, "size": None, "brand": None, "max_price": None}
        for s, v in R.tentative.items():
            out[s] = v
        for s, m in latest.items():
            if not (s in R.tentative and m.start < max(mm.start for mm in R.mentions)):
                out[s] = m.value
        for s, v in R.tentative.items():
            out[s] = v
        cat = out["category"]
        if cat is not None and out["size"] is not None and "" in self.parser.sizes_by_cat.get(cat, set()):
            out["size"] = None
        return out

    def _final_filters(self, R):
        f = self._display_filters(R)
        # Tier B fuzzy recovery for slots still missing
        if self.words and (f["category"] is None or f["brand"] is None or f["colour"] is None):
            toks = tokenize(self.words)
            used = {k for m in R.mentions for k in range(m.start, m.end)}
            for idx, t in enumerate(toks):
                if idx in used or len(t.w) < 4 or not t.w.isalpha():
                    continue
                excluded = getattr(R, "excluded", {})
                if f["brand"] is None:
                    m = difflib.get_close_matches(t.w, list(self.parser.brand_lower), 1, self.params["fuzzy_cutoff"])
                    if m and self.parser.brand_lower[m[0]] not in excluded.get("brand", ()):
                        f["brand"] = self.parser.brand_lower[m[0]]
                        continue
                m = difflib.get_close_matches(t.w, list(self.parser.fuzzy_words), 1, self.params["fuzzy_cutoff"])
                if m:
                    slot, value = self.parser.fuzzy_words[m[0]]
                    # a value the shopper rejected ("anything but black") is never recovered
                    if f.get(slot) is None and value not in excluded.get(slot, ()):
                        f[slot] = value
        return f

    def _matches(self, p, f):
        for s in FIELDS:
            if f.get(s) is None:
                continue
            if s == "size" and not p["size"]:
                continue
            if str(p[s]).lower() != str(f[s]).lower():
                return False
        if f.get("max_price") is not None and int(p["price"]) > int(f["max_price"]):
            return False
        return True

    def _local_hits(self, f):
        """Products in the offline attribute table that pass these filters (no ids, no search)."""
        cat, col, size, brand, cap = (f.get("category"), f.get("colour"), f.get("size"), f.get("brand"), f.get("max_price"))
        n = 0
        for (pc, pcol, ps, pb, price) in self.items:
            if (cat and pc != cat) or (col and pcol != col) or (brand and pb != brand) or \
                    (size and ps and ps != size) or (cap is not None and price > cap):
                continue
            n += 1
        return n

    def _final_search(self, R, f):
        text = " ".join(str(w) for w in self.words)
        filters = {k: v for k, v in f.items() if v is not None}
        if "size" in filters and filters.get("category") and \
                "" in self.parser.sizes_by_cat.get(filters["category"], set()):
            filters.pop("size")
        # a stated minimum ("above 3000") is a tie-break, so look past the cheapest few hits
        if self._local_hits(filters):
            hits = self._search(text, filters, 50 if getattr(R, "min_price", None) else 10)
            if hits is None:
                return None
            if hits:
                return self._pick(self._prefer(hits, R), filters)
        # relaxation ladder: drop the least certain slots first
        latest = R.latest()
        tier_b = [s for s, m in latest.items() if m.tier != "A" and s in filters]
        order = tier_b + [s for s in ("max_price", "size", "colour", "brand", "category") if s not in tier_b]
        relaxed = dict(filters)
        for s in order:
            if s not in relaxed:
                continue
            relaxed.pop(s)
            if not self._local_hits(relaxed):
                continue  # the offline table says this would be empty: skip the search
            hits = self._search(text, relaxed, 50 if getattr(R, "min_price", None) else 10)
            if hits is None:
                return None
            if hits:
                return self._pick(self._prefer(hits, R), relaxed)
        return None

    @staticmethod
    def _prefer(hits, R):
        """Drop hits the shopper rejected ("not black") or below a stated minimum, if others remain."""
        keep = [h for h in hits if not any(h.get(s) in vals for s, vals in getattr(R, "excluded", {}).items())]
        hits = keep or hits
        lo = getattr(R, "min_price", None)
        if lo:
            above = [h for h in hits if int(h["price"]) >= lo]
            hits = above or hits
        return hits

    @staticmethod
    def _pick(hits, filters):
        return hits[0]


# Correction risk, measured on dev.jsonl by tools/risk_table.py at the moment the certificate first
# holds (outputs/risk_table.json): 0 of 65 such commits past the correction zone were later made
# wrong by a correction, 6 of 94 with at least one slot still unnamed, 15 of 58 with every slot
# already named. Stored as constants: the agent never reads data at run time.
RISK_PAST_ZONE = 0.0
RISK_SLOTS_LEFT = 0.064
RISK_ALL_SLOTS_SAID = 0.259
# Commit when confidence (1 / candidates x (1 - risk)) reaches the threshold.
#   safe   1.00  only a single candidate with no measured correction risk (zero wrong commits)
#   eager  0.93  also commit while slots are still unnamed (more earliness, a few wrong commits)
# Commit rules. Inside the zone (a closing or late-constraint cue, or a resolved correction) every
# rule commits as soon as one product is left. Outside it:
#   safe   never (zero wrong commits on dev and on every stress bank built like dev)
#   eager  when the measured risk is under 7% (filters still unnamed); a few wrong commits
#   best   the submitted rule, chosen by tools/sweep_policy.py: the highest score with zero wrong
#          commits on dev, both wording banks and the adversarial bank (outputs/policy_choice.json)
POLICIES = {
    "safe": {"outside_zone": False},
    "eager": {"threshold": 0.93},
    # 30 Nov 2026 sweep (outputs/policy_choice.json): no rule that commits outside the zone gained
    # more than 0.002 points with zero wrong commits on all four banks, so the submitted rule commits
    # only inside the zone. 5 Dec 2026 (docs/robust-eval.md): inside the zone it also waits while the
    # last word ends a sentence or is a word the parser has no reading for. Same dev score (43.97),
    # wrong commits on 1,000 late corrections 281 -> 251, on the robust 1,000 15 -> 11.
    # 6 Dec 2026: also wait on a word that ends a clause with a comma, or one that announces another
    # filter ("though in | navy", "ideally | XS"). Dev 43.93; wrong-commit requests on the external
    # held-out suite 310 -> 251, on the late-correction bank 242 -> 211 (docs/robust-eval.md).
    "best": {"outside_zone": False, "zone_known": True, "zone_comma": True, "zone_openers": True},
    # strict: the same, the commit lands only on the word after the cue, and never on a word that needs
    # another after it ("for the |"). Late-correction bank 211 -> 53 wrong commits, robust 1,000 11 -> 0,
    # at 2.6 points of dev earliness (dev 41.3, 0 wrong commits either way). AGENTX_POLICY=strict
    "strict": {"outside_zone": False, "zone_known": True, "zone_comma": True, "zone_openers": True,
               "zone_hold": 1, "zone_grammar": True},
}
