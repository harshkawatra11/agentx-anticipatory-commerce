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

## Why the score stops near 44, not 50

| Rule | Dev score | Wrong commits on dev | Robust 1,000 | Wrong commits there |
|---|---:|---:|---:|---:|
| wait for the end (the floor) | 40.0 | 0 | | |
| **submitted (6 Dec)** | **43.9** | **0** | **42.3** | **11 (all traps)** |
| strict (`AGENTX_POLICY=strict`) | 41.3 | 0 | 41.4 | 0 |
| eager | 46.7 | 6 | 45.7 | 35 (17 on ordinary requests) |
| oracle (the ceiling) | 49.8 | 0 | | |

The ceiling commits at the exact word after which nothing changes, which needs knowing that no
correction is coming. Every point above 44 comes from committing before the shopper signals they
are done, and every rule found that does so makes wrong commits on ordinary requests. With a hard
rule of no wrong commits on dev, 43.9 to 44.0 is the best found; `strict` gives up 2.6 more points
to remove most of the risk on structures dev does not contain.

## 6 Dec 2026: the external stress suite

An outside review ran 10,000 more requests through the organisers' unchanged `evaluate.py`: 4,000
held-out phrasings (`held`), 2,450 mixed requests (`bank2`), 1,650 dev-like requests with one new
phrase each (`abl2`) and 19 edge-case batteries of 100. Its report listed the misses below; each was
fixed, pinned by a test in `tests/test_robust_eval.py`, and the whole suite rerun.

