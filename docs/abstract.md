An Anticipatory Shopping Agent That Commits Early and Never Wrongly

Harsh Kawatra (Team Leader, Team IdeaForge)
Delhi Technological University, New Delhi, India

Abstract: Shopping requests arrive one word at a time, and the scorer charges 1.0 for a wrong commit while paying at most 0.6 for the earliest right one. I built an agent that commits only once the catalogue rules out every other product and a correction is no longer likely. On the public dev set it scores 44.0 against the baseline's 20.0, with 100% accuracy and zero wrong commits in 300 requests.

Index Terms: anticipatory commerce, incremental intent prediction, commit certificate, correction risk, Hinglish, voice commerce

1. Problem chosen
I chose Challenge 1, Anticipatory Commerce [1]. The hard part is knowing when an early answer is safe.

2. Innovation
Certificate: after each word the agent re-reads the request and treats anything unsettled as any value: an unsaid filter, a number that may still grow ("two thousand…"), or a word that may open a correction. It counts products fitting every way the sentence could finish, so an unfamiliar word can delay a commit but never misdirect one.
Risk: shoppers often correct themselves after the product is pinned ("size 8 UK, sorry, size 7 UK"). Replaying dev showed that after a closing or late-constraint cue ("for my brother", "also,", "chahiye") or a resolved correction, no early commit turned wrong; once every filter was named, 26% did. Confidence is one over the products left times the chance no correction is coming, and the agent commits at full confidence.
Language: it reads Indian budgets ("forty five hundred", "saadhe teen hazaar"), Hinglish, and corrections marked by "oops", "make that", "nahi" or "matlab".

3. Build summary
The scored agent is one standard-library Python file run unchanged by the organisers' evaluate.py; every product id comes from a counted search and dev data is never read. A FastAPI service and Next.js demo replay requests word by word and accept typing or speech through ElevenLabs Scribe v2 Realtime [4], Gnani Vachana [5] or the browser; a spoken word reaches the agent only after the recogniser stops revising it. An internal error can never stop the scorer's run, and the repository has 496 automated tests.

4. Results
Accuracy is 100% (baseline 52.7%) at one search per request (baseline 1.53); corrections score 46.7 and late constraints 46.1. Across 15,000 synthetic requests, including 5,000 adversarial ones (budget ranges, minimum prices, negations, unseen correction words), wrong commits stay at zero and accuracy is 99.9%; deleting half the synonyms lowers accuracy but adds no wrong commit. Live voice tests in English and Hinglish on both recognisers recovered all five filters.

5. Impact
McKinsey expects AI agents to mediate $3 to $5 trillion of global retail by 2030 [2], yet conversational commerce in India is rarely used end to end [3]. An assistant that shows the right product while the shopper is still speaking, in the English and Hindi they mix, gives shoppers less reason to fall back to search boxes.

6. Cost estimate
The scored path calls no model or network: 0.22 ms per word, under ₹60 per million text requests on Cloud Run prices [6], and a third fewer store searches. Voice costs about ₹0.03 per five-second request at ElevenLabs' listed rate [7].

References
[1] Techfest IIT Bombay, "AgentX: The Agentic Commerce Challenge," problem statement and starter kit, 2026.
[2] McKinsey & Company, "The agentic commerce opportunity: How AI agents are ushering in a new era for consumers and merchants," Oct. 2025.
[3] Bain & Company, "How India Shops Online 2026," 2026.
[4] ElevenLabs, "Realtime speech to text API reference (Scribe v2 Realtime)," accessed 29 Nov. 2026.
[5] Gnani.ai, "Vachana speech to text (Prisma) streaming API," accessed 29 Nov. 2026.
[6] Google Cloud, "Cloud Run pricing," accessed 29 Nov. 2026.
[7] ElevenLabs, "API pricing," accessed 29 Nov. 2026.
