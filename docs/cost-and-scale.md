# Cost, latency and scale

All figures are per request unless stated. Rupee figures use ₹88 to the US dollar (an assumption
for 29 Nov 2026; change it in one place and the conclusions do not move).

## Measured on this repository

| Quantity | Value | Source |
|---|---|---|
| Agent time per word | see `outputs/results.json` → `latency_ms_per_word` (mean and p95) | `tools/make_results.py`, one laptop core |
| Agent time per request | about 13 words × mean time per word | same |
| Searches per request | 1.00 (baseline 1.53) | `outputs/dev_summary.txt` |
| External services in the scored path | none | `agent.py` imports only the standard library |
| Transcript complete after end of speech | 0.5 s ElevenLabs, 0.8 s Gnani | `docs/probes/voice-probe.json` |
| Spoken request length | about 4.5 s | same |

## Text requests

The scored agent is a single-threaded Python function with no model call and no network call. On
Google Cloud Run's request-based pricing ($0.000024 per vCPU-second and $0.40 per million requests
beyond the free tier, [Cloud Run pricing](https://cloud.google.com/run/pricing)), a million
requests at about 10 ms of CPU each cost about 10,000 vCPU-seconds ($0.24) plus $0.40 of request
fees: **under $1, about ₹60, per million text requests**, before the monthly free tier. The
dominant cost of a real deployment is the store's own search, and the agent makes one search per
request where the baseline makes 1.53, about a third fewer.

## Voice requests

| Recogniser | Published price | Cost of a 5 s request | Per million requests |
|---|---|---|---|
| ElevenLabs Scribe v2 Realtime | $0.22 per audio hour on the [API pricing page](https://elevenlabs.io/pricing/api) (some snapshots show $0.39) | $0.0003, about ₹0.03 | about ₹27,000 (₹48,000 at $0.39) |
| Gnani Vachana | not published; enterprise pricing on request | not known | not known |
| Indian comparison: Sarvam speech to text | ₹30 per audio hour ([Sarvam pricing](https://docs.sarvam.ai/api/pricing)) | about ₹0.04 | about ₹42,000 |
| Browser Web Speech API | free to the store | 0 | 0 |

Speech is the only paid component, and it is optional: typed requests cost almost nothing.

## Scale

* **Catalogue size.** Counting consistent products is a scan of attribute tuples today (1,074 rows,
  well under a millisecond). For a million-product catalogue the same count comes from an inverted
  index of attribute values: one set intersection per word, independent of catalogue size in
  practice. The commit still needs exactly one store search.
* **Vocabulary.** Category, colour and brand words are built from the catalogue at start-up;
  synonyms are a table. A new brand needs no code change. A word the agent does not know leaves its
  slot open, which can delay a commit. With half the synonyms removed (3 seeds, dev set) there was no
  wrong commit and final accuracy fell to 95.0% (`outputs/results.json` → `lexicon_ablation`). Wrong
  commits do occur when a shopper corrects late: 211 on the 1,000-request late-correction bank, 53
  with `strict`.
* **Concurrency.** The agent holds per-request state only between `start()` and `finish()`; the
  backend keeps one instance per policy behind a lock, and Cloud Run scales instances horizontally.
* **Latency budget.** A spoken word lasts about 300 to 400 ms. The agent's decision takes well under
  a millisecond, so the shopper never waits on the agent; recognition time dominates.

## Impact framing

McKinsey estimates that AI agents could mediate up to about $1 trillion of US B2C retail and
$3 to $5 trillion globally by 2030
([The agentic commerce opportunity, Oct 2025](https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-agentic-commerce-opportunity-how-ai-agents-are-ushering-in-a-new-era-for-consumers-and-merchants)).
Bain describes conversational commerce in India as nascent and rarely used end to end today
([How India Shops Online 2026](https://www.bain.com/insights/how-india-shops-online-2026/)), while
Amazon, Flipkart and Myntra all run shopping assistants. An assistant that shows the right product
while the shopper is still speaking, with no wrong commit on the 300 dev requests, is the part of that experience
this repository addresses.
