An Anticipatory Shopping Agent That Commits Only When the Catalogue Leaves One Product

Harsh Kawatra (Team Leader, Team IdeaForge)
Delhi Technological University, New Delhi, India

Abstract: A shopper asking for "black running shoes, size nine, under four thousand" has usually decided by the word "nine". My agent shows the product at that moment, but only once the catalogue rules out every alternative and a correction is unlikely. On the public dev set it scores 44.0, against 20.0 for the baseline, 40.0 for waiting until the end and 49.8 for a perfect oracle, with 100% accuracy and not one wrong commit.

Index Terms: anticipatory commerce, incremental intent prediction, commit certificate, correction risk, Hinglish, voice commerce

1. Problem chosen
I chose Challenge 1, Anticipatory Commerce [1]. A wrong commit costs 1.0 and the earliest commit earns at most 0.6, so a guess right nine times in ten still loses. The skill is knowing when to trust an early answer.

2. Innovation
Certificate: after every word the agent treats anything unsettled as any value, such as an unsaid filter, a half-spoken price or a word that may open a correction. It counts products fitting every way the sentence could end, so an unfamiliar word can delay a commit and never misdirect it.
Correction risk: shoppers often correct themselves after the product is pinned ("size 8 UK, sorry, size 7 UK"). On dev, after a closing or late-constraint phrase ("for my brother", "also,", "chahiye") or a resolved correction, none of 65 early commits turned wrong; once every filter had been named, 26% did. The agent commits only when one product is left and this measured risk is zero.
Indian speech: it reads budgets as people say them ("forty five hundred", "saadhe teen hazaar", "2000 to 3000"), treats "not less than 1000" as a minimum and "not black" as an exclusion, and follows corrections such as "oops", "nahi" and "matlab".

3. Build summary
The scored agent is one standard-library Python file, run unchanged by the organisers' scorer. Every product shown comes from a counted search, test data is never read, and no internal error can halt the run. A FastAPI service and Next.js demo replay requests word by word and take speech through ElevenLabs [4], Gnani [5] or the browser. 502 automated tests cover the repository.

4. Results
Accuracy is 100% (baseline 52.7%) at one search per request (baseline 1.53); corrections score 46.7 and late constraints 46.1. On 15,000 synthetic requests, 5,000 of them traps built from ranges, minimum prices, negations and unfamiliar correction words, the agent made no wrong commit at 99.9% accuracy. Of 40 rules that commit sooner, none gained without a wrong commit, so the cautious rule is submitted.

5. Impact
McKinsey expects AI agents to mediate $3 to $5 trillion of global retail by 2030 [2], yet conversational shopping in India is rarely used end to end [3]. Finding the product while the shopper is still talking, in mixed English and Hindi, spares them filters and search boxes.

6. Cost estimate
The scored path calls no model and no network: 0.22 ms per word, under ₹60 per million text requests at Cloud Run prices [6], and a third fewer store searches. Voice is the only paid part, about ₹0.03 per five-second request at ElevenLabs' listed rate [7].

References
[1] Techfest IIT Bombay, "AgentX: The Agentic Commerce Challenge," problem statement and starter kit, 2026.
[2] McKinsey & Company, "The agentic commerce opportunity: How AI agents are ushering in a new era for consumers and merchants," Oct. 2025.
[3] Bain & Company, "How India Shops Online 2026," 2026.
[4] ElevenLabs, "Realtime speech to text API reference (Scribe v2 Realtime)," accessed 29 Nov. 2026.
[5] Gnani.ai, "Vachana speech to text (Prisma) streaming API," accessed 29 Nov. 2026.
[6] Google Cloud, "Cloud Run pricing," accessed 29 Nov. 2026.
[7] ElevenLabs, "API pricing," accessed 29 Nov. 2026.
