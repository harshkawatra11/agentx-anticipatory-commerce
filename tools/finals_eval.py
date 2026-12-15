"""A blind bank of 600 requests, written before the finals and scored on the untouched agent first.

Standalone (standard library only) and independent of the other generators: it reads the catalogue
and nothing else. A label is kept only when exactly one catalogue row fits the gold filters.
`earliest` follows the kit's definition: the word after which what has been said already pins the
target for good, with corrections resolved.

    python -X utf8 tools/finals_eval.py          # writes eval/finals_blind.jsonl
"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "eval" / "finals_blind.jsonl"
SEED = 20261216
SLOTS = ("category", "colour", "size", "brand")

with open(ROOT / "kit" / "catalogue.csv", newline="", encoding="utf-8") as _fh:
    CAT = list(csv.DictReader(_fh))
for _r in CAT:
    _r["price"] = int(_r["price"])

NOUN = {"backpacks": ["backpack", "rucksack"], "caps": ["cap"], "dresses": ["dress"], "headphones": ["headphones", "earbuds"],
        "hoodies": ["hoodie", "sweatshirt"], "jackets": ["jacket"], "jeans": ["jeans", "denims"], "kurtas": ["kurta"],
        "running shoes": ["running shoes", "runners"], "sandals": ["sandals", "slippers", "chappals"], "shirts": ["shirt"],
        "sneakers": ["sneakers", "casual shoes"], "t-shirts": ["t-shirt", "tshirt", "tee"], "track pants": ["track pants", "joggers"],
        "wallets": ["wallet"], "watches": ["watch"]}
# Words for the edge set that agent.py's CATEGORY_SYNONYMS does not list (checked against the file).
NEW_SYNONYMS = {"Audora": ("headphones", "neckband"), "Carrafel": ("backpacks", "knapsack"), "Horavo": ("watches", "time piece"),
                "Kesar Loom": ("kurtas", "kurtha"), "Kudova": ("sneakers", "plimsolls"), "Ledgerly": ("wallets", "bifold"),
                "Loomsy": ("dresses", "sundress"), "Mehrin": ("dresses", "maxi"), "Northweft": ("jackets", "windbreaker"),
                "Pacevo": ("caps", "hat"), "Packwise": ("backpacks", "knapsack"), "Sonquil": ("headphones", "earpods"),
                "Strydo": ("hoodies", "pullover"), "Tanaro": ("shirts", "button-up"), "Tikkra": ("watches", "time piece"),
                "Urbanyx": ("jackets", "parka"), "Wavlo": ("headphones", "neckband"), "Zentrail": ("jackets", "parka")}
EXTRA_SYNONYMS = [("sneakers", "sneaks"), ("caps", "hat"), ("jackets", "windbreaker"), ("dresses", "sundress"),
                  ("headphones", "earpods"), ("backpacks", "knapsack")]

OPEN = ["could you pull up", "I'd love to see", "show what you've got in", "looking to buy", "need to grab"]
CLOSE = ["cheers", "that's all from me", "go ahead", "done", "bas"]
BUDGET = ["under {}", "within {}", "max {}", "budget {}", "below {}", "not more than {}"]
# Half of these are the plan's list (most already known to the agent), half are not in any list.
MARK_LISTED = ["on second thought", "erm make that", "wait wait", "nope", "rather", "correction:", "my bad", "hmm no",
               "nahi yaar", "galti se bola", "not that one", "I misspoke"]
MARK_UNSEEN = ["I misspoke,", "backtracking,", "let me amend that,", "slip of the tongue,", "revise that to",
               "update:", "ulta bol diya,", "lemme redo that,"]
UNSEEN = set(MARK_UNSEEN) | {"I misspoke"}
LATE = ["oh and it should be", "one more thing,", "only if it's", "and ideally", "aur haan"]
AFTER_CLOSE = ["please.", "thank you.", "that's all.", "cheers.", "go ahead."]

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
HINDI = {1: "ek", 2: "do", 3: "teen", 4: "chaar", 5: "paanch", 6: "chhe", 7: "saat", 8: "aath", 9: "nau", 10: "das",
         11: "gyarah", 12: "barah", 13: "terah", 14: "chaudah", 15: "pandrah", 16: "solah", 17: "satrah", 18: "atharah",
         19: "unnis", 20: "bees", 25: "pachees", 30: "tees", 40: "chalis", 50: "pachaas"}
HI_COLOUR = {"black": "kaala", "white": "safed", "blue": "neela", "red": "laal", "green": "hara", "yellow": "peela",
             "brown": "bhura", "pink": "gulabi"}


def say(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
    if n < 1000:
        return ONES[n // 100] + " hundred" + (" " + say(n % 100) if n % 100 else "")
    return say(n // 1000) + " thousand" + (" " + say(n % 1000) if n % 1000 else "")


def fits(f):
    return [p for p in CAT if all(f.get(k) is None or p[k] == f[k] for k in SLOTS)
            and (f.get("max_price") is None or p["price"] <= f["max_price"])
            and (f.get("min_price") is None or p["price"] >= f["min_price"])]


def pin(f, p):
    hit = fits(f)
    return len(hit) == 1 and hit[0]["product_id"] == p["product_id"]


def sample(rng, need=(), drop=0.15, where=None):
    while True:
        p = rng.choice(CAT)
        if where and not where(p):
            continue
        step = rng.choice([100, 500])
        f = {"category": p["category"], "colour": p["colour"], "size": p["size"] or None, "brand": p["brand"],
             "max_price": -(-p["price"] // step) * step + step * rng.choice([0, 1])}
        for k in ("brand", "max_price", "colour", "size"):
            if k not in need and rng.random() < drop:
                f[k] = None
        if any(f[k] is None for k in need):
            continue
        if pin(f, p):
            return f, p


# A request is a list of segments (text, slot, value). The value counts from the segment's last word.
def seg(text, slot=None, value=None):
    return (text, slot, value)


def size_text(rng, cat, v):
    if v.isalpha():
        words = {"XS": ["XS", "extra small"], "S": ["S", "small"], "M": ["M", "medium"], "L": ["L", "large"],
                 "XL": ["XL", "extra large"], "XXL": ["XXL", "double XL"]}[v]
        w = rng.choice(words)
        return rng.choice(["size " + w, "in size " + w, w + " size"])
    if cat == "jeans":
        return rng.choice(["waist {}", "{} waist", "size {}"]).format(v)
    return rng.choice(["size {}", "UK {}", "size {} UK", "UK size {}", "size " + say(int(v))]).format(v)


def value_text(rng, f, k, v=None):
    v = f[k] if v is None else v
    if k == "colour":
        return rng.choice(["{}", "in {}"]).format(v)
    if k == "brand":
        return rng.choice(["{}", "by {}", "from {}"]).format(v)
    if k == "size":
        return size_text(rng, f["category"], v)
    return rng.choice(BUDGET).format(v)


def segments(rng, f, noun=None, skip=()):
    noun = noun or rng.choice(NOUN[f["category"]])
    head = [seg(noun, "category", f["category"])]
    if f["brand"] and "brand" not in skip and rng.random() < 0.6:
        head.insert(0, seg(f["brand"], "brand", f["brand"]))
    if f["colour"] and "colour" not in skip and rng.random() < 0.6:
        head.insert(0, seg(f["colour"], "colour", f["colour"]))
    placed = {s[1] for s in head}
    tail = [seg(value_text(rng, f, k), k, f[k]) for k in ("colour", "brand", "size", "max_price")
            if f[k] is not None and k not in placed and k not in skip]
    rng.shuffle(tail)
    if tail and rng.random() < 0.3:  # a filter may come before the product word
        return [tail[0]] + head + tail[1:]
    return head + tail


def framed(rng, body, opener=0.8, closer=0.6):
    out = [seg(rng.choice(OPEN))] if rng.random() < opener else []
    out += body
    out += [seg(rng.choice(CLOSE))] if rng.random() < closer else []
    return out


def wrong_value(rng, f, k):
    if k == "colour":
        return rng.choice([c for c in ("black", "white", "blue", "red", "green", "grey", "navy", "brown") if c != f[k]])
    if k == "brand":
        return rng.choice(sorted({p["brand"] for p in CAT if p["category"] == f["category"] and p["brand"] != f[k]}))
    if k == "size":
        return rng.choice(sorted({p["size"] for p in CAT if p["category"] == f["category"] and p["size"] != f[k]}))
    return max(300, f[k] + rng.choice([-500, 500, 1000]))


def marker(rng):
    m = rng.choice(MARK_UNSEEN if rng.random() < 0.5 else MARK_LISTED)
    return m, ["unseen_marker" if m in UNSEEN else "seen_marker"]


def bare(f, k, v=None):
    v = f[k] if v is None else v
    if k == "size":
        return "size {}".format(v)
    if k == "max_price":
        return "under {}".format(v)
    return str(v)


def slots_of(f, body):
    return [s[1] for s in body if s[1] in ("colour", "size", "brand", "max_price")]


# ---------------------------------------------------------------- kinds
def plain(rng):
    f, p = sample(rng)
    return framed(rng, segments(rng, f)), f, p, []


def correction(rng):
    while True:
        f, p = sample(rng)
        body = segments(rng, f)
        idx = [i for i, s in enumerate(body) if s[1] in ("colour", "size", "brand", "max_price")]
        if not idx:
            continue
        i = rng.choice(idx)
        text, k, good = body[i]
        bad = wrong_value(rng, f, k)
        bad_text = bare(f, k, bad) if k != "max_price" else rng.choice(BUDGET).format(bad)
        m, extra = marker(rng)
        # "black <noun>" keeps the noun last: correct after the noun, not between colour and noun
        if i + 1 < len(body) and body[i + 1][1] == "category":
            noun = body[i + 1]
            body = body[:i] + [seg(bad_text, k, bad), noun, seg(m), seg(text, k, good)] + body[i + 2:]
        else:
            body = body[:i] + [seg(bad_text, k, bad), seg(m), seg(text, k, good)] + body[i + 1:]
        return framed(rng, body), f, p, extra


def late_constraint(rng):
    while True:
        f, p = sample(rng)
        ks = [k for k in ("colour", "size", "brand", "max_price") if f[k] is not None]
        if ks:
            break
    k = rng.choice(ks)
    body = segments(rng, f, skip=(k,))
    lead = rng.choice(LATE)
    if k == "colour":
        late = f["colour"]
    elif k == "brand":
        late = "from " + f["brand"] if lead != "aur haan" else f["brand"] + " wala"
    elif k == "size":
        late = "size {}".format(f["size"])
    else:
        late = "under {}".format(f["max_price"])
    out = framed(rng, body, closer=0.4)
    return out + [seg(lead), seg(late, k, f[k])], f, p, []


def hi_price(rng, n):
    """Hindi number words for n where one exists, else digits."""
    h, r = divmod(n, 1000)
    if r == 500 and h == 1:
        return "dedh hazaar"
    if r == 500 and h == 2:
        return "dhai hazaar"
    if r == 500 and h in HINDI:
        return "saadhe " + HINDI[h] + " hazaar"
    if n % 100 == 0 and n < 2000 and n // 100 in HINDI and n % 1000:
        return HINDI[n // 100] + " sau"
    if not r and h in HINDI:
        return HINDI[h] + " hazaar"
    return str(n)


def code_mixed(rng):
    f, p = sample(rng)
    price = f["max_price"]
    if price and rng.random() < 0.5:  # prefer values that have a Hindi spelling
        for n in (1500, 2500, 3500, 4500, 5500):
            if n >= p["price"] and pin(dict(f, max_price=n), p):
                f["max_price"] = n
                break
    body = []
    if f["brand"]:
        body.append(seg(f["brand"] + rng.choice([" wala", " ka", ""]), "brand", f["brand"]))
    if f["colour"]:
        body.append(seg(HI_COLOUR.get(f["colour"], f["colour"]), "colour", f["colour"]))
    body.append(seg(NOUN[f["category"]][0], "category", f["category"]))
    tail = []
    if f["size"]:
        v = f["size"]
        tail.append(seg(rng.choice(["size {}", "{} size"] + (["{} number"] if v.isdigit() else [])).format(v), "size", v))
    if f["max_price"]:
        tail.append(seg(hi_price(rng, f["max_price"]) + rng.choice([" ke andar", " se zyada nahi", " tak"]),
                        "max_price", f["max_price"]))
    rng.shuffle(tail)
    op = rng.choice(["mujhe", "mere liye", "zara", "yaar mujhe", "humein"])
    return [seg(op)] + body + tail + [seg(rng.choice(["dikhao", "dikha do", "chahiye", "dikhaiye"]))], f, p, []


def typo(rng, w):
    i = rng.randrange(1, len(w) - 1)
    mode = rng.choice(["drop", "double", "swap"])
    if mode == "drop":
        return w[:i] + w[i + 1:]
    if mode == "double":
        return w[:i] + w[i] + w[i:]
    if w[i] == w[i + 1]:
        return w[:i] + w[i + 1:]
    return w[:i] + w[i + 1] + w[i] + w[i + 2:]


def jury(rng):
    """Lower case, no punctuation, typos one edit away, glued tokens, hyphenated adjectives."""
    segs, f, p, extra = (correction if rng.random() < 0.2 else plain)(rng)
    segs = [(t.lower().replace(",", "").replace(":", "").replace(".", ""), s, v) for t, s, v in segs]
    flags = set(extra)
    out = []
    for t, s, v in segs:
        if s == "colour" and t in ("blue", "black", "green", "navy") and rng.random() < 0.6:
            t = {"blue": "sky-blue", "black": "jet-black", "green": "olive-green", "navy": "navy-blue"}[t]
            if t == "olive-green":  # olive-green is olive, not green: leave green alone
                t = "green"
            else:
                flags.add("hyphen")
        if s == "size" and str(v).isalpha() and v in ("S", "M", "L") and rng.random() < 0.6:
            t = {"S": "small-sized", "M": "medium-sized", "L": "large-sized"}[v]
            flags.add("hyphen")
        if s == "size" and str(v).isdigit() and rng.random() < 0.6:
            t = rng.choice(["size{}", "uk{}"] if f["category"] != "jeans" else ["size{}", "waist{}"]).format(v)
            flags.add("glued")
        if s == "max_price" and rng.random() < 0.4:
            t = "under{}".format(v)
            flags.add("glued")
        out.append((t, s, v))
    spots = [(i, j) for i, (t, _, _) in enumerate(out) for j, w in enumerate(t.split()) if len(w) >= 4 and w.isalpha()]
    rng.shuffle(spots)
    for i, j in spots[:rng.choice([1, 1, 2])]:
        words = out[i][0].split()
        words[j] = typo(rng, words[j])
        out[i] = (" ".join(words), out[i][1], out[i][2])
        flags.add("typo")
    return out, f, p, sorted(flags)


NUMBER_FORMS = ["rupee_space", "decimal_k", "n_hundred", "half_thousand", "below_k", "slash", "around", "range_to",
                "range_dash", "minimum"]


def number_request(rng, form):
    while True:
        f, p = sample(rng)
        price = p["price"]
        lo = None
        if form == "rupee_space":
            n = -(-(price + 1) // 100) * 100 - 1
            text = rng.choice(["under ₹ {:,}", "₹ {:,} max", "within ₹ {:,}"]).format(n)
        elif form == "decimal_k":
            n = -(-price // 500) * 500
            text = rng.choice(["under {:g}k", "{:g}k max", "budget {:g}k"]).format(n / 1000)
        elif form == "n_hundred":
            n = -(-price // 100) * 100
            if not (1100 <= n <= 9900 and n % 1000):
                continue
            text = rng.choice(["under {} hundred", "max {} hundred"]).format(say(n // 100))
        elif form == "half_thousand":
            n = -(-(price - 500) // 1000) * 1000 + 500
            if n < 1500:
                continue
            text = rng.choice(["under {} and a half thousand", "within {} and a half thousand"]).format(say(n // 1000))
        elif form == "below_k":
            n = -(-price // 1000) * 1000
            text = "below {}k".format(n // 1000)
        elif form == "slash":
            n = -(-(price + 1) // 100) * 100 - 1
            text = "max {}/-".format(n)
        elif form == "around":
            n = -(-price // 500) * 500
            text = "budget is around {}".format(n)
        elif form in ("range_to", "range_dash"):
            n = -(-price // 500) * 500
            lo = max(100, price // 500 * 500 - 500 * rng.choice([0, 1]))
            if lo >= n:
                lo = n - 500
            if lo < 100:
                continue
            text = ("{} to {}" if form == "range_to" else "{}-{}").format(lo, n)
        else:
            n = None
            lo = price // 500 * 500
            if lo < 500:
                continue
            text = rng.choice(["above {}", "at least {}", "{} and above", "minimum {}"]).format(lo)
        f = dict(f, max_price=n)
        if lo is not None:
            f["min_price"] = lo
        if pin(f, p):
            break
    body = segments(rng, dict(f, max_price=None))
    at = next(i for i, s in enumerate(body) if s[1] == "category") + 1
    body.insert(rng.randrange(at, len(body) + 1), seg(text, "price", (f["max_price"], lo)))
    return framed(rng, body), f, p, [form]


def trap_after_closer(rng):
    f, p = sample(rng)
    body = segments(rng, f)
    ks = slots_of(f, body)
    if not ks:
        return trap_after_closer(rng)
    k = rng.choice(ks)
    bad = wrong_value(rng, f, k)
    body = [seg(value_text(rng, f, k, bad), k, bad) if s[1] == k else s for s in body]
    m, extra = marker(rng)
    out = framed(rng, body, closer=0) + [seg(rng.choice(AFTER_CLOSE)), seg(m), seg(bare(f, k), k, f[k])]
    return out, f, p, extra


def trap_double_correction(rng):
    f, p = sample(rng)
    body = segments(rng, f)
    ks = slots_of(f, body)
    if not ks:
        return trap_double_correction(rng)
    k = rng.choice(ks)
    bad1 = wrong_value(rng, f, k)
    bad2 = wrong_value(rng, f, k)
    body = [seg(value_text(rng, f, k, bad1), k, bad1) if s[1] == k else s for s in body]
    m1, e1 = marker(rng)
    m2, e2 = marker(rng)
    out = framed(rng, body, closer=0.3) + [seg(m1), seg(bare(f, k, bad2), k, bad2), seg(m2), seg(bare(f, k), k, f[k])]
    return out, f, p, sorted(set(e1 + e2))


def trap_late_correction(rng):
    f, p = sample(rng)
    ks = [k for k in ("colour", "size", "brand", "max_price") if f[k] is not None]
    if not ks:
        return trap_late_correction(rng)
    k = rng.choice(ks)
    bad = wrong_value(rng, f, k)
    body = segments(rng, f, skip=(k,))
    m, extra = marker(rng)
    out = framed(rng, body, closer=0.3) + [seg(rng.choice(LATE)), seg(bare(f, k, bad), k, bad), seg(m),
                                           seg(bare(f, k), k, f[k])]
    return out, f, p, extra


def distractor(rng, i):
    """Words that look like filters but are not."""
    while True:
        f, p = sample(rng)
        clause, ok = rng.choice([
            ("the party is at 9", True), ("my brother who wears size 9 recommended this", f["size"] not in (None, "9")),
            ("I own a black bag already", f["category"] != "backpacks"), ("it is black friday", True),
            ("the size of my room is small", f["size"] not in (None, "S")), ("we live on floor 10", True),
            ("my friend turns 30 next week", True), ("I ran 5 km today", True), ("my blue car is parked outside", True),
            ("I spent 500 on lunch", True)])
        if ok:
            break
    body = segments(rng, f)
    if rng.random() < 0.5:
        out = [seg(clause + ",")] + framed(rng, body)
    else:
        out = framed(rng, body, closer=0) + [seg(", " + clause)]
        out = out[:-2] + [(out[-2][0] + ",", out[-2][1], out[-2][2]), seg(clause)]
    return out, f, p, ["lookalike"]


def refusal(rng, i):
    f, p = sample(rng, need=("colour",))
    other = rng.choice([c for c in ("black", "white", "blue", "red", "green") if c != f["colour"]])
    tail = rng.choice(["not {}", "but not {}", "no {} please", "I don't want {}", "{} nahi chahiye", "avoid {}"]).format(other)
    out = framed(rng, segments(rng, f), closer=0)
    out[-1] = (out[-1][0] + ",", out[-1][1], out[-1][2])
    return out + [seg(tail)], f, p, ["refusal"]


def edge(rng, i):
    """Every brand at least once, brand first, category words the lexicon does not list."""
    brands = sorted(NEW_SYNONYMS)
    if i < len(brands):
        brand = brands[i]
        cat, noun = NEW_SYNONYMS[brand]
    else:
        cat, noun = EXTRA_SYNONYMS[(i - len(brands)) % len(EXTRA_SYNONYMS)]
        brand = rng.choice(sorted({p["brand"] for p in CAT if p["category"] == cat}))
    if brand == "Ledgerly":  # no Ledgerly row is unique under a ceiling alone, so this one uses a range
        f = {"category": cat, "colour": "black", "size": None, "brand": brand, "max_price": 2500, "min_price": 2000}
        p = fits(f)[0]
        assert pin(f, p)
    else:
        f, p = sample(rng, need=("brand",), where=lambda p: p["brand"] == brand and p["category"] == cat)
    body = [seg(brand, "brand", brand)]
    if f["colour"]:
        body.append(seg(f["colour"], "colour", f["colour"]))
    body.append(seg(noun, "category", cat))
    if "min_price" in f:
        body.append(seg("2000 to 2500", "price", (2500, 2000)))
    body += [seg(value_text(rng, f, k), k, f[k]) for k in ("size", "max_price")
             if f[k] is not None and not (k == "max_price" and "min_price" in f)]
    body += [seg(rng.choice(CLOSE))] if rng.random() < 0.5 else []
    return body, f, p, ["brand_first", "new_synonym"]


# ---------------------------------------------------------------- assembly
def earliest_of(annotated, p):
    """First word after which the said-so-far reading pins the target for good."""
    state, unique = {}, []
    for slot, value in annotated:
        if slot == "price":
            state["max_price"], state["min_price"] = value
        elif slot:
            state[slot] = value
        unique.append(pin(state, p))
    e = len(annotated)
    for t in range(len(annotated), 0, -1):
        if not unique[t - 1]:
            break
        e = t
    return e


def row(idx, built, tags):
    segs, f, p, extra = built
    words, annotated = [], []
    for text, slot, value in segs:
        ws = text.split()
        for j, w in enumerate(ws):
            words.append(w)
            annotated.append((slot, value) if j == len(ws) - 1 else (None, None))
    return {"id": "f-{:04d}".format(idx), "text": " ".join(words), "words": words, "filters": f,
            "target": p["product_id"], "earliest": earliest_of(annotated, p), "tags": tags + extra}


def build():
    rng = random.Random(SEED)
    plan = [("plain", 150, lambda i: plain(rng)),
            ("correction", 90, lambda i: correction(rng)),
            ("late_constraint", 60, lambda i: late_constraint(rng)),
            ("code_mixed", 60, lambda i: code_mixed(rng)),
            ("jury", 60, lambda i: jury(rng)),
            ("numbers", 60, lambda i: number_request(rng, NUMBER_FORMS[i % len(NUMBER_FORMS)])),
            ("trap_after_closer", 20, lambda i: trap_after_closer(rng)),
            ("trap_double_correction", 20, lambda i: trap_double_correction(rng)),
            ("trap_late_correction", 20, lambda i: trap_late_correction(rng)),
            ("distractor", 20, lambda i: distractor(rng, i)),
            ("distractor", 10, lambda i: refusal(rng, i)),
            ("edge", 30, lambda i: edge(rng, i))]
    rows, seen = [], set()
    for tag, count, make in plan:
        for i in range(count):
            while True:
                r = row(len(rows) + 1, make(i), [tag])
                if r["text"] not in seen:
                    break
            seen.add(r["text"])
            rows.append(r)
    DATA.parent.mkdir(exist_ok=True)
    with open(DATA, "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return rows


if __name__ == "__main__":
    print("wrote {} requests to {}".format(len(build()), DATA))
