"""Cleans speech-to-text output before the agent reads it.

Found by the live probe (docs/probes/voice-probe.json):
  * recognisers misspell the catalogue's invented brand names ("Pachevo", "Pterchevo", "Urbanix")
  * Hindi recognisers return Devanagari ("मुझे काला अर्बनिक्स जैकेट, एम साइज़, साढ़े तीन हज़ार तक")

So each word is transliterated if it is a common shopping word in Devanagari, and a word that
sounds close to a catalogue brand is replaced by that brand. Words snapped this way are reported,
so the demo can show what was changed.
"""
import difflib
import re
from functools import lru_cache

from ..agent_bridge import catalogue

DEVANAGARI = {
    # nouns
    "जैकेट": "jacket", "जूते": "shoes", "जूता": "shoes", "शर्ट": "shirt", "टीशर्ट": "tshirt",
    "टी-शर्ट": "tshirt", "जींस": "jeans", "कुर्ता": "kurta", "कुर्ती": "kurti", "हुडी": "hoodie",
    "ड्रेस": "dress", "टोपी": "cap", "कैप": "cap", "घड़ी": "watch", "बटुआ": "wallet", "वॉलेट": "wallet",
    "बैग": "bag", "बैकपैक": "backpack", "चप्पल": "chappal", "सैंडल": "sandals", "स्नीकर्स": "sneakers",
    "हेडफ़ोन": "headphones", "हेडफोन": "headphones", "ट्रैक": "track", "पैंट": "pants", "जॉगर्स": "joggers",
    # sizes
    "साइज़": "size", "साइज": "size", "नंबर": "number", "एम": "M", "एल": "L", "एस": "S", "एक्सएल": "XL",
    "एक्सएस": "XS", "डबल": "double", "स्मॉल": "small", "मीडियम": "medium", "लार्ज": "large",
    # colours (the agent also reads these directly)
    "काला": "kaala", "काली": "kaali", "लाल": "laal", "सफेद": "safed", "सफ़ेद": "safed", "नीला": "neela",
    "नीली": "neeli", "हरा": "hara", "पीला": "peela", "गुलाबी": "gulabi", "भूरा": "bhura", "नेवी": "navy",
    "ग्रे": "grey", "मरून": "maroon", "बेज": "beige", "ऑलिव": "olive",
    # numbers and budget words
    "एक": "ek", "दो": "do", "तीन": "teen", "चार": "chaar", "पांच": "paanch", "पाँच": "paanch", "छह": "chhe",
    "छः": "chhe", "सात": "saat", "आठ": "aath", "नौ": "nau", "दस": "das", "ग्यारह": "gyarah",
    "बारह": "barah", "पंद्रह": "pandrah", "सोलह": "solah", "सत्रह": "satrah", "बीस": "bees",
    "सौ": "sau", "साथे": "saadhe", "साठे": "saadhe", "साड़े": "saadhe", "हज़ार": "hazaar", "हजार": "hazaar", "साढ़े": "saadhe", "साढे": "saadhe", "डेढ़": "dedh",
    "ढाई": "dhai", "सवा": "sava", "पौने": "paune", "तक": "tak", "से": "se", "कम": "kam", "के": "ke",
    "अंदर": "andar", "नीचे": "neeche", "रुपये": "rupees", "रुपए": "rupees", "बजट": "budget",
    # function words that carry meaning for the agent
    "मुझे": "mujhe", "चाहिए": "chahiye", "मेरे": "mere", "लिए": "liye", "दिखाओ": "dikhao", "का": "ka",
    "की": "ki", "वाला": "wala", "और": "aur", "नहीं": "nahi", "मतलब": "matlab", "ब्रांड": "brand",
    "प्लीज़": "please", "प्लीज": "please", "में": "mein", "है": "hai", "क्या": "kya", "मिलेगा": "milega",
}
_DEV = re.compile(r"[ऀ-ॿ]")
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_EDGE = re.compile(r"^([\"'(]*)(.*?)([.,!?;:।\"')]*)$")


@lru_cache(maxsize=1)
def _brands() -> dict[str, str]:
    out = {}
    for p in catalogue().values():
        out[p["brand"].lower().replace(" ", "")] = p["brand"]
    return out


COMMON = set("""a about above also an and any are as at be been best black brand budget but buy by can
cheap cheaper colour color could do does for from get give go good has have hello help hey hi how i i'd i'm
if in is it it's just like looking make max me mean meant more my need no not nothing of off oh ok okay on
one only or other over please pls price rather really rupees same search see should show size small so some
something sorry than thank thanks that the them then there these this those to too under up upto very wait
want was we what when which with within without would yes you your actually change instead also maybe
below around about less least most much number numbers order other pair pairs piece pieces want wanted
office gym wedding gift brother sister father mother dad mom friend wife husband week today tomorrow
please flashy simple nice new latest""".split())


