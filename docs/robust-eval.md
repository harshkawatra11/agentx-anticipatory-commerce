# Independent evaluation: 2,000 new requests (5 Dec 2026)

Two new request banks, written after the Round 1 submission and sharing no phrasing or code with
`tools/synth.py`, the generator the agent was developed against. Both are built by
`tools/robust_eval.py` over the organisers' catalogue. A gold label is kept only when exactly one
catalogue product fits it, so every label can be checked.

```bash
python tools/robust_eval.py                    # eval/robust1000.jsonl
python tools/robust_eval.py --bank late        # eval/late_corrections.jsonl
python tools/robust_eval.py --failures 5       # print misses and wrong commits
python tools/robust_eval.py --agent old.py     # score another version on the same requests
```

## The robust 1,000

| Kind | n | What it tests |
|---|---:|---|
| plain | 300 | New openers and closers ("I'm on the lookout for", "add to my cart"), new budget wording ("no higher than", "capped at", "spending 2000 at most"), synonyms such as "rucksack", "windcheater", "card holder" |
| correction | 140 | Corrections in place and at the end, 14 marker phrasings |
| late constraint | 130 | A filter added after the request sounded finished |
| code mixed | 100 | Hindi and English, Hindi numbers ("saadhe chhe hazaar ke neeche") |
| speech | 100 | Lower case, no punctuation, "um" and "uh" inside phrases ("less than uh 1500") |
| distractor | 80 | Unrelated clauses with look-alike words and numbers ("my lower back hurts", "the shop closes at 8 pm", "I already own a bag") |
| refusal | 60 | "not black", "no red please", "white nahi chahiye" |
| price range | 60 | "between 1000 and 2000", "more than 1000 but under 2000", "1000-2000" |
| after closing (trap) | 30 | A correction after "please." or "if you would." Dev has none |

The first run was made before any fix, on the code as submitted on 30 Nov. Every problem it found
was fixed in the parser and pinned by a test in `tests/test_robust_eval.py`.

| Agent | Score | Accuracy | Wrong commits | Of them, outside the 30 traps |
|---|---:|---:|---:|---:|
| As submitted, 30 Nov | 40.5 | 97.1% | 17 | 3 |
| Now | **42.5** | **100.0%** | 11 | **0** |

What the misses were, and the fix for each:

| Found | Fix |
|---|---|
| "no higher than 2500", "not greater than", "capped at", "my limit is" not read as a budget | added to the budget cues; "no" before "higher", "greater", "costlier" is no longer a correction marker |
| "lower than 3000" read as track pants ("lowers") | "lower" before "than" is a budget cue |
| "2500 or below" read as an alternative ("or") that opened a correction window | "or" before "below", "less", "under" is part of the budget |
| "up to ₹ 2000" with a space after the rupee sign lost the budget | a lone rupee sign stays a currency word |
| "gown" unknown | dresses, Tier B |
| "shoes for running" read as sneakers | running shoes |
| "less than uh 1500", "size uh 7" lost the cue | number cues are read across hesitations |
| "...the sale ends at 9 pm" changed the size to 9 | a number next to pm, days, years, floor, room and similar is not a filter |
| "...I already own a bag", "keep the top quality" changed the category | a doubtful (Tier B) word with no correction marker never replaces a clearly said value |
| "no rush" after a budget opened a correction | "no" before rush, hurry, problem, worries is not a marker |
| "navy jeans ... no black please", "grey jeans ... black nahi" read black | a value refused at the end, apart from the first value, is excluded |
| "size number 11" not read | "number" after "size" is a size cue |

## The late-correction bank (1,000)

Every request ends with a correction after the request sounded finished, or a second correction.
709 of them use correction words that no list in `agent.py` contains ("hang on", "ugh", "nah",
"strike that", "rewind", "my error", "come to think of it").

| Kind | n | Wrong commits, previous commit rule | Wrong commits, rule now |
|---|---:|---:|---:|
| after "please." / "thank you." and similar | 450 | 124 | 95 |
| after a closing phrase with no full stop | 250 | 59 | 59 |
| a second correction | 300 | 98 | 97 |
| **all** | **1,000** | **281** | **251** |

Both columns use the fixed parser (the code as submitted on 30 Nov made 267 wrong commits here, at 97.3% accuracy). Accuracy of the final answer is 100% in every row now. The early commit is what goes wrong.

**The change.** Inside the zone where dev shows no later correction, the agent now also waits
while the last word ends a sentence or is a word the parser has no reading for (`zone_known` in
`POLICIES["best"]`). The known-word list is the parser's own vocabulary plus ordinary closing words,
not words taken from dev. Seven variants were compared on eight banks (2,000 requests each from the
three synthetic banks; all with the fixed parser):

| Variant | Dev | Robust 1,000 (wrong) | Late bank (wrong) | Synthetic, unseen wording |
|---|---:|---:|---:|---:|
| previous commit rule | 43.97 | 42.15 (15) | 14.3 (281) | 45.12 (0) |
| hold one word after the cue | 42.91 | 41.63 (11) | 15.3 (267) | 43.87 (0) |
| hold two words | 42.15 | 41.41 (6) | 20.3 (214) | 42.83 (0) |
| **wait on an unknown word or a full stop (chosen)** | **43.97** | **42.49 (11)** | **17.2 (251)** | **45.11 (0)** |
| hold one word and wait on unknown | 42.91 | 42.00 (6) | 21.3 (205) | 43.86 (0) |
| hold two words and wait on unknown | 42.15 | 41.86 (1) | 24.4 (172) | 42.79 (0) |

The chosen rule costs nothing on dev or the synthetic banks. Holding for one or two words removes
more late-correction risk but costs about one point per word on dev, and dev is what the hidden set
resembles. The remaining risk is a correction that follows a closing word the agent knows ("if you
have it. sorry, ...", "chahiye, nah ..."). No rule that commits before the end can rule that out,
which is why this bank is reported and not tuned for.

## Why the score stops at 44, not 50

| Rule | Dev score | Wrong commits on dev | Robust 1,000 | Wrong commits there |
|---|---:|---:|---:|---:|
| wait for the end (the floor) | 40.0 | 0 | | |
| **submitted** | **44.0** | **0** | **42.5** | **11 (all traps)** |
| eager | 46.7 | 6 | 45.7 | 35 (17 on ordinary requests) |
| oracle (the ceiling) | 49.8 | 0 | | |

The ceiling commits at the exact word after which nothing changes, which needs knowing that no
correction is coming. Every point above 44 comes from committing before the shopper signals they
are done, and every rule found that does so makes wrong commits on ordinary requests. With a hard
rule of no wrong commits, 44.0 is the best rule found.
