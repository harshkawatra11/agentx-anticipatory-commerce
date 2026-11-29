"use client";

import clsx from "clsx";
import { motion } from "framer-motion";
import { wordRoles } from "@/lib/trace";
import type { Trace } from "@/lib/types";

const ROLE_STYLE: Record<string, string> = {
  category: "border-[var(--slot-category)] text-[var(--slot-category)]",
  colour: "border-[var(--slot-colour)] text-[var(--slot-colour)]",
  size: "border-[var(--slot-size)] text-[var(--slot-size)]",
  brand: "border-[var(--slot-brand)] text-[var(--slot-brand)]",
  max_price: "border-[var(--slot-max_price)] text-[var(--slot-max_price)]",
  marker: "border-[var(--slot-marker)] text-[var(--slot-marker)] line-through decoration-2",
};

export function WordTape({ trace, upto, partial = [] }: { trace: Trace | null; upto: number; partial?: string[] }) {
  const words = trace ? trace.words.slice(0, upto) : [];
  const step = trace && upto > 0 ? trace.steps[upto - 1] : undefined;
  const roles = wordRoles(step, words.length);
  const commitAt = trace?.committed?.at ?? null;
  const total = trace?.words.length ?? 0;
  return (
    <div className="min-h-[92px] rounded-[12px] border border-border bg-bg-elevated p-3" aria-live="polite">
      <div className="flex flex-wrap items-end gap-x-1.5 gap-y-5 pt-3">
        {words.length === 0 && partial.length === 0 && (
          <span className="text-[13px] text-faint">Words appear here one at a time, coloured by the filter they fill.</span>
        )}
        {words.map((w, i) => (
          <motion.span
            key={`${i}-${w}`}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
            className="relative"
          >
            {commitAt === i + 1 && (
              <span className="absolute -top-4 left-0 whitespace-nowrap text-[10px] font-semibold uppercase tracking-wide text-commit">
                committed
              </span>
            )}
            <span
              className={clsx(
                "inline-block rounded-[6px] border-b-2 px-1 py-0.5 text-[16px] leading-tight",
                roles[i] ? ROLE_STYLE[roles[i] as string] : "border-transparent text-muted",
                commitAt !== null && i + 1 > commitAt && "opacity-60",
                commitAt === i + 1 && "bg-commit-soft",
              )}
            >
              {w}
            </span>
          </motion.span>
        ))}
        {partial.map((w, i) => (
          <span key={`p-${i}`} className="inline-block px-1 py-0.5 text-[16px] italic text-faint">
            {w}
          </span>
        ))}
      </div>
      {total > 0 && (
        <div className="mt-3 flex items-center gap-2 text-[11px] text-faint">
          <span className="num">word {Math.min(upto, total)} of {total}</span>
          {commitAt !== null && upto >= commitAt && (
            <span className="num text-commit">
              committed at word {commitAt}, {total - commitAt} {total - commitAt === 1 ? "word" : "words"} before the end
            </span>
          )}
        </div>
      )}
      <Legend />
    </div>
  );
}

function Legend() {
  const items: [string, string][] = [
    ["category", "Category"], ["colour", "Colour"], ["size", "Size"], ["brand", "Brand"], ["max_price", "Budget"], ["marker", "Correction marker"],
  ];
  return (
    <div className="mt-3 flex flex-wrap gap-3 border-t border-border pt-2">
      {items.map(([k, label]) => (
        <span key={k} className="flex items-center gap-1.5 text-[11px] text-muted">
          <span className="h-2 w-2 rounded-full" style={{ background: `var(--slot-${k})` }} />
          {label}
        </span>
      ))}
    </div>
  );
}