| Reported | Fix |
|---|---|
| The commit fired on a closing word ("for the", "if you") before the correction arrived | inside the zone the agent also waits on a word that ends a clause with a comma, and on a word that announces another filter ("though in", "ideally", "he prefers"); `strict` also waits one word past the cue and never commits on an article, preposition or possessive |
| "change it [COMMIT] to ...": "it" opened the zone | "it" after change, make, swap or switch is not a closing word; the first words of a longer marker ("change it", "let me") count as a pending marker |
| 14 regressions: an unfamiliar correction phrase ("forget that", "let me rephrase") let the old value win | a less certain value replaces a clear one when a correction-like word sits between them, or the old value followed "not"; new markers added |
| "uk11", "size10", "11UK", "XX-large", "XX-L", "x-large", "lrg" | read as sizes |
| "won't go over 800", "price cap 3500", "with a cap of 7500", "sub 700" | read as budgets; "cap" next to a price is not the caps category |
| "any brand but X", "X ke alawa" | the brand is excluded |
| "5500 to 6500", "1500-2500", "starting from 2000": a cheaper item below the floor | the lower end is kept as a floor for the final answer |
| "1000 se zyada nahi" read as a minimum | read as not more than 1000 |
| "jean jacket" read as jeans; "34 ki waist", "36 inch waist", "number 9" | jackets; sizes |
| "trainers" (sneakers in the suite's labels) | sneakers, uncertain tier |
| typos ("shrt", "oive", "medum", "lrge", "sall") | one-edit correction on the final reading only, so a typo can never cause an early commit |

| External suite | 5 Dec code: accuracy, wrong-commit requests, score | 6 Dec `best` | 6 Dec `strict` |
|---|---|---|---|
| held, 4,000 | 98.8%, 310, 34.6 (30 Nov code: 91.8%, 310, 31.4) | **99.9%, 259, 36.4** | 99.9%, 129, 38.0 |
| bank2, 2,450 | 98.2%, 155, 35.6 | **99.7%, 120, 37.6** | 99.8%, 87, 37.6 |
| abl2, 1,650 (dev-like) | 100%, 0, 43.5 | **100%, 0, 43.5** | 100%, 0, 41.1 |
| edge batteries, 1,900 | 89.5%, 80, 32.9 | **100%, 0, 41.0** | 100%, 0, 40.6 |

| Own banks | `best` | `strict` |
|---|---|---|
| dev (organisers' scorer) | 43.9, 0 wrong | 41.3, 0 wrong |
| robust 1,000 | 42.3, 100%, 11 wrong (all traps) | 41.4, 100%, 0 wrong |
| late corrections 1,000 | 20.7, 211 wrong | 35.3, 53 wrong |
| synthetic seen / unseen / adversarial, 5,000 each | 45.4 / 44.9 / 46.0, 100% accuracy, 0 wrong | |
| synthetic structures dev never has, 1,000 | 35.3, 89 wrong (164 on 5 Dec) | |

**Which rule is submitted.** Both make no wrong commit on dev, on the dev-like `abl2`, on the edge
batteries or on the three synthetic banks. They differ only on structures dev has none of: a
correction after the request sounded finished, or a second correction. `strict` removes about half
of that risk and costs 2.6 points of dev earliness. The hidden set is described as the same kinds of
requests as dev, so `best` stays the default and `strict` is one environment variable away.

## 5 Dec 2026 (evening): the 600-request retest

A retest of commit 14a40a8 on 600 requests, 220 of them in phrasing never shared, reported that the
fixes had targeted phrases more than patterns (unseen phrasing 97.3% to 96.4%), and that the new
typo correction rewrote ordinary words. Each finding was fixed by kind of mistake:

| Finding | Fix (by kind) |
|---|---|
| Typo correction turned "pure" into "purse", "catch" and "match" into "watch", "dresser" into "dresses", and once overruled a correct commit | a correction is only an insertion, deletion or adjacent swap with the same first letter, never a substitution; ordinary English words one keystroke from a product word are never touched; it never fills a slot already stated; if the corrected reading finds nothing, or the commit fits the uncorrected reading, the uncorrected reading wins |
| "small change, navy colour" overwrote the stated size | a bare size word ("small", "large") never replaces a stated size without a correction word first, and "small" before change, thing, issue or question is not a size |
| "running kicks", "shoes to run in" read as sneakers | a running word next to a shoe word is running shoes |
| "UK eigt", "runnig" missed | number words and "running" are typo targets |
| 44 extra searches, mostly after an empty search | the offline attribute table decides which filter to relax before any search, so an empty search is never run |
| Wrong commits on a value inside a late clause ("and also Pacevo [COMMIT] brand") | measured, not adopted: waiting one word after any value costs 0.87 on dev; after a value inside a late clause only, 0.46 on dev and 0.06 on the dev-like set, for held-out wrong-commit requests 258 to 225. Both are policy options (`zone_value`, `zone_value_late`) |

Two bugs that predate this round turned up in the full rerun and were fixed: "seventy five hundred
7 UK" was read as a 7,507 budget, and "pandrah sau one piece" took "one" into the price. With them,
the three synthetic banks (15,000 requests) reach 100% accuracy with no wrong commit for the first time.
A first version of the size rule also skipped "small budget 5000" and "size medium correction"; both
were caught by the synthetic and robust banks before release and are pinned by tests.

Final run of the external suite (second fresh battery seed included): held-out 99.9% with 259
wrong-commit requests, bank2 99.7% with 120, abl2 and both battery seeds 100% with none.

## 6 Dec 2026: gen4 retest

A fourth phrasing set (about 1,300 requests against 0376e2c) confirmed last round's fixes held on new
words and seeds (ordinary words near catalogue words 0 wrong answers, gen3 on a new seed 100%, edge
batteries 100%), and found one new kind of miss: hyphenated words ("jet-black", "large-sized",
"double XL-sized"), 20 of 30 gen4 misses. Fixed by kind: a hyphenated word the vocabulary does not
know is read as its parts; known ones ("t-shirt", "navy-blue", "XX-L"), price ranges and size pairs
stay whole. Also: when a weak category word ("shoe") sits next to a clear one ("runners"), the clear
one wins in either order. All other banks unchanged: dev 43.9 with 0 wrong commits, synthetic 15,000
at 100%, held-out 99.9%, batteries on a third fresh seed 100% with 0 wrong commits.

**Where the remaining earliness is.** Dev earliness is 6.5% against a 16.3% ceiling. The gap is the
152 dev requests whose product is pinned before any closing cue: committing there at the first
moment ("commit at one product left") scores 42.4 with 21 wrong commits, and committing only while
a filter is still unnamed (`eager`) scores 46.7 with 6. Both are measured in `tools/risk_table.py`
(6.4% and 25.9% later corrections). Under a hard rule of no wrong commit on dev, that pool stays
closed; it is the price of the rule, not a parser gap.

## Finals blind bank (14 Dec 2026), first run before any fix

600 requests from `tools/finals_eval.py` (seed 20261216), independent of `tools/synth.py` and `tools/robust_eval.py`.
A gold label is kept only when exactly one catalogue row fits it. `agent.py` is the code at 73e6a05, scored with the
organisers' `evaluate.py`. The baseline scores 22.2 at 56.3% accuracy; the best possible earliness is 14.4%.

```bash
python -X utf8 tools/finals_eval.py
cd kit && python -X utf8 evaluate.py --agent ../agent.py --data ../eval/finals_blind.jsonl --log ../outputs/finals_first_run.jsonl
```

| Policy | Score | Accuracy | Wrong commits | Of them, outside the traps | Earliness | Searches |
|---|---:|---:|---:|---:|---:|---:|
| best | 37.1 | 97.5% | 16 | 0 | 1.4% | 1.03 |
| strict | 37.7 | 97.5% | 12 | 0 | 1.2% | 1.02 |

| Tag | n | best accuracy | best wrong commits | best score | strict accuracy | strict wrong commits | strict score |
|---|---:|---:|---:|---:|---:|---:|---:|
| all | 600 | 97.5% | 16 | 37.1 | 97.5% | 12 | 37.7 |
| plain | 150 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| correction | 90 | 100.0% | 0 | 43.0 | 100.0% | 0 | 42.8 |
| unseen_marker | 93 | 98.9% | 9 | 30.0 | 98.9% | 8 | 31.1 |
| seen_marker | 79 | 98.7% | 9 | 31.4 | 98.7% | 5 | 36.2 |
| late_constraint | 60 | 100.0% | 0 | 42.8 | 100.0% | 0 | 42.1 |
| code_mixed | 60 | 100.0% | 0 | 40.3 | 100.0% | 0 | 40.3 |
| jury | 60 | 90.0% | 0 | 36.1 | 90.0% | 0 | 36.1 |
| typo | 60 | 90.0% | 0 | 36.1 | 90.0% | 0 | 36.1 |
| glued | 32 | 93.8% | 0 | 37.5 | 93.8% | 0 | 37.5 |
| hyphen | 18 | 100.0% | 0 | 40.2 | 100.0% | 0 | 40.2 |
| numbers | 60 | 100.0% | 0 | 40.3 | 100.0% | 0 | 40.0 |
| rupee_space | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| decimal_k | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| n_hundred | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| half_thousand | 6 | 100.0% | 0 | 42.8 | 100.0% | 0 | 40.0 |
| below_k | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| slash | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| around | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| range_to | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| range_dash | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| minimum | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| trap_after_closer | 20 | 100.0% | 2 | 29.8 | 100.0% | 0 | 40.0 |
| trap_double_correction | 20 | 100.0% | 3 | 24.7 | 100.0% | 1 | 34.9 |
| trap_late_correction | 20 | 100.0% | 11 | -14.6 | 100.0% | 11 | -14.8 |
| distractor | 30 | 90.0% | 0 | 36.3 | 90.0% | 0 | 36.1 |
| lookalike | 20 | 85.0% | 0 | 34.5 | 85.0% | 0 | 34.1 |
| refusal | 10 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| edge | 30 | 80.0% | 0 | 32.0 | 80.0% | 0 | 32.0 |
| brand_first | 30 | 80.0% | 0 | 32.0 | 80.0% | 0 | 32.0 |
| new_synonym | 30 | 80.0% | 0 | 32.0 | 80.0% | 0 | 32.0 |

The 15 wrong final answers outside the traps are listed in `outputs/finals_misses.md`.

## Finals gate, 15 Dec

Run on the `agent.py` that carries the finals-blind fixes (sha256 starts `462d839a25`). Every pass condition holds.

| Run | Pass condition | Result | Verdict |
|---|---|---|---|
| dev | score at least 43.9, accuracy 1.000, 0 wrong commits, no "BELOW BASELINE" | 43.9, 1.000, 0 wrong, earliness 6.5% of 16.3% | PASS |
| dev strict | at least 41.3, 0 wrong | 41.3, 1.000, 0 wrong | PASS |
| dev eager | recorded only | 46.7, 1.000, 6 wrong | recorded |
| finals blind 600, best | accuracy at least the first run (97.5%), 0 non-trap wrong commits | 99.7%, score 38.0, 16 wrong, all in traps | PASS |
| finals blind 600, strict | same | 99.7%, score 38.5, 12 wrong, all in traps | PASS |
| robust 1,000 | accuracy 100%, at most 11 wrong | 100%, 11 wrong (all traps), 42.3; strict 100%, 0 wrong, 41.4 | PASS |
| late corrections 1,000 | accuracy 100%, at most 211 wrong | 100%, 211 wrong, 20.7; strict 100%, 53 wrong, 35.3 | PASS |
| synthetic seen, unseen, adversarial (5,000 each) | 100% accuracy, 0 wrong | 100%, 0 wrong on all three; 45.4, 44.9, 46.0 | PASS |
| external held 4,000 | accuracy at least 99.9% | 99.9%, 259 wrong-commit requests, 36.4; strict 129, 38.0 | PASS |
| external mixed 2,450 | accuracy at least 99.7% | 99.7%, 120 wrong-commit requests, 37.6; strict 99.8%, 87, 37.6 | PASS |
| external dev-like 1,650 | accuracy 100% | 100%, 0 wrong, 43.5; strict 100%, 0 wrong, 41.1 | PASS |
| edge batteries, seed 13 (1,900) | 100%, 0 wrong | 100%, 0 wrong, 41.1; strict 100%, 0 wrong, 40.6 | PASS |
| agent tests | all pass, at least 420 | 420 passed | PASS |
| make_results, readme_tables, export_traces | run clean | ran clean, 900 traces | PASS |

Also run: backend tests 61 passed, web unit tests 24 passed, 6 browser tests listed (not rerun at this gate).

Two numbers moved and neither is a pass condition:

- **Time per word** reads 0.30 ms mean and 0.78 ms p95, against 0.18 and 0.51 before. The laptop was on battery for this run, and the committed `agent.py` (73e6a05) measured 0.26 to 0.31 ms on the same machine within the same hour, so the change comes from the machine. Rerun on mains power before quoting a latency.
- **Lexicon ablation** (3 seeds) reads 100.0%, 95.9% and 95.0% accuracy with 10%, 25% and 50% of synonyms removed, against 99.9%, 99.7% and 97.8%. The new words changed which synonyms each seed removes. Over 20 seeds the old and new code average 99.4% and 99.3%, 97.9% and 97.9%, 96.6% and 95.3%, with 0 wrong commits in every run.

### Finals blind after the fixes, by tag

These fixes were made after reading the first-run misses, so this bank is no longer blind. The first-run table above is the unseen result.

| Tag | n | best accuracy | best wrong commits | best score | strict accuracy | strict wrong commits | strict score |
|---|---:|---:|---:|---:|---:|---:|---:|
| all | 600 | 99.7% | 16 | 38.0 | 99.7% | 12 | 38.5 |
| plain | 150 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| correction | 90 | 100.0% | 0 | 43.0 | 100.0% | 0 | 42.8 |
| unseen_marker | 93 | 98.9% | 9 | 30.0 | 98.9% | 8 | 31.1 |
| seen_marker | 79 | 98.7% | 9 | 31.4 | 98.7% | 5 | 36.2 |
| late_constraint | 60 | 100.0% | 0 | 42.8 | 100.0% | 0 | 42.1 |
| code_mixed | 60 | 100.0% | 0 | 40.3 | 100.0% | 0 | 40.3 |
| jury | 60 | 96.7% | 0 | 38.7 | 96.7% | 0 | 38.7 |
| typo | 60 | 96.7% | 0 | 38.7 | 96.7% | 0 | 38.7 |
| glued | 32 | 96.9% | 0 | 38.8 | 96.9% | 0 | 38.8 |
| hyphen | 18 | 100.0% | 0 | 40.2 | 100.0% | 0 | 40.2 |
| numbers | 60 | 100.0% | 0 | 40.3 | 100.0% | 0 | 40.0 |
| rupee_space | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| decimal_k | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| n_hundred | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| half_thousand | 6 | 100.0% | 0 | 42.8 | 100.0% | 0 | 40.0 |
| below_k | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| slash | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| around | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| range_to | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| range_dash | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| minimum | 6 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| trap_after_closer | 20 | 100.0% | 2 | 29.8 | 100.0% | 0 | 40.0 |
| trap_double_correction | 20 | 100.0% | 3 | 24.7 | 100.0% | 1 | 34.9 |
| trap_late_correction | 20 | 100.0% | 11 | -14.6 | 100.0% | 11 | -14.8 |
| distractor | 30 | 100.0% | 0 | 40.3 | 100.0% | 0 | 40.1 |
| lookalike | 20 | 100.0% | 0 | 40.5 | 100.0% | 0 | 40.1 |
| refusal | 10 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| edge | 30 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| brand_first | 30 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
| new_synonym | 30 | 100.0% | 0 | 40.0 | 100.0% | 0 | 40.0 |
