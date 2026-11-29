# Architecture note: anticipatory shopping agent

AgentX Challenge 1, Techfest IIT Bombay 2026-27. Harsh Kawatra, Delhi Technological University.

**Thesis.** A wrong commit costs 1.0 and the earliest possible commit earns at most 0.6, so the agent
commits only when the catalogue itself rules out every other product. Anything the shopper has not
settled counts as any value; the agent commits when one product fits every way the request could
still finish and the request is past the point where shoppers correct themselves.

**Per word (`observe`), 0.22 ms on average.**

1. *Tokenise* with punctuation kept as phrase boundaries; ₹, rs, 2k, 0.8k, 7,500 and 1,500/- become numbers.
2. *Parse the whole request again*: longest-match lexicon (catalogue values, synonyms, Hindi colours and
   Devanagari), number grammar (English, Indian English "forty five hundred", Hindi "saadhe teen
   hazaar", "pandrah sau se kam"), size cues (size 9, UK 10, 32 waist, das number, XL).
3. *Resolve each slot*: a marked correction ("oops", "I mean", "make that", "nahi", "matlab") lets the
   later value win; a value changing with no marker, two slot words side by side, or a leftover word
   that starts another phrase keeps both readings open; Tier B words never certify.
4. *Keep the open end open*: a number or phrase that may still grow, or a word that may start a
   correction, widens its slot to any value.
5. *Count* products consistent with every reading still possible, from an offline attribute and price
   table built at start-up (no product ids).
6. *Confidence* = 1 / count × (1 − correction risk). Risk is measured on dev and stored as constants:
   0 of 65 early commits went wrong after a closing or late-constraint cue or a resolved correction,
   6 of 94 while filters were still unnamed, 15 of 58 once every filter was named.
7. *Commit* when confidence is 1.0: one counted `tools.search` with the settled filters returns the id.

**At the end (`finish`).** Re-read the full request with nothing left open. If the committed product
still matches every filter, return it with no new search; otherwise one search on the full reading,
dropping the least certain filters first if nothing matches. `max_searches` caps searches per request.

**Rules kept.** Standard library only, Python 3.9+, one file. Never opens dev or test data (tested by
patching `open`). Every id comes from a counted search (tested).

**Results on the public dev set (organisers' scorer).** Score 44.0 against the baseline's 20.0,
accuracy 100% (baseline 52.7%), zero wrong commits in 300 requests, 1.00 search per request
(baseline 1.53), corrections 46.7 and late constraints 46.1. On 15,000 synthetic requests (dev
wording, unseen wording, and adversarial traps: ranges, minimum prices, negations, Devanagari digits,
unseen correction words) zero wrong commits and 99.9% accuracy. Deleting half the synonyms lowers
accuracy to about 98% and keeps wrong commits at zero. Zero wrong commits is a hard rule: a sweep of
40 rules that commit earlier found none that gains without a wrong commit somewhere.

**Never stops the run.** The kit's `evaluate.py` catches no exceptions, so `observe()` and `finish()`
contain any internal error, keep the last commit and fall back to one search.

**Around the agent.** FastAPI backend: `/api/trace` replays the agent word by word for the demo;
`/ws/voice` relays 16 kHz audio to ElevenLabs Scribe v2 Realtime or Gnani Vachana, normalises
Devanagari and misheard brand names, and releases a word to the agent only once it is stable.
Next.js demo: live replay, typing and voice, benchmark and pipeline pages. Tests: 408 agent, 60
backend, 23 frontend, 5 browser end to end; CI on Python 3.9 and 3.12.
