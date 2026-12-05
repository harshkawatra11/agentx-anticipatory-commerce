# Build log

- 2026-11-30: crash shield around observe() and finish() (the kit's evaluate.py catches nothing).
- 2026-11-30: parser fixes: ranges take the upper end ("between 1000 and 2000", "2000 to 3000", "2-3k"); minimum phrases ("not less than", "above", "1000 and above", "se zyada") never set max_price; negated values ("not black", "anything but", "nahi chahiye") are excluded instead of set; Devanagari digits; "L/XL" kept unsure.
- 2026-11-30: dev.jsonl has 0 budget numbers without a cue word, so a cue-less number is now Tier B (helps the final answer, never certifies a commit).
- 2026-11-30: vocabulary for unseen wording (category, colour synonyms; 23 more correction markers such as "my mistake", "hold on", "galat", "rehne do").
- 2026-11-30: tools/safe_cues.py found no new closing cue worth adding: every dev candidate with 0 later corrections is already covered by SAFE_WORDS/SAFE_PAIRS, is a filter or marker word, or is an opener ("need", "dikhao").
- 2026-11-30: tools/sweep_policy.py (41 rules x 4 banks of up to 2,500): no rule outside the zone gained over 0.05 points with zero wrong commits everywhere (best eligible: hold 6, +0.002), so best = safe. Rules that score more (hold 2: dev 45.39) make wrong commits on every stress bank.
- 5 Dec 2026: independent evaluation (`tools/robust_eval.py`, `docs/robust-eval.md`). Robust 1,000, first run on the 30 Nov code: score 40.5, accuracy 97.1%, 17 wrong commits (3 outside the traps). Twelve parser gaps fixed with tests; now 42.5, 100.0%, 11 (0 outside the traps). Dev unchanged at 44.0.
- 5 Dec 2026: late-correction bank (1,000). Seven zone variants swept on eight banks. Chosen: inside the zone, wait while the last word ends a sentence or is unknown to the parser (`zone_known`). Same dev score; late-bank wrong commits 281 to 251. Holding one or two extra words removed more risk but cost about a point per word on dev, so it was not taken.
- 5 Dec 2026: abstract retitled ("Commits Only When the Catalogue Leaves One Product"), now quoting the 40.0 floor and 49.8 ceiling; 500 counted words.