@lru_cache(maxsize=1)
def _known_words() -> set[str]:
    """Words the agent already understands or that are plain English: never snapped to a brand."""
    import agent as A
    words = set(COMMON)
    for p in catalogue().values():
        for field in ("category", "colour", "title", "description"):
            words.update(re.findall(r"[a-z]+", p[field].lower()))
    for const in (A.EN_UNITS, A.HI_UNITS, A.HI_FRACTION_UNITS, A.HI_MODIFIERS, A.MULTIPLIERS, A.CURRENCY_WORDS,
                  A.SAFE_WORDS, A.CLOSING_STARTS, A.FILLERS, A.MIN_CUES):
        words.update(w for w in const if isinstance(w, str))
    for seqs in (A.BUDGET_CUES, A.CORRECTION_MARKERS, A.BUDGET_POSTPOSITIONS):
        for seq in seqs:
            words.update(seq)
    for syns in list(A.CATEGORY_SYNONYMS.values()) + list(A.COLOUR_SYNONYMS.values()):
        for phrase in syns:
            words.update(phrase.split())
    for phrase in list(A.COLOUR_TIER_B) + list(A.CATEGORY_AMBIGUOUS_B):
        words.update(phrase.split())
    return words


def _sound_key(w: str) -> str:
    """A rough sounds-alike key: common spelling variants folded, vowels dropped."""
    w = w.lower()
    for a, b in (("ch", "c"), ("sh", "s"), ("ph", "f"), ("ck", "k"), ("x", "ks"), ("q", "k"), ("z", "s"),
                 ("w", "v"), ("y", "i"), ("g", "k")):
        w = w.replace(a, b)
    w = re.sub(r"(.)+", r"", w)
    return re.sub(r"[aeiou]", "", w)


def _translit_latin(word: str) -> str:
    """Rough Devanagari to Latin for names (अर्बनिक्स -> arbaniks), only to compare with brands."""
    table = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o",
             "औ": "au", "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
             "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh",
             "न": "n", "प": "p", "फ": "f", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l",
             "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ा": "a", "ि": "i", "ी": "ee", "ु": "u",
             "ू": "oo", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ं": "n", "ँ": "n", "्": "", "़": "",
             "ॉ": "o", "ृ": "ri", "ः": "h"}
    return "".join(table.get(ch, ch) for ch in word)


def snap_brand(token: str) -> str | None:
    """The catalogue brand a misheard word most likely stands for, if any."""
    w = token.lower()
    if _DEV.search(w):
        w = _translit_latin(w)
    w = re.sub(r"[^a-z]", "", w)
    if len(w) < 4 or w in _known_words():
        return None
    brands = _brands()
    if w in brands:
        return brands[w]
    best, score = None, 0.0
    for b in brands:
        r = difflib.SequenceMatcher(None, w, b).ratio()
        # sounds-alike: compare without vowels as well ("pterchevo" vs "pacevo")
        r2 = difflib.SequenceMatcher(None, _sound_key(w), _sound_key(b)).ratio()
        r = max(r, 0.9 * r2)
        if r > score:
            best, score = b, r
    return brands[best] if best and score >= 0.72 else None


def normalise_token(raw: str) -> tuple[str, str | None]:
    """(word for the agent, note of what changed or None)."""
    m = _EDGE.match(raw)
    lead, core, trail = (m.group(1), m.group(2), m.group(3)) if m else ("", raw, "")
    trail = trail.replace("।", ".")
    if not core:
        return raw, None
    if _DEV.search(core):
        core_d = core.translate(_DEV_DIGITS)
        if core_d in DEVANAGARI:
            return lead + DEVANAGARI[core_d] + trail, f"{core} -> {DEVANAGARI[core_d]}"
        b = snap_brand(core_d)
        if b:
            return lead + b + trail, f"{core} -> {b}"
        if not _DEV.search(core_d):
            return lead + core_d + trail, None
        return raw, None
    b = snap_brand(core)
    if b and b.lower() != core.lower():
        return lead + b + trail, f"{core} -> {b}"
    return raw, None


def normalise_text(text: str) -> tuple[list[str], list[str]]:
    words, notes = [], []
    for w in (text or "").split():
        nw, note = normalise_token(w)
        words.append(nw)
        if note:
            notes.append(note)
    return words, notes
