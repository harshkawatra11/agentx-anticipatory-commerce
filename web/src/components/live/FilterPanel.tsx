"use client";

import { formatValue, lateSlots, slotState, type SlotState } from "@/lib/trace";
import { SLOTS, SLOT_LABEL, type Trace } from "@/lib/types";
import { Chip, type Tone } from "../ui";

const STATE: Record<SlotState, { label: string; tone: Tone; hint: string }> = {
  unknown: { label: "not said", tone: "neutral", hint: "Treated as any value, so it can only delay a commit." },
  pending: { label: "still forming", tone: "info", hint: "The phrase may still grow (“two thousand…”), so any value is still possible." },
  settled: { label: "settled", tone: "ok", hint: "Read with certainty; it narrows the catalogue." },
  unsure: { label: "unsure", tone: "warn", hint: "Read, but not certain enough to narrow the catalogue for a commit." },
  corrected: { label: "corrected", tone: "bad", hint: "The shopper changed it with a correction marker; the later value wins." },
};

export function FilterPanel({ trace, upto }: { trace: Trace | null; upto: number }) {
  const step = trace && upto > 0 ? trace.steps[upto - 1] : undefined;
  const late = trace && upto === trace.steps.length ? lateSlots(trace) : new Set();
  return (
    <ul className="divide-y divide-border">
      {SLOTS.map((slot) => {
        const st = slotState(step, slot);
        const v = step?.filters[slot] ?? null;
        const corr = step?.corrections.filter((c) => c.slot === slot) ?? [];
        return (
          <li key={slot} className="flex items-center gap-3 py-2.5">
            <span className="h-8 w-1 rounded-full" style={{ background: `var(--slot-${slot})` }} aria-hidden />
            <div className="min-w-0 flex-1">
              <div className="text-[11px] uppercase tracking-wide text-muted">{SLOT_LABEL[slot]}</div>
              <div className="num truncate text-[15px] font-medium">
                {corr.length > 0 && (
                  <span className="mr-1.5 text-faint line-through">{formatValue(slot, corr[corr.length - 1].old)}</span>
                )}
                {v != null ? formatValue(slot, v) : <span className="text-faint">any</span>}
              </div>
            </div>
            <div className="flex flex-col items-end gap-1">
              <Chip tone={STATE[st].tone} title={STATE[st].hint}>{STATE[st].label}</Chip>
              {late.has(slot) && <Chip tone="info" title="Named after the request sounded finished">late</Chip>}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
