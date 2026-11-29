import type { Filters, Slot, Trace, TraceStep } from "./types";
import { SLOTS } from "./types";

export type SlotState = "unknown" | "pending" | "settled" | "unsure" | "corrected";

/** What the filter panel shows for one slot at one step. */
export function slotState(step: TraceStep | undefined, slot: Slot): SlotState {
  if (!step) return "unknown";
  if (slot in (step.pending || {})) return "pending";
  const m = [...step.mentions].reverse().find((x) => x.slot === slot);
  if (!m) return step.filters[slot] != null ? "pending" : "unknown";
  if (step.corrections.some((c) => c.slot === slot && c.marker)) return "corrected";
  if (m.tier === "B" || step.corrections.some((c) => c.slot === slot && !c.marker)) return "unsure";
  return "settled";
}

/** Slot carried by each word index (0-based) at this step, for colouring the word tape. */
export function wordRoles(step: TraceStep | undefined, n: number): (Slot | "marker" | null)[] {
  const roles: (Slot | "marker" | null)[] = Array(n).fill(null);
  if (!step) return roles;
  for (const m of step.mentions) for (let i = m.start; i < m.end && i < n; i++) roles[i] = m.slot;
  for (const mk of step.markers) for (let i = mk.start; i < mk.end && i < n; i++) roles[i] = "marker";
  return roles;
}

/** Filters first named after the request sounded finished: after a late-constraint or closing
 *  cue ("also,", "oh, and", "and make sure it's") put the agent past the correction zone, with no
 *  correction involved. */
export function lateSlots(trace: Trace): Set<Slot> {
  const out = new Set<Slot>();
  const zone = trace.steps.find((s) => s.p_correction_ahead === 0 && s.markers.length === 0);
  if (!zone) return out;
  const last = trace.steps[trace.steps.length - 1];
  const firstAt = new Map<Slot, number>();
  for (const m of last.mentions) if (!firstAt.has(m.slot)) firstAt.set(m.slot, m.start + 1);
  for (const [slot, t] of firstAt) if (t > zone.t) out.add(slot);
  return out;
}

export function candidateSeries(trace: Trace) {
  return trace.steps.map((s) => ({
    t: s.t,
    word: s.word,
    count: Math.max(1, s.count),
    confidence: s.confidence,
    committed: s.action === "commit",
  }));
}

export function formatValue(slot: Slot, v: Filters[Slot]): string {
  if (v == null) return "";
  if (slot === "max_price") return `under ₹${Number(v).toLocaleString("en-IN")}`;
  return String(v);
}

export function rupees(n: number): string {
  return `₹${n.toLocaleString("en-IN")}`;
}

export function emptyFilters(): Filters {
  return Object.fromEntries(SLOTS.map((s) => [s, null])) as Filters;
}

export function earlyShare(trace: Trace): number {
  if (!trace.committed || !trace.words.length) return 0;
  return trace.committed.words_early / trace.words.length;
}
