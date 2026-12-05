"""A second, independent 1,000-request evaluation over the organisers' catalogue.

It shares no phrasing and no code with tools/synth.py (the generator the agent was developed
against). Gold filters are kept only when exactly one catalogue product fits them, so every label
is checkable. The wording was written once, scored on the agent before any fix it motivated, and
that first score is recorded in docs/robust-eval.md.

    python tools/robust_eval.py                         # score agent.py
    python tools/robust_eval.py --agent other.py        # score another file on the same requests
    python tools/robust_eval.py --failures 5            # show misses and wrong commits
"""
import argparse
import importlib.util
import json
import random

from common import ROOT, Tools, kit_search, load_requests, replay, summarise

DATA = ROOT / "eval" / "robust1000.jsonl"
LATE_DATA = ROOT / "eval" / "late_corrections.jsonl"
SEED = 20261205
CAT = kit_search.load_catalogue()
SLOTS = ("category", "colour", "size", "brand")

NOUN = {"backpacks": ["backpack", "rucksack", "bagpack"], "caps": ["cap", "snapback"], "dresses": ["dress", "one piece"],
        "headphones": ["headphones", "earphones", "earbuds"], "hoodies": ["hoodie", "sweatshirt"], "jackets": ["jacket", "windcheater"],
        "jeans": ["jeans", "denims"], "kurtas": ["kurta", "kurtis"], "running shoes": ["running shoes", "runners", "running sneakers"],
        "sandals": ["sandals", "slippers", "chappals", "sliders"], "shirts": ["shirt", "casual shirt"], "sneakers": ["sneakers", "casual shoes"],
        "t-shirts": ["t-shirt", "tshirt", "tee"], "track pants": ["track pants", "joggers", "trackpants", "sweatpants"],
        "wallets": ["wallet", "card holder"], "watches": ["watch", "timepiece"]}
SIZE_WORD = {"XS": ["XS", "extra small", "x small"], "S": ["S", "small"], "M": ["M", "medium"], "L": ["L", "large"],
             "XL": ["XL", "extra large"], "XXL": ["XXL", "2XL", "double XL"]}
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
TENS = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
HINDI = {1: "ek", 2: "do", 3: "teen", 4: "chaar", 5: "paanch", 6: "chhe", 7: "saat", 8: "aath", 9: "nau", 10: "das"}

OPEN = ["", "I have been wanting", "can you pull", "I'd love", "what do you have in", "send me", "let me see", "I'm on the lookout for",
        "pick out", "my cousin asked for", "we need", "I was hoping for", "recommend", "add to my cart", "order me", "lemme get",
        "is there", "could I see"]
CLOSE = ["", "", "thank you so much", "if you would", "for a friend's birthday", "for the monsoon", "for my interview", "no rush",
         "whenever you can", "for the hostel", "as a present", "that is all", "for winter", "ideally today"]
BUDGET = ["under {m}", "below {m}", "within {m}", "up to {m}", "{m} max", "budget {m}", "not more than {m}", "no more than {m}",
          "no higher than {m}", "capped at {m}", "{m} or less", "{m} or below", "lower than {m}", "less than {m}",
          "maximum {m}", "at most {m}", "my budget is {m}", "not exceeding {m}", "spending {m} at most", "for under {m}"]
MARK = ["no wait,", "sorry,", "actually", "I mean", "scratch that,", "wait,", "or rather", "make that", "no,", "oops,",
        "correction,", "hmm no,", "let me change that,", "on second thought"]
LATE = ["oh and", "also", "and", "plus", "one more thing,", "and make sure it's", "by the way,"]
FILL = ["um", "uh", "hmm", "basically"]


