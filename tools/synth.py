"""Synthetic stress requests over the real catalogue, in the same JSON shape as dev.jsonl.

Two wording banks:
  seen      phrasings that also occur in dev.jsonl
  held_out  phrasings that do not occur in dev.jsonl and are partly outside the agent's lexicon
            (new openers, closers, synonyms, typos, number styles, correction markers)

Gold `filters`, `target` and `earliest` come from the generator itself, so they do not depend on
the agent's parser. `earliest` uses the kit's definition: the word after which what has been
said already pins the target for good (corrections resolved).

    python tools/synth.py --n 3000 --seed 7
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from common import KIT, OUT  # noqa: E402

UNSIZED = {"backpacks", "caps", "headphones", "watches", "wallets"}

CAT_FORMS = {
    "seen": {
        "running shoes": ["running shoes", "runners", "jogging shoes", "running sneakers"],
        "sneakers": ["sneakers", "casual shoes", "casual sneakers"],
        "sandals": ["slides", "floaters", "sandals"],
        "t-shirts": ["t-shirt", "tshirt", "tee", "t shirt"],
        "shirts": ["shirt"],
        "jeans": ["jeans", "denims", "pair of jeans"],
        "dresses": ["dress"],
        "kurtas": ["kurta"],
        "hoodies": ["hoodie", "hooded sweatshirt"],
        "jackets": ["jacket"],
        "track pants": ["trackpants", "track pants", "joggers"],
        "backpacks": ["backpack", "rucksack", "bag pack"],
        "caps": ["cap"],
        "headphones": ["headphones", "headset"],
        "watches": ["wrist watch", "watch"],
        "wallets": ["wallet"],
    },
    "held_out": {
        "running shoes": ["running trainers", "jogging sneakers", "running shoe", "marathon shoes"],
        "sneakers": ["casual sneaker", "canvas shoes", "everyday shoes", "snekers"],
        "sandals": ["flip flops", "chappals", "sliders", "slippers"],
        "t-shirts": ["tees", "tee shirt", "t-shirts", "tshirts"],
        "shirts": ["formal shirt", "casual shirt", "shirts"],
        "jeans": ["denim jeans", "jean", "pair of denims"],
        "dresses": ["frock", "one piece", "dresses"],
        "kurtas": ["kurti", "kurtas"],
        "hoodies": ["hoody", "sweatshirt", "hoodi"],
        "jackets": ["windcheater", "jackets"],
        "track pants": ["sweatpants", "jogger", "track pant", "joogers"],
        "backpacks": ["laptop bag", "school bag", "bagpack"],
        "caps": ["baseball cap", "topi"],
        "headphones": ["earphones", "headphone", "headsets"],
        "watches": ["wristwatch", "ghadi"],
        "wallets": ["card holder", "billfold"],
    },
}
COL_FORMS = {
    "seen": {"navy": ["navy", "navy blue"], "olive": ["olive", "olive green"], "grey": ["grey", "gray"]},
    "held_out": {"navy": ["navy-blue", "navy"], "olive": ["olive-green"], "grey": ["greys", "gray"],
                 "gold": ["golden"], "silver": ["silvery"]},
}
# Wording traps: requests built like dev's, worded in ways dev never uses. Zero wrong commits required.
TRAPS = ["trap_range", "trap_min", "trap_negation", "trap_late_correction", "trap_new_marker",
         "trap_dev_digits", "trap_disfluent"]
CORRECTION_TRAPS = {"trap_late_correction", "trap_new_marker"}
# Structure traps: a correction after the closing phrase. Dev has none (0 of 300), so these probe
# the safe rule's one assumption and are reported separately (outputs/synth_structure.jsonl).
STRUCTURE_TRAPS = ["trap_after_closer", "trap_double_correction", "trap_correction_after_late_cue"]
NEW_MARKERS = ["my mistake,", "no sorry,", "hold on,", "galat,", "rehne do,", "whoops,", "let me correct,",
               "wait wait,", "nahi nahi,", "oh no,"]
HI_COL = {"black": ["kaala", "kala"], "red": ["laal"], "pink": ["gulabi"], "brown": ["bhura"],
          "white": ["safed"], "blue": ["neela"], "green": ["hara"], "yellow": ["peela"]}

SIZE_LETTER_WORDS = {"XS": ["XS", "extra small"], "S": ["S", "small"], "M": ["M", "medium"],
                     "L": ["L", "large"], "XL": ["XL", "extra large"], "XXL": ["XXL", "double XL", "2XL"]}
NUM_WORDS = {6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven"}
HI_NUM = {6: "chhe", 7: "saat", 8: "aath", 9: "nau", 10: "das"}

OPENERS = {
    "seen": ["", "", "show me", "I need", "I'm looking for", "can you find me", "get me",
             "hey, do you have any", "hi, I want", "looking for", "do you have", "I'd like"],
    "held_out": ["could you show me", "searching for", "please find", "want to buy", "need some",
                 "any chance you have", "help me find", "i am searching for", "quickly show",
                 "kindly show me"],
}
CLOSERS = {
    "seen": ["", "", "", "for my brother", "for a wedding", "if you have it", "please", "thanks",
             "for the gym", "for office", "as a gift", "need it this week", "nothing too flashy",
             "for my dad", "thank you"],
    "held_out": ["", "", "for my cousin", "for college", "it is urgent", "for a party",
                 "for my wife", "for daily use", "as a present", "by friday"],
}
HI_OPENERS = ["mujhe", "mere liye", "kya aapke paas", "bhaiya, dikhao", "ek"]
HI_CLOSERS = ["chahiye", "milega?", "hai kya?", "dikhao na", "chahiye please"]
LATE_CUES = {"seen": ["oh, and", "also,", "and make sure it's", "one more thing,", "oh and it has to be", "and"],
             "held_out": ["btw,", "plus", "oh also", "and it should be", "ek aur baat,"]}
CORR_MARKERS = {"seen": ["oops,", "sorry,", "no wait,", "I mean", "actually,", "make that", "no no,",
                         "wait, I meant", "or rather", "no, change that to"],
                "held_out": ["sorry I meant", "scratch that,", "on second thought,", "correction,",
                             "hmm no,", "instead", "matlab", "nahi,"]}
BUDGET_CUES = {"seen": ["under", "below", "within", "max", "up to", "not more than", "budget",
                        "less than", "for under"],
               "held_out": ["no more than", "at most", "upto", "maximum", "cheaper than",
                            "budget of", "not over"]}
EN_TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy",
           80: "eighty", 90: "ninety"}
EN_ONES = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight",
           9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
           15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen"}
HI_HUNDREDS = {11: "gyarah", 12: "barah", 13: "terah", 14: "chaudah", 15: "pandrah", 16: "solah",
               17: "satrah", 18: "atharah"}
HI_SMALL = {1: "ek", 2: "do", 3: "teen", 4: "chaar", 5: "paanch", 6: "chhe", 7: "saat", 8: "aath",
            9: "nau"}


def en_number(v):
    """Spoken English for a price that is a multiple of 100."""
    def below_100(x):
        if x < 20:
            return EN_ONES[x]
        t, o = divmod(x, 10)
        return EN_TENS[t * 10] + ("" if o == 0 else " " + EN_ONES[o])
    h = v // 100
    if v % 1000 == 0:
        return below_100(v // 1000) + " thousand"
    if h < 100 and h not in (10,):
        return below_100(h) + " hundred"
    th, rest = divmod(v, 1000)
    return below_100(th) + " thousand " + below_100(rest // 100) + " hundred"


def price_forms(v, bank, rng, hindi=False):
    forms = [str(v), "{:,}".format(v), "₹" + str(v), "rs " + str(v)]
    if v % 100 == 0:
        forms.append(en_number(v))
    if v % 1000 == 0:
        forms.append("{}k".format(v // 1000))
    elif v % 100 == 0:
        forms.append("{}k".format(v / 1000.0).rstrip("0").rstrip("."))
    if bank == "held_out":
        forms += ["rs." + str(v), str(v) + " rupees", "INR " + str(v)]
        if v % 1000 == 0:
            forms.append("{} grand".format(v // 1000) if v // 1000 < 10 else str(v))
    if hindi:
        h = v // 100
        if v % 1000 == 0 and v // 1000 in HI_SMALL:
            return HI_SMALL[v // 1000] + " hazaar"
        if h in HI_HUNDREDS and v % 100 == 0:
            return HI_HUNDREDS[h] + " sau"
        if v % 1000 == 500 and v // 1000 in HI_SMALL and v // 1000 >= 3:
            return "saadhe " + HI_SMALL[v // 1000] + " hazaar"
        if v == 1500:
            return "dedh hazaar"
        if v == 2500:
            return "dhai hazaar"
    return rng.choice(forms)


class Gen(object):
    def __init__(self, seed, bank):
        self.rng = random.Random(seed)
        # the adversarial bank uses the unseen wording plus the traps in make_adversarial()
        self.id_prefix = bank
        self.bank = "held_out" if bank in ("adversarial", "structure") else bank
        with open(KIT / "catalogue.csv", newline="", encoding="utf-8") as fh:
            self.cat = list(csv.DictReader(fh))
        for p in self.cat:
            p["price"] = int(p["price"])
        self.colours = sorted({p["colour"] for p in self.cat})
        self.brands = sorted({p["brand"] for p in self.cat})
        self.sizes = {}
        for p in self.cat:
            self.sizes.setdefault(p["category"], set()).add(p["size"])

    # -- consistency -------------------------------------------------------------------------
    def matches(self, f):
        out = []
        for p in self.cat:
            ok = True
            for k in ("category", "colour", "size", "brand"):
                if f.get(k) is not None and p[k] != f[k]:
                    ok = False
                    break
            if ok and f.get("max_price") is not None and p["price"] > f["max_price"]:
                ok = False
            if ok:
                out.append(p)
        return out

    # -- surface forms -----------------------------------------------------------------------
    def cat_form(self, c, hindi):
        bank = CAT_FORMS[self.bank] if self.rng.random() < 0.6 or self.bank == "seen" else CAT_FORMS["seen"]
        forms = bank.get(c) or CAT_FORMS["seen"][c]
        return self.rng.choice(forms)

    def col_form(self, c, hindi):
        if hindi and c in HI_COL and self.rng.random() < 0.5:
            return self.rng.choice(HI_COL[c])
        forms = COL_FORMS[self.bank].get(c) or COL_FORMS["seen"].get(c) or [c]
        w = self.rng.choice(forms)
        return self.rng.choice(["", "in "]) + w if self.rng.random() < 0.4 else w

    def size_form(self, s, cat, hindi):
        r = self.rng
        if s.isdigit():
            v = int(s)
            if cat == "jeans":
                return r.choice(["{} waist", "waist {}", "size {}"]).format(v)
            word = NUM_WORDS.get(v, s)
            if hindi and v in HI_NUM and r.random() < 0.5:
                return HI_NUM[v] + " number"
            return r.choice(["size {}", "size {} UK", "UK {}", "{} UK", "size {w}"]).format(v, w=word)
        w = r.choice(SIZE_LETTER_WORDS[s])
        return r.choice(["size {}", "{} size", "{}", "{}"]).format(w)

    def brand_form(self, b, hindi):
        r = self.rng
        if hindi and r.random() < 0.4:
            return r.choice(["{} ka", "{} wala", "{} brand"]).format(b)
        return r.choice(["{}", "{}", "by {}", "from {}", "{} brand", "only {}"]).format(b)

    def budget_form(self, v, hindi):
        r = self.rng
        if hindi and r.random() < 0.6:
            num = price_forms(v, self.bank, r, hindi=True)
            return r.choice(["{} tak", "{} se kam", "{} ke andar", "budget {}"]).format(num)
        cue = r.choice(BUDGET_CUES[self.bank] if r.random() < 0.6 else BUDGET_CUES["seen"])
        return "{} {}".format(cue, price_forms(v, self.bank, r))

    # -- one request -------------------------------------------------------------------------
    def make_adversarial(self, idx):
        """Dev's structure (at most one correction, never with a late constraint) in wording dev
        never uses: one or two traps from TRAPS."""
        r = self.rng
        traps = r.sample(TRAPS, r.choice([1, 1, 2]))
        if sum(t in CORRECTION_TRAPS for t in traps) > 1:
            traps = [t for t in traps if t not in CORRECTION_TRAPS] + ["trap_new_marker"]
        if any(t in CORRECTION_TRAPS for t in traps):
            kind = r.choice(["plain", "plain", "code_mixed"])
            return self.make(idx, traps=traps, kind=kind, base_correction=False)
        return self.make(idx, traps=traps)

    def make_structure(self, idx):
        """Structures dev never has: a second correction, a correction after a late-constraint
        cue, or a correction after the closing phrase."""
        trap = self.rng.choice(STRUCTURE_TRAPS)
        if trap == "trap_correction_after_late_cue":
            return self.make(idx, traps=["trap_late_correction"], kind="late_constraint", base_correction=False)
        if trap == "trap_double_correction":
            return self.make(idx, traps=[trap], kind=self.rng.choice(["correction", "plain"]))
        return self.make(idx, traps=[trap])

    def _apply_traps(self, parts, f, p, traps, tags, render, hindi=False):
        r = self.rng
        body = [k for k, (txt, s, v) in enumerate(parts) if s not in (None, "marker")]
        for trap in traps:
            if trap == "trap_range" and f["max_price"]:
                hi = f["max_price"]
                lo = hi - r.choice([500, 1000])
                if lo >= 200:
                    forms = ["between {lo} and {hi}", "{lo} to {hi}", "from {lo} to {hi}", "{lo}-{hi}",
                             "rs {lo} to {hi}", "budget {lo} to {hi}"]
                    if lo % 1000 == 0 and hi % 1000 == 0:
                        forms.append("{lk}-{hk}k")
                    txt = r.choice(forms).format(lo=lo, hi=hi, lk=lo // 1000, hk=hi // 1000)
                    for k, (t0, s, v) in enumerate(parts):
                        if s == "max_price":
                            parts[k] = (txt, s, v)
                    tags.append(trap)
            elif trap == "trap_min":
                m = (p["price"] // 100) * 100 - r.choice([100, 300, 500])
                if m >= 100:
                    txt = r.choice(["above {m}", "more than {m}", "not less than {m}", "at least {m}",
                                    "{m} and above", "{m} se zyada", "over {m}", "starting from {m}"]).format(m=m)
                    parts.insert(r.randint(1, len(parts)), (txt, None, None))
                    tags.append(trap)
            elif trap == "trap_negation":
                bad = r.choice([c for c in self.colours if c != f["colour"]])
                # Hindi word order ("black nahi chahiye") only in Hinglish requests
                forms = ["{c} nahi chahiye", "not {c}"] if hindi else                     ["not {c}", "anything but {c}", "except {c}", "other than {c}", "not in {c}"]
                txt = r.choice(forms).format(c=bad)
                parts.insert(r.randint(1, len(parts)), (txt + r.choice([",", ""]), None, None))
                tags.append(trap)
            elif trap in ("trap_late_correction", "trap_new_marker"):
                cands = [k for k in body if parts[k][1] in ("colour", "size", "brand")]
                if not cands:
                    continue
                k = r.choice(cands)
                slot, val = parts[k][1], parts[k][2]
                wrong = self.wrong_value(slot, f)
                if wrong is None:
                    continue
                parts[k] = (render(slot, wrong), slot, wrong)
                marker = r.choice(NEW_MARKERS if trap == "trap_new_marker" else CORR_MARKERS["seen"])
                fix = [(marker, "marker", None), (render(slot, val), slot, val)]
                if trap == "trap_new_marker":
                    # inline, right after the wrong value, the way dev places most corrections
                    parts[k] = (parts[k][0].rstrip(",") + ",", slot, wrong)
                    parts[k + 1:k + 1] = fix
                else:
                    # late: after the other filters, before the closing phrase and any late cue
                    # (dev's end corrections: "size 8 UK, ... sorry, I meant UK 9 for my dad")
                    at = len(parts)
                    while at > 0 and parts[at - 1][1] is None:
                        at -= 1
                    parts[at - 1] = (parts[at - 1][0].rstrip(",") + r.choice([",", "."]),) + parts[at - 1][1:]
                    parts[at:at] = fix
                tags.append(trap)
                tags.append("correction")
            elif trap == "trap_after_closer":
                # out of dev's distribution: a correction after the closing phrase
                cands = [k for k in body if parts[k][1] in ("colour", "size", "brand")]
                if not cands or parts[-1][1] is not None:
                    continue
                k = r.choice(cands)
                slot, val = parts[k][1], parts[k][2]
                wrong = self.wrong_value(slot, f)
                if wrong is None:
                    continue
                parts[k] = (render(slot, wrong), slot, wrong)
                parts[-1] = (parts[-1][0].rstrip(",") + ",", None, None)
                parts += [(r.choice(CORR_MARKERS["seen"]), "marker", None), (render(slot, val), slot, val)]
                tags.append(trap)
                tags.append("correction")
            elif trap == "trap_double_correction":
                ks = [k for k in body if parts[k][1] == "colour"]
                if not ks:
                    continue
                k = ks[0]
                w1, w2 = r.sample([c for c in self.colours if c != f["colour"]], 2)
                parts[k:k] = [(w1 + ",", "colour", w1), ("sorry,", "marker", None), (w2 + ",", "colour", w2),
                              (r.choice(["no wait,", "I mean", "actually,"]), "marker", None)]
                tags.append(trap)
                tags.append("correction")
            elif trap == "trap_dev_digits":
                table = str.maketrans("0123456789", "०१२३४५६७८९")
                parts[:] = [(t0.translate(table) if s in ("size", "max_price") else t0, s, v) for t0, s, v in parts]
                tags.append(trap)
            elif trap == "trap_disfluent":
                for _ in range(r.randint(1, 3)):
                    parts.insert(r.randint(1, len(parts)), (r.choice(["um", "uh", "hmm", "like", "umm"]), None, None))
                tags.append(trap)
        return parts

    def make(self, idx, traps=None, kind=None, base_correction=True):
        r = self.rng
        while True:
            p = r.choice(self.cat)
            sized = p["category"] not in UNSIZED
            f = {"category": p["category"], "colour": p["colour"],
                 "size": p["size"] if sized else None,
                 "brand": p["brand"] if r.random() < 0.85 else None,
                 "max_price": None}
            if r.random() < 0.75:
                step = r.choice([100, 500, 1000])
                f["max_price"] = ((p["price"] + step - 1) // step) * step
            m = self.matches(f)
            if len(m) != 1:
                # add the missing slots until the request names exactly one product
                if f["brand"] is None:
                    f["brand"] = p["brand"]
                if f["max_price"] is None:
                    f["max_price"] = ((p["price"] + 99) // 100) * 100
                m = self.matches(f)
            if len(m) == 1 and m[0]["product_id"] == p["product_id"]:
                break
        if kind is None:
            kind = r.choices(["plain", "correction", "late_constraint", "code_mixed"], [55, 20, 17, 8])[0]
        hindi = kind == "code_mixed" or r.random() < 0.04
        tags = [] if kind == "plain" else [kind]
        if hindi and "code_mixed" not in tags:
            tags.append("code_mixed")

        def render(slot, value):
            if slot == "category":
                return self.cat_form(value, hindi)
            if slot == "colour":
                return self.col_form(value, hindi)
            if slot == "size":
                return self.size_form(value, f["category"], hindi)
            if slot == "brand":
                return self.brand_form(value, hindi)
            return self.budget_form(value, hindi)

        slots = [s for s in ("category", "colour", "size", "brand", "max_price") if f[s] is not None]
        r.shuffle(slots)
        late = None
        if kind == "late_constraint" or (base_correction and hindi and r.random() < 0.3 and "late_constraint" not in tags):
            late = slots.pop(r.randrange(1, len(slots))) if len(slots) > 2 else None
            if late and "late_constraint" not in tags:
                tags.append("late_constraint")
        parts = []  # list of (text, slot, value) ; slot None for filler
        opener = r.choice(HI_OPENERS) if hindi else r.choice(OPENERS[self.bank] if r.random() < 0.5 else OPENERS["seen"])
        if opener:
            parts.append((opener, None, None))
        corr_slot = None
        if base_correction and (kind == "correction" or (hindi and r.random() < 0.25 and not late)):
            corr_slot = r.choice([s for s in slots if s != "category"] or slots)
            if "correction" not in tags:
                tags.append("correction")
        end_correction = corr_slot is not None and r.random() < 0.45
        for i, s in enumerate(slots):
            if s == corr_slot and not end_correction:
                wrong = self.wrong_value(s, f)
                if wrong is not None:
                    parts.append((render(s, wrong), s, wrong))
                    parts.append((r.choice(CORR_MARKERS[self.bank] if r.random() < 0.5 else CORR_MARKERS["seen"]), "marker", None))
            parts.append((render(s, f[s]), s, f[s]))
            if i < len(slots) - 1 and r.random() < 0.35:
                parts[-1] = (parts[-1][0] + ",", parts[-1][1], parts[-1][2])
        if end_correction:
            wrong = self.wrong_value(corr_slot, f)
            if wrong is not None:
                # the first mention of corr_slot was the correct value; make it the wrong one
                for k, (txt, s, v) in enumerate(parts):
                    if s == corr_slot:
                        parts[k] = (render(corr_slot, wrong), corr_slot, wrong)
                        break
                parts[-1] = (parts[-1][0].rstrip(",") + r.choice([",", ".", ""]), parts[-1][1], parts[-1][2])
                parts.append((r.choice(CORR_MARKERS[self.bank] if r.random() < 0.5 else CORR_MARKERS["seen"]), "marker", None))
                parts.append((render(corr_slot, f[corr_slot]), corr_slot, f[corr_slot]))
        if late:
            parts[-1] = (parts[-1][0].rstrip(",") + r.choice([",", ".", ""]), parts[-1][1], parts[-1][2])
            cue = r.choice(LATE_CUES[self.bank] if r.random() < 0.5 else LATE_CUES["seen"])
            parts.append((cue, None, None))
            parts.append((render(late, f[late]), late, f[late]))
        closer = r.choice(HI_CLOSERS) if hindi else r.choice(CLOSERS[self.bank] if r.random() < 0.5 else CLOSERS["seen"])
        if closer:
            parts.append((closer, None, None))

        if traps:
            parts = self._apply_traps(parts, f, p, traps, tags, render, hindi)
        words, annotated = [], []
        for txt, s, v in parts:
            ws = txt.split()
            for k, w in enumerate(ws):
                words.append(w)
                annotated.append((s, v) if k == len(ws) - 1 else (None, None))
        earliest = self.earliest(annotated, p["product_id"])
        return {"id": "{}-{:05d}".format(self.id_prefix, idx), "text": " ".join(words), "words": words,
                "filters": f, "target": p["product_id"], "earliest": earliest, "tags": sorted(set(tags)),
                "bank": self.id_prefix}

    def wrong_value(self, slot, f):
        r = self.rng
        if slot == "colour":
            opts = [c for c in self.colours if c != f["colour"]]
        elif slot == "brand":
            opts = [b for b in self.brands if b != f["brand"]]
        elif slot == "size":
            opts = sorted(s for s in self.sizes[f["category"]] if s and s != f["size"])  # sorted: sets vary per process
        elif slot == "max_price":
            return f["max_price"] + r.choice([-500, 500, 1000]) if f["max_price"] > 600 else f["max_price"] + 500
        elif slot == "category":
            opts = [c for c in self.sizes if c != f["category"] and (c in UNSIZED) == (f["category"] in UNSIZED)]
        else:
            return None
        return r.choice(opts) if opts else None

    def earliest(self, annotated, target):
        """First word after which the said-so-far reading pins the target for good."""
        n = len(annotated)
        unique_at = []
        state = {}
        for t, (s, v) in enumerate(annotated, 1):
            if s and s != "marker":
                state[s] = v
            m = self.matches(state)
            unique_at.append(len(m) == 1 and m[0]["product_id"] == target)
        e = n
        for t in range(n, 0, -1):
            if unique_at[t - 1]:
                e = t
            else:
                break
        return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    for bank, offset in (("seen", 0), ("held_out", 1000), ("adversarial", 2000), ("structure", 3000)):
        g = Gen(args.seed + offset, bank)
        make = {"adversarial": g.make_adversarial, "structure": g.make_structure}.get(bank, g.make)
        path = OUT / "synth_{}.jsonl".format(bank)
        with open(path, "w", encoding="utf-8") as fh:
            for i in range(args.n // 2):
                fh.write(json.dumps(make(i), ensure_ascii=False) + "\n")
        print("wrote", path)


if __name__ == "__main__":
    main()
