# Anticipatory shopping agent

**Techfest IIT Bombay 2026-27, AgentX: The Agentic Commerce Challenge. Challenge 1, Anticipatory Commerce.**
Harsh Kawatra, Delhi Technological University (Team IdeaForge, solo).

**Live demo:** https://agentx-anticipatory-commerce.vercel.app (agent and voice service on Cloud Run,
Mumbai: https://agentx-api-71548078115.asia-south1.run.app/health). The service scales to zero, so the
first request after a quiet spell can take a few seconds; replays fall back to stored traces meanwhile.
**Abstract:** [`docs/AgentX_Abstract_TeamIdeaForge.pdf`](docs/AgentX_Abstract_TeamIdeaForge.pdf).

A shopping request arrives one word at a time. After every word this agent predicts the shopper's
five filters (category, colour, size, budget, brand), works out how many catalogue products still
fit every way the sentence could finish, and shows the shopper a product as soon as exactly one is
left and a correction is no longer likely. When the request ends it checks that answer against the
full request.

The loop, in the order it runs:

1. **The shopper speaks or types.** Words reach the agent one at a time (`observe(word)`).
2. **The agent reads the filters** from everything said so far, including corrections ("black, no
   wait, white"), Indian number styles ("forty five hundred", "1.5k", "saadhe teen hazaar") and
   Hinglish.
3. **The catalogue certifies.** Anything not yet settled counts as any value. If one product fits
   every reading still possible, the product is pinned.
4. **The agent commits** once the request is past the point where shoppers correct themselves, with
   one counted search to fetch the product.
5. **The final check** (`finish()`) re-reads the whole request. The commit is kept with no new search
   if it still matches; otherwise one search on the full reading.

## Results

<!-- RESULTS START -->
| On the public dev set (300 requests) | This agent | Kit baseline |
|---|---|---|
| **Score** (organisers' formula) | **44.0** | 20.0 |
| Accuracy of the final answer | 100.0% | 52.7% |
| Wrong commits | **0** | 0 |
| Earliness (share of the request still to come at the commit) | 6.6% | 0.0% |
| Best possible earliness (oracle) | 16.3% | 16.3% |
| Searches per request | 1.00 | 1.53 |
| Agent time per word (evaluate.py) | 0.22 ms mean, 0.66 ms p95 | |

Score ceiling if every request were committed at its oracle word with one search: 49.8.

| By tag | n | Accuracy | Wrong commits | Earliness | Score | Baseline score |
|---|---|---|---|---|---|---|
| plain | 177 | 100.0% | 0 | 4.7% | 42.8 | 21.2 |
| correction | 55 | 100.0% | 0 | 11.1% | 46.7 | 17.8 |
| late constraint | 50 | 100.0% | 0 | 10.1% | 46.1 | 16.7 |
| code mixed | 25 | 100.0% | 0 | 5.1% | 43.1 | 18.6 |

| Commit policy | Score | Accuracy | Wrong commits | Earliness |
|---|---|---|---|---|
| best (submitted) | 44.0 | 100.0% | 0 | 6.6% |
| safe | 44.0 | 100.0% | 0 | 6.6% |
| eager (option) | 46.7 | 100.0% | 6 | 14.6% |
| commit at one product left | 42.4 | 100.0% | 21 | 15.8% |
| wait for the end | 40.0 | 100.0% | 0 | 0.0% |

| Synthetic stress (tools/synth.py) | n | Score | Accuracy | Wrong commits | Eager policy wrong commits |
|---|---|---|---|---|---|
| phrasing from dev | 5,000 | 45.8 | 99.98% | 0 | 80 |
| phrasing not in dev | 5,000 | 45.3 | 99.94% | 0 | 80 |
| adversarial wording (ranges, minimums, negation, new markers) | 5,000 | 46.3 | 100.00% | 0 | 236 |
| structures dev never has (second correction, correction after a closing cue) | 1,000 | 24.0 | 99.10% | 196 | 223 |

| Synonyms removed from the lexicon | Mean accuracy | Wrong commits (worst of 3 seeds) | Mean earliness |
|---|---|---|---|
| 0% | 100.0% | 0 | 6.6% |
| 10% | 99.7% | 0 | 6.0% |
| 25% | 98.7% | 0 | 5.4% |
| 50% | 97.9% | 0 | 4.4% |

| Correction risk when one product is left (dev, tools/risk_table.py) | Commits | Later made wrong | Risk |
|---|---|---|---|
| after a closing or late-constraint cue, or a resolved correction | 65 | 0 | 0.0% |
| some filters still unnamed | 94 | 6 | 6.4% |
| every filter already named | 58 | 15 | 25.9% |
<!-- RESULTS END -->

Every number above is produced by scripts in this repository: `kit/evaluate.py` (the organisers'
scorer, unmodified) writes `outputs/dev_results.jsonl` and `outputs/dev_summary.txt`;
`tools/make_results.py` writes `outputs/results.json`; `tools/readme_tables.py` writes these tables.

## Reproduce

Python 3.9 or later, standard library only, nothing to install for the agent.

```bash
cd kit && python evaluate.py --agent ../agent.py --log ../outputs/dev_results.jsonl   # official scorer
python -m unittest discover -s tests                                                   # 408 agent tests
python tools/make_results.py && python tools/readme_tables.py                         # every table above
```

The hidden run only needs `agent.py`: it is one self-contained file that reads `catalogue.csv`
through the kit's own `search.load_catalogue()`.

## How it decides to commit

The organisers' formula gives `0.4 + 0.6 × earliness` for a right final answer and subtracts `1.0`
for every wrong commit. Committing early with chance `p` of being right is worth it only when
`(1 − p) < 0.6e / (1 + 0.6e)`; with a typical `e` of 0.2 the risk has to stay below about 11%. A
guess that is right nine times in ten still loses points. So the agent commits only when the
catalogue itself rules out every other product.

* **Unknown means any value.** A slot the shopper has not settled, a phrase that may still grow
  ("two thousand…", "running…", "casual…"), or a word that may start a correction ("no", "wait",
  "I…") leaves that slot open. A word the agent does not know therefore delays a commit; it cannot
  point the agent at a wrong product.
* **Certificate.** An offline table of attributes and prices (no product ids) counts the products
  consistent with every reading still possible. The certificate holds when that count is one.
* **Correction risk.** Shoppers correct themselves in about one request in five, often after the
  product is already pinned ("size 8 UK, sorry, size 7 UK"). Replaying dev with a commit at the
  first moment one product is left shows when that is safe: after a closing or late-constraint
  cue ("for my brother", "if you have it", "also,", "oh, and", "and make sure it's", "chahiye") or
  after a correction has been resolved, no commit was ever made wrong (0 of 65); with every filter
  already named, 26% were (15 of 58). These measured rates are constants in `agent.py`.
* **Confidence.** `1 / consistent products × (1 − correction risk)`, reported after every word in
  the `filters`/`confidence` output the kit asks for. The agent commits when it reaches 1.0.
* **Unsure values never certify.** A value that changes with no correction marker, two slot words
  side by side that are not a known phrase ("navy blue" if it were unknown), or a word right before
  a slot word that starts a different phrase ("running" before "sneakers") keeps both readings
  open. Tier B synonyms (plausible but ambiguous words such as "pants" or "trainers") help the final
  answer but never a commit.

**Zero wrong commits is a hard rule.** `tools/sweep_policy.py` tried 40 rules that also commit
outside that zone (after the certificate has held for 2 to 6 words, with or without a pause after
punctuation, only while filters are unnamed or always) on dev, both wording banks and the
adversarial bank. None gained more than 0.002 points without a wrong commit somewhere, and every rule
that scores more makes wrong commits on unseen wording, so the submitted rule (`best`) is the safe
one (`outputs/policy_choice.json`). `AGENTX_POLICY=eager` stays available: it scores more on dev and
makes wrong commits on dev and on every stress bank. `AGENTX_MAX_SEARCHES` sets the limit on searches per request (the stretch goal
"a tunable limit on wasted searches"); the demo has a slider for it.

## How it reads Indian shoppers

| Said | Read as |
|---|---|
| forty five hundred, 4.5k, ₹4,500, rs 4500, 4500 rupees, 4,500/- | budget 4500 |
| saadhe teen hazaar, साढ़े 3,000 | 3500 |
| pandrah sau se kam, satrah sau ke andar, dhai hazaar tak | 1500, 1700, 2500 |
| size nine, 9 UK, UK 9, das number, 32 waist | sizes 9, 9, 9, 10, 32 |
| double XL, 2XL, extra large, M size | XXL, XXL, XL, M |
| kaala, laal, gulabi, bhura, safed, काला | black, red, pink, brown, white, black |
| runners, jogging shoes, slides, floaters, bag pack, denims, joggers, tee | the catalogue's categories |
| black oops, grey; M, I mean XS; Horavo, matlab Tikkra; navy, nahi, olive; XL my mistake L | the later value |
| between 1000 and 2000, 2000 to 3000, 2-3k, do se teen hazaar tak | budget 2000, 3000, 3000, 3000 |
| not less than 1000, 1000 and above, above 3000, 2000 se zyada | a minimum: never a maximum, only a tie-break |
| white, not black; anything but red; black nahi chahiye | black and red are excluded, never chosen |
| size ९, under २००० (Devanagari digits) | 9, 2000 |

## Rules of the kit, and how this code keeps them

* **No test data at run time.** `agent.py` never opens `dev.jsonl` or any test file.
  `tests/test_agent_contract.py` patches `open` and fails if it does.
* **Every search counted.** The only place a product id is produced is `tools.search(...)`, once
  when committing and once in `finish()` only when the commit cannot be confirmed.
  `test_every_id_comes_from_a_counted_search` checks that every id shown came out of a counted search.
* **Catalogue as a remote store.** At start-up the agent reads the catalogue once to build
  vocabularies and an attribute and price table for counting (the kit README allows this). It
  never uses that table to emit a product id.
* **Accuracy at least the baseline's**: 100% against 52.7% on dev.
* **The run never stops on an error.** The kit's `evaluate.py` catches no exceptions, so one error
  would end the whole hidden run. `observe()` and `finish()` contain any internal error, keep the
  last commit, and fall back to one search on the full request (`tests/test_crash_shield.py`).

## Robustness evidence

* **408 agent tests** (`tests/`, standard library `unittest`): 71 budget phrasings, 32 sizes,
  47 category and 22 colour phrasings, every brand in six forms, 34 correction requests checked
  twice (final value and no commit at the marker), 12 late constraints, interface and type
  contract, 10,000 random requests that must never crash, search accounting, no reading of test
  data, Python 3.9 syntax, standard library only, p95 latency under 2 ms per word, the dev set
  end to end, 1,200 fresh synthetic requests in three banks, the crash shield, and 63 edge cases
  found by probing and by hunting wrong commits over 20,000 adversarial requests (ranges, minimums,
  negation, Devanagari digits, size pairs, new markers, "saadhe" after a number), each
  checked for a wrong commit as well as for the final reading.
* **15,000 synthetic requests built like dev** over the real catalogue (`tools/synth.py`): 5,000 in
  dev's phrasing; 5,000 in phrasing that never occurs in dev (new openers and closers, synonyms
  outside the lexicon, typos such as "snekers", number styles such as "2 grand" and "INR 1500", markers
  such as "scratch that"); and 5,000 adversarial requests with traps aimed at wrong commits: budget
  ranges, minimum prices, negated values, Devanagari digits, hesitation fillers, unseen correction
  markers ("my mistake", "hold on", "galat") and corrections that arrive late. Zero wrong commits in
  all three.
* **1,000 requests with structures dev never has**: a second correction, or a correction after a
  closing or late-constraint cue. Dev has none of these (0 of 300), and no rule that commits before
  the end can be safe against them, so the bank is reported in the tables and not tuned for.
* **Vocabulary ablation**: with up to half of the synonyms deleted, accuracy and earliness fall and
  wrong commits stay at zero.

## Web demo and voice

`web/` (Next.js 16, React 19, Tailwind 4, recharts) and `backend/` (FastAPI) show the agent working:

* **Live agent**: replay any dev request word by word (filter by tag), type a request, or speak one.
  Words are coloured by the filter they fill; the filter panel shows each slot as not said, still
  forming, settled, unsure or corrected; a chart shows the consistent products falling word by word
  with the confidence line; the commit card shows the product, the word it was shown at, and the
  final check.
* **Benchmark**: every table above, read from `outputs/results.json`.
* **How it works**: the pipeline and the decision arithmetic.

Voice (stretch goal): ElevenLabs Scribe v2 Realtime (streams partial transcripts) and Gnani
Vachana Prisma (Hindi and Hinglish) through `/ws/voice`, plus the browser's own recogniser with no
key. A stabiliser releases a word only when it has held its place across two partial transcripts,
so the agent never commits on a word the recogniser later takes back. A live probe found that
recognisers misspell the invented brand names and answer Hindi in Devanagari; the normaliser that
fixes both is described with the probe results in [`docs/voice.md`](docs/voice.md).

Run it locally:

```bash
cd backend && pip install -r requirements.txt && python -m uvicorn app.main:app --port 8080
cd web && npm install && npm run dev        # http://localhost:3000
```

or `docker compose up --build`. The hosted backend is deployed with `PROJECT=<gcp project> bash
deploy/cloudrun.sh` (Cloud Build from `backend/Dockerfile`, keys from Secret Manager). Keys are optional (`backend/.env`, see `.env.example`); without
them typing, replay, the benchmark and browser speech all work. Replays fall back to stored traces
in `web/public/traces/` when the backend is asleep.

Tests: `cd backend && python -m pytest` (60 tests, 92% coverage), `cd web && npm test` (23 tests),
`cd web && npx playwright test` (5 browser tests against the running app).

## Cost and scale

The scored path calls no model and no network: well under a millisecond of CPU per word, about ₹60
per million text requests on Cloud Run's published prices, and one store search per request against
the baseline's 1.53. Voice is the only paid part, about ₹0.03 per 5-second request on ElevenLabs'
listed realtime rate. Details, sources and the scaling argument are in
[`docs/cost-and-scale.md`](docs/cost-and-scale.md).

## Brief to code

| Brief | Where | Evidence |
|---|---|---|
| Predict category, colour, size, budget, brand from the words so far | `Parser` in `agent.py` | filter accuracy 1.00 for every key in `outputs/dev_summary.txt` |
| Confidence score that decides commit now or wait | `Agent._confidence`, `_policy_allows` | `confidence` returned after every word |
| Early searches, checked against the full request before the answer is final | `Agent._certify`, `Agent.finish` | `final_check` in the demo; searches 1.00 per request |
| Mid-request corrections and late constraints | correction windows, last-value rule, safe cues | correction and late-constraint rows above; `tests/test_corrections.py` |
| Hindi-English code-mixed requests | Hindi numbers, colours, postpositions, `nahi`/`matlab` | code-mixed row above |
| Voice demo with any speech-to-text | `backend/app/voice/`, `web/src/lib/voice.ts` | `docs/voice.md`, `docs/probes/voice-probe.json` |
| Tunable limit on wasted searches | `AGENTX_MAX_SEARCHES`, `max_searches=` | `test_search_limit_is_respected`; demo slider |
| Accuracy not below the baseline, wrong commits near zero | | tables above |
| Code repository and outputs on the public dev set | this repository | `outputs/dev_results.jsonl`, `outputs/dev_summary.txt` |
| Round 1 abstract (max 500 words) | [`docs/AgentX_Abstract_TeamIdeaForge.pdf`](docs/AgentX_Abstract_TeamIdeaForge.pdf) | one page, 497 counted words |
| One-page architecture note | [`docs/architecture.md`](docs/architecture.md), [`docs/architecture.pdf`](docs/architecture.pdf) | |

## Limitations

* The correction-risk constants and the closing and late-constraint cues are measured on the public
  dev set. The hidden set comes from the same kinds of requests, and 15,000 synthetic requests in
  unseen and adversarial wording show zero wrong commits. A shopper who corrects themselves after
  saying "for my brother", or corrects twice, can still cause a wrong commit (the structure bank
  in the tables); dev has no such request.
* The submitted rule reaches about 40% of the oracle's earliness. The rest sits in requests where every
  filter is already named and nothing yet signals that the shopper is done, which is exactly where
  26% of early commits on dev turned wrong.
* Voice was tested with synthesised speech, not with recordings of shoppers in noisy rooms.

## Repository map

```
agent.py              the scored agent (one file, standard library only)
kit/                  the organisers' starter kit, unmodified, with checksums
tests/                408 agent tests
tools/                synth.py, risk_table.py, sweep_policy.py, safe_cues.py, make_results.py, readme_tables.py, export_traces.py
outputs/              dev_results.jsonl and dev_summary.txt (official scorer), results.json
backend/              FastAPI: /api/trace, /ws/voice, provider clients, stabiliser, 57 tests
web/                  Next.js demo: live agent, benchmark, how it works; 23 unit and 5 browser tests
docs/                 architecture note, voice, cost and scale, live voice probe
```

MIT licence for this code. The files in `kit/` belong to the organisers. All brands in the
catalogue are fictional.