def money(rng, n):
    forms = [str(n), "{:,}".format(n), "₹{}".format(n), "₹ {}".format(n), "Rs {}".format(n), "Rs. {:,}".format(n),
             "{} rupees".format(n), "INR {}".format(n), "{}/-".format(n), "{} bucks".format(n), say(n)]
    if n % 100 == 0 and n >= 1000:
        k = "{:g}".format(n / 1000)
        forms += [k + "k", k + "K", k + " thousand"]
        if n % 1000 == 500:
            forms.append(say(n // 1000) + " and a half thousand")
        if n % 1000 and n < 10000 and (n // 100) % 10:
            forms.append(say(n // 100) + " hundred")
        if n % 1000 == 0:
            forms.append(say(n // 1000) + " grand")
    return rng.choice(forms)


def say(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
    if n < 1000:
        return ONES[n // 100] + " hundred" + (" " + say(n % 100) if n % 100 else "")
    return say(n // 1000) + " thousand" + (" " + say(n % 1000) if n % 1000 else "")


def fits(f):
    return [p for p in CAT if all(f[k] is None or p[k] == f[k] for k in SLOTS)
            and (f["max_price"] is None or p["price"] <= f["max_price"])]


def sample(rng, need=()):
    while True:
        p = rng.choice(CAT)
        step = rng.choice([100, 500])
        f = {"category": p["category"], "colour": p["colour"], "size": p["size"] or None, "brand": p["brand"],
             "max_price": -(-p["price"] // step) * step + step * rng.choice([0, 1])}
        for k in ("brand", "max_price", "colour", "size"):
            if k not in need and rng.random() < 0.15:
                f[k] = None
        if any(f[k] is None for k in need):
            continue
        hit = fits(f)
        if len(hit) == 1:
            return f, hit[0]["product_id"]


def say_size(rng, cat, v):
    if v.isalpha():
        s = rng.choice(SIZE_WORD[v])
        return rng.choice(["size " + s, s + " size", "in " + s + " size", "in size " + s])
    if cat == "jeans":
        return rng.choice(["{} waist", "waist {}", "size {}"]).format(v)
    return rng.choice(["size {}", "UK {}", "{} UK", "size {} UK", "UK size {}", "size " + say(int(v))]).format(v)


def parts(rng, f):
    d = {"category": rng.choice(NOUN[f["category"]])}
    if f["colour"]:
        d["colour"] = f["colour"]
    if f["brand"]:
        d["brand"] = rng.choice(["{}", "by {}", "from {}", "{} brand", "made by {}"]).format(f["brand"])
    if f["size"]:
        d["size"] = say_size(rng, f["category"], f["size"])
    if f["max_price"]:
        d["max_price"] = rng.choice(BUDGET).format(m=money(rng, f["max_price"]))
    return d


def sentence(rng, d, skip=(), opener=True, closer=True):
    head = [d["colour"]] if "colour" in d and "colour" not in skip else []
    tail = [d[k] for k in ("brand", "size", "max_price") if k in d and k not in skip]
    rng.shuffle(tail)
    bits = ([rng.choice(OPEN)] if opener else []) + head + ([d["category"]] if "category" not in skip else []) + tail
    bits += [rng.choice(CLOSE)] if closer else []
    return " ".join(b + ("," if rng.random() < 0.12 else "") for b in bits if b)


def wrong_value(rng, f, k):
    if k == "colour":
        return rng.choice([c for c in ("black", "white", "blue", "red", "green", "grey", "navy", "brown") if c != f[k]])
    if k == "brand":
        return rng.choice(sorted({p["brand"] for p in CAT if p["category"] == f["category"] and p["brand"] != f[k]}))
    if k == "size":
        return say_size(rng, f["category"], rng.choice(sorted({p["size"] for p in CAT if p["category"] == f["category"]
                                                              and p["size"] != f[k]})))
    return rng.choice(BUDGET).format(m=money(rng, max(300, f[k] + rng.choice([-500, 500, 1000]))))


def plain(rng):
    f, t = sample(rng)
    return sentence(rng, parts(rng, f)), f, t


def correction(rng):
    f, t = sample(rng)
    d = parts(rng, f)
    k = rng.choice([k for k in ("colour", "size", "brand", "max_price") if k in d])
    bad, good = wrong_value(rng, f, k), (f["brand"] if k == "brand" else d[k])
    if rng.random() < 0.5:
        d2 = dict(d)
        d2[k] = "{} {} {}".format(bad, rng.choice(MARK), good)
        return sentence(rng, d2), f, t
    d2 = dict(d)
    d2[k] = bad
    return sentence(rng, d2, closer=False) + ", {} {}".format(rng.choice(MARK), good), f, t


def late_constraint(rng):
    f, t = sample(rng)
    d = parts(rng, f)
    k = rng.choice([k for k in ("colour", "size", "brand", "max_price") if k in d])
    v = "in " + d[k] if k == "colour" else d[k]
    return sentence(rng, d, skip=(k,)) + ", {} {}".format(rng.choice(LATE), v), f, t


def code_mixed(rng):
    f, t = sample(rng)
    colour = f["colour"]
    if colour:
        colour = rng.choice([colour, {"black": "kaala", "red": "laal", "blue": "neela", "white": "safed",
                                      "yellow": "peela", "green": "hara", "pink": "gulabi", "brown": "bhura"}.get(colour, colour)])
    price = None
    if f["max_price"]:
        n = f["max_price"]
        h, r = divmod(n, 1000)
        forms = [str(n), "{} rupaye".format(n)]
        if not r and h in HINDI:
            forms += [HINDI[h] + " hazaar"] * 3
        if r == 500 and 3 <= h <= 10:
            forms += ["saadhe " + HINDI[h] + " hazaar"] * 3
        if r == 500 and h in (1, 2):
            forms += [["dedh", "dhai"][h - 1] + " hazaar"] * 3
        price = rng.choice(forms) + rng.choice([" tak", " ke andar", " se kam", " ke neeche"])
    size = None
    if f["size"]:
        v = f["size"]
        size = rng.choice(["size {}", "{} size"] + (["{} number"] if v.isdigit() else [])).format(v)
    brand = f["brand"] and f["brand"] + rng.choice(["", " ka", " ki", " wala"])
    mid = [x for x in (brand, colour, NOUN[f["category"]][0]) if x]
    tail = [x for x in (size, price) if x]
    rng.shuffle(tail)
    op = rng.choice(["mujhe", "mere liye", "bhaiya", "hume", "ek", "yaar mujhe", "didi mujhe"])
    cl = rng.choice(["chahiye", "dikhao", "dikha do", "milega kya", "chahiye tha", "de dijiye", "hai kya"])
    return " ".join([op] + mid + tail + [cl]), f, t


def speech(rng):
    """Speech-to-text style: lower case, no punctuation, fillers."""
    s, f, t = rng.choice([plain, late_constraint, correction])(rng)
    words = s.lower().replace(",", "").split()
    for _ in range(rng.randint(0, 2)):
        words.insert(rng.randrange(1, len(words)), rng.choice(["um", "uh"]))
    return " ".join(words), f, t


def distractor(rng):
    """An unrelated clause with numbers or look-alike words around a normal request."""
    s, f, t = plain(rng)
    x = rng.choice(["my lower back has been hurting", "I run a coffee shop", "I need it in 3 days", "my daughter is 9 years old",
                    "keep the top quality", "I already own a bag", "the shop closes at 8 pm", "I live on floor 7",
                    "I bought one 2 months ago", "we are 6 people", "nothing too loud", "the weather is nice"])
    return ("{}, {}".format(x, s) if rng.random() < 0.5 else "{}, {}".format(s, x)), f, t


def refusal(rng):
    f, t = sample(rng, need=("colour",))
    other = rng.choice([c for c in ("black", "white", "blue", "red", "green") if c != f["colour"]])
    s = sentence(rng, parts(rng, f), closer=False)
    return s + ", " + rng.choice(["not " + other, "not in " + other, "no {} please".format(other), "I don't want " + other,
                                  "anything but " + other + " is fine as long as it is " + f["colour"], other + " nahi chahiye"]), f, t


def price_range(rng):
    f, t = sample(rng, need=("max_price",))
    d = parts(rng, f)
    hi = f["max_price"]
    lo = max(100, hi // 2 // 100 * 100)
    d["max_price"] = rng.choice(["between {} and {}", "from {} to {}", "{} to {}", "more than {} but under {}",
                                 "{}-{}", "at least {} and at most {}"]).format(lo, hi)
    return sentence(rng, d), f, t


def after_closing(rng):
    """A correction after the request already sounded finished. dev.jsonl has none."""
    f, t = sample(rng)
    d = parts(rng, f)
    k = rng.choice([k for k in ("colour", "size") if k in d] or ["category"])
    d2 = dict(d)
    d2[k] = rng.choice(NOUN["caps"]) if k == "category" else wrong_value(rng, f, k)
    return (sentence(rng, d2, closer=False) + " " + rng.choice(["please", "thank you", "if you would"]) +
            ". {} {}".format(rng.choice(MARK), d[k])), f, t


KINDS = [(plain, 300, "core"), (correction, 140, "core"), (late_constraint, 130, "core"), (code_mixed, 100, "core"),
         (speech, 100, "edge"), (distractor, 80, "edge"), (refusal, 60, "edge"), (price_range, 60, "edge"),
         (after_closing, 30, "trap")]


# Correction words for the late bank. The ones the agent already knows are tagged "seen_marker";
# the rest are words no list in agent.py contains.
LATE_MARKERS = ["sorry,", "no wait,", "actually", "I mean", "scratch that,", "oops,", "hang on,", "come to think of it,",
                "ugh,", "nah,", "rewind,", "strike that,", "my error,", "wrong one,", "pardon me,", "erm,", "eh,",
                "you know what,", "flip that,", "cancel that,", "uff,", "hmm, on reflection,", "not quite,", "redo,"]
CLOSINGS = ["please", "thank you", "for my brother", "if you have it", "that's all", "chahiye", "for the wedding",
            "thanks a lot", "for office use", "if possible"]


def late_build(seed=SEED + 1):
    """1,000 requests where the shopper corrects after the request sounded finished, or corrects a
    second time. These are the structures where an early commit is most at risk."""
    import agent as A
    known = {tuple(m) for m in A.CORRECTION_MARKERS}
    rng = random.Random(seed)
    rows = []

    def seen(mark):
        w = tuple(x.strip(",").lower() for x in mark.split())
        return any(w[:len(k)] == k for k in known)

    def emit(text, f, t, kind, mark):
        text = " ".join(text.split())
        tags = ["late_bank", kind, "seen_marker" if seen(mark) else "unseen_marker"]
        rows.append({"id": "l-{:04d}".format(len(rows) + 1), "text": text, "words": text.split(), "filters": f,
                     "target": t, "tags": tags})

    plan = [("after_closing", 450), ("second_correction", 300), ("after_closing_no_stop", 250)]
    for kind, count in plan:
        for _ in range(count):
            f, t = sample(rng)
            d = parts(rng, f)
            k = rng.choice([k for k in ("colour", "size", "brand", "max_price") if k in d])
            good = f["brand"] if k == "brand" else d[k]
            mark = rng.choice(LATE_MARKERS)
            close = rng.choice(CLOSINGS)
            d2 = dict(d)
            if kind == "second_correction":
                d2[k] = "{} {} {}".format(wrong_value(rng, f, k), rng.choice(MARK), wrong_value(rng, f, k))
            else:
                d2[k] = wrong_value(rng, f, k)
            stop = "." if kind != "after_closing_no_stop" else ","
            text = sentence(rng, d2, closer=False) + " " + close + stop + " " + mark + " " + good
            emit(text, f, t, kind, mark)
    with open(LATE_DATA, "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return rows


def build():
    rng = random.Random(SEED)
    rows = []
    for fn, count, group in KINDS:
        for _ in range(count):
            text, f, t = fn(rng)
            text = " ".join(text.split())
            tags = [group, fn.__name__] + ([fn.__name__] if fn in (correction, late_constraint, code_mixed) else [])
            rows.append({"id": "r-{:04d}".format(len(rows) + 1), "text": text, "words": text.split(), "filters": f,
                         "target": t, "tags": sorted(set(tags))})
    DATA.parent.mkdir(exist_ok=True)
    with open(DATA, "w", encoding="utf-8", newline="\n") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return rows


def score(agent_path, requests, policy_cfg=None):
    spec = importlib.util.spec_from_file_location("scored_agent", agent_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tools = Tools()
    params = {"policy_cfg": policy_cfg} if policy_cfg else {}
    return replay(module.Agent(tools, **params), tools, requests)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--agent", default=str(ROOT / "agent.py"))
    ap.add_argument("--build", action="store_true", help="regenerate eval/robust1000.jsonl")
    ap.add_argument("--failures", type=int, default=0, help="show this many problems per kind")
    ap.add_argument("--bank", choices=("main", "late"), default="main",
                    help="main: eval/robust1000.jsonl; late: eval/late_corrections.jsonl")
    ap.add_argument("--policy-cfg", help="JSON policy dict to score instead of the submitted rule")
    args = ap.parse_args()
    if args.bank == "late":
        if args.build or not LATE_DATA.exists():
            late_build()
        requests = load_requests(LATE_DATA)
        kinds = ["after_closing", "after_closing_no_stop", "second_correction", "seen_marker", "unseen_marker"]
    else:
        if args.build or not DATA.exists():
            build()
        requests = load_requests(DATA)
        kinds = [fn.__name__ for fn, _, _ in KINDS]
    results = score(args.agent, requests, json.loads(args.policy_cfg) if args.policy_cfg else None)
    names = ["all"] + (["core", "edge", "trap"] if args.bank == "main" else []) + kinds
    print("{:18}{:>6}{:>8}{:>10}{:>7}{:>11}".format("group", "n", "score", "accuracy", "wrong", "earliness"))
    for name in names:
        rows = [r for r in results if name == "all" or name in r["tags"]]
        s = summarise(rows)
        print("{:18}{:6}{:8.1f}{:10.1%}{:7}{:11.1%}".format(name, len(rows), s["score"], s["accuracy"], s["wrong_commits"], s["early_share"]))
    shown = {}
    for q, r in zip(requests, results):
        kind = next(k for k in kinds if k in q["tags"])
        if (not r["correct"] or r["wrong_commits"]) and shown.get(kind, 0) < args.failures:
            shown[kind] = shown.get(kind, 0) + 1
            print("{} [{}] correct={} commits={} {} | {}".format(q["id"], kind, r["correct"], r["commits"], q["text"], q["filters"]))


if __name__ == "__main__":
    main()
