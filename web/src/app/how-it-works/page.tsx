import { Card } from "@/components/ui";

export const metadata = { title: "How it works | Anticipatory shopping agent" };

const STEPS = [
  { n: "1", title: "Read", body: "Each new word is tokenised with its punctuation kept, because a comma or full stop tells the agent a phrase is finished. Rupee signs, 2k, 0.8k, 7,500 and 1,500/- become numbers." },
  { n: "2", title: "Parse", body: "The whole request so far is re-read on every word: longest-match phrases for category, colour and brand; a number grammar for English, Indian English and Hindi budgets (forty five hundred, saadhe teen hazaar, pandrah sau se kam); size cues (size 9, UK 10, 32 waist, das number, XL)." },
  { n: "3", title: "Track corrections", body: "Markers such as oops, sorry, I mean, make that, or rather, nahi and matlab open a correction window. The next value of the same slot replaces the old one. A value that changes with no marker is kept as unsure." },
  { n: "4", title: "Keep what could still change open", body: "A phrase that may still grow (two thousand…, running…, casual…) or a word that may start a correction leaves its slot open. An open or unknown slot counts as any value." },
  { n: "5", title: "Count the catalogue", body: "An offline table of attributes and prices (no product ids) counts the products consistent with every way the sentence could still finish. Unknown words keep this count high, which can delay a commit." },
  { n: "6", title: "Decide", body: "Confidence is one over that count, times one minus the measured chance that a correction is still coming. The agent commits when confidence is 100%: one product left, and a closing or late-constraint cue already heard or a correction already resolved." },
  { n: "7", title: "Search once", body: "At commit time one counted search with the settled filters returns the product id. Nothing else touches product ids, so every id the shopper sees comes from a search the harness counts." },
  { n: "8", title: "Check the full request", body: "finish() re-reads the complete request. If the committed product still matches every filter it is returned with no new search; otherwise one search on the full reading, relaxing the least certain filters first if nothing matches." },
];

export default function Page() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight">The agent commits only when the catalogue rules out every other product</h1>
        <p className="mt-1 max-w-[860px] text-[13px] text-muted">
          A wrong commit costs 1.0 points and the earliest possible commit earns at most 0.6, so at 0.15 earliness an early commit pays only when the risk of being wrong is below 8.3%. The agent treats every filter the shopper has not settled as any value and commits only when the catalogue leaves one product under every reading still possible.
        </p>
      </div>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {STEPS.map((s) => (
          <Card key={s.n}>
            <div className="flex items-center gap-2">
              <span className="num grid h-6 w-6 place-items-center rounded-full bg-brand-soft text-[12px] text-brand">{s.n}</span>
              <h2 className="text-[14px] font-semibold">{s.title}</h2>
            </div>
            <p className="mt-2 text-[13px] leading-relaxed text-muted">{s.body}</p>
          </Card>
        ))}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card eyebrow="Decision arithmetic" title="When is an early commit worth it?">
          <div className="space-y-2 text-[13px] leading-relaxed text-muted">
            <p>Per request the scorer gives <span className="num text-text">0.4 + 0.6 × earliness</span> for a right final answer, minus <span className="num text-text">1.0</span> per wrong commit and <span className="num text-text">0.02</span> per extra search.</p>
            <p>Committing now with chance <span className="num text-text">p</span> of being right gains <span className="num text-text">0.6 × e</span> when right and loses <span className="num text-text">1.0</span> when wrong, so it pays only when <span className="num text-text">(1 − p) &lt; 0.6e / (1 + 0.6e)</span>. With a typical <span className="num text-text">e</span> of 0.2 that is a risk below about 11%.</p>
            <p>Measured on dev, committing the moment one product is left carries a 26% chance of a later correction once every filter has been named, 6% while some are still unnamed, and 0% after a closing or late-constraint cue or a resolved correction. The submitted rule commits only in the last case: zero wrong commits was set as a hard requirement.</p>
          </div>
        </Card>
        <Card eyebrow="Voice" title="Speech arrives as words the agent has not seen yet">
          <div className="space-y-2 text-[13px] leading-relaxed text-muted">
            <p>ElevenLabs Scribe v2 Realtime streams partial transcripts as the shopper speaks; Gnani Vachana handles Hindi and Hinglish and returns finished segments. The browser&apos;s own recogniser works with no key.</p>
            <p>A stabiliser releases a word to the agent only after it has held its place across two partial transcripts, or when its segment is final, so the agent never commits on a word the recogniser later takes back. If a final transcript rewrites an earlier word, the agent is replayed from the corrected word list.</p>
          </div>
        </Card>
      </div>
    </div>
  );
}
