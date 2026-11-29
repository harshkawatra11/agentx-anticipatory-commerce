"use client";

import { formatValue } from "@/lib/trace";
import { SLOT_LABEL, type Trace } from "@/lib/types";

interface Ev {
  t: number;
  kind: "slot" | "correction" | "commit" | "search" | "zone";
  text: string;
}

export function buildEvents(trace: Trace, upto: number): Ev[] {
  const out: Ev[] = [];
  const seen = new Map<string, string>();
  let zone = false;
  for (const s of trace.steps.slice(0, upto)) {
    for (const m of s.mentions) {
      const key = `${m.slot}`;
      const v = String(m.value);
      if (!seen.has(key)) {
        seen.set(key, v);
        out.push({ t: s.t, kind: "slot", text: `${SLOT_LABEL[m.slot]} read as ${formatValue(m.slot, m.value)}${m.tier === "B" ? " (unsure)" : ""}` });
      }
    }
    for (const c of s.corrections) {
      const key = `c-${c.slot}-${c.old}-${c.new}`;
      if (!seen.has(key)) {
        seen.set(key, "1");
        seen.set(c.slot, String(c.new));
        out.push({
          t: s.t,
          kind: "correction",
          text: `${SLOT_LABEL[c.slot]} changed ${formatValue(c.slot, c.old)} to ${formatValue(c.slot, c.new)}${c.marker ? ` after “${c.marker}”` : " with no marker, held as unsure"}`,
        });
      }
    }
    if (!zone && s.p_correction_ahead === 0) {
      zone = true;
      out.push({ t: s.t, kind: "zone", text: "Past the point where shoppers correct themselves" });
    }
    if (s.action === "commit") out.push({ t: s.t, kind: "commit", text: `Committed ${s.commit} after one counted search` });
  }
  if (upto >= trace.steps.length) {
    for (const q of trace.search_log.filter((x) => x.phase === "finish")) {
      out.push({ t: trace.steps.length, kind: "search", text: `Search on the full request: ${q.hits} ${q.hits === 1 ? "hit" : "hits"}` });
    }
  }
  return out;
}

const DOT: Record<Ev["kind"], string> = {
  slot: "var(--brand)",
  correction: "var(--bad)",
  commit: "var(--commit)",
  search: "var(--info)",
  zone: "var(--ok)",
};

export function EventLog({ trace, upto }: { trace: Trace | null; upto: number }) {
  const evs = trace ? buildEvents(trace, upto) : [];
  return (
    <ol className="max-h-[260px] space-y-2 overflow-auto pr-1">
      {evs.length === 0 && <li className="text-[13px] text-faint">Decisions show up here.</li>}
      {evs.map((e, i) => (
        <li key={i} className="flex gap-2.5 text-[13px]">
          <span className="num w-7 shrink-0 text-right text-faint">{e.t}</span>
          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: DOT[e.kind] }} />
          <span className={e.kind === "commit" ? "font-medium text-commit" : "text-text"}>{e.text}</span>
        </li>
      ))}
    </ol>
  );
}
