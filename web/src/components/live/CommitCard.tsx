"use client";

import { CheckCircle2, Hourglass, RefreshCw, ShoppingBag } from "lucide-react";
import { rupees } from "@/lib/trace";
import type { Product, Trace } from "@/lib/types";
import { Chip, Meter } from "../ui";

function ProductBlock({ p, accent }: { p: Product; accent: boolean }) {
  return (
    <div className={`rounded-[12px] border p-3 ${accent ? "border-commit bg-commit-soft" : "border-border bg-surface-2"}`}>
      <div className="flex items-start gap-3">
        <div className="grid h-11 w-11 shrink-0 place-items-center rounded-[10px] bg-surface-3 text-muted">
          <ShoppingBag size={20} aria-hidden />
        </div>
        <div className="min-w-0">
          <div className="text-[14px] font-semibold leading-snug">{p.title}</div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            <Chip>{p.brand}</Chip>
            <Chip>{p.category}</Chip>
            <Chip>{p.colour}</Chip>
            {p.size && <Chip>size {p.size}</Chip>}
            <Chip tone="ok"><span className="num">{rupees(p.price)}</span></Chip>
          </div>
          <div className="num mt-1.5 text-[11px] text-faint">{p.product_id}</div>
        </div>
      </div>
    </div>
  );
}

export function CommitCard({ trace, upto, finished }: { trace: Trace | null; upto: number; finished: boolean }) {
  const step = trace && upto > 0 ? trace.steps[upto - 1] : undefined;
  const committed = trace?.committed && trace.committed.at <= upto ? trace.committed : null;
  const n = trace?.words.length ?? 0;
  return (
    <div className="space-y-3">
      <div>
        <div className="mb-1.5 flex items-center justify-between text-[12px]">
          <span className="text-muted">Confidence to commit</span>
          <span className="num font-medium">{step ? `${Math.round(step.confidence * 100)}%` : "0%"}</span>
        </div>
        <Meter value={step?.confidence ?? 0} tone={committed ? "commit" : "brand"} label="confidence" />
        <div className="mt-1.5 flex flex-wrap gap-1.5 text-[11px] text-faint">
          <span className="num">{step ? `${step.count} consistent ${step.count === 1 ? "product" : "products"}` : "1,074 products"}</span>
          {step && step.p_correction_ahead > 0 && step.p_correction_ahead < 1 && (
            <span className="num">· correction risk {Math.round(step.p_correction_ahead * 100)}%</span>
          )}
          {step?.hazards.includes("open_correction") && <Chip tone="bad">correction open</Chip>}
          {step?.hazards.includes("possible_marker") && <Chip tone="warn">may be a correction</Chip>}
        </div>
      </div>

      {committed ? (
        <div>
          <div className="mb-1.5 flex items-center gap-2 text-[12px] font-medium text-commit">
            <CheckCircle2 size={14} aria-hidden /> Shown to the shopper at word {committed.at} of {n}
          </div>
          <ProductBlock p={committed.product} accent />
        </div>
      ) : (
        <div className="flex items-center gap-2 rounded-[12px] border border-dashed border-border-strong p-3 text-[13px] text-muted">
          <Hourglass size={15} aria-hidden />
          {step?.count === 1
            ? "One product left. Waiting until a correction is no longer likely."
            : "Waiting: more than one product still fits what could still be said."}
        </div>
      )}

      {finished && trace?.final && (
        <div>
          <div className="mb-1.5 flex items-center gap-2 text-[12px] text-muted">
            {trace.final_check === "verified" ? (
              <><CheckCircle2 size={14} className="text-ok" aria-hidden /> Final check against the full request: commit verified, no extra search</>
            ) : trace.final_check === "re-searched" ? (
              <><RefreshCw size={14} className="text-warn" aria-hidden /> Final check changed the answer after a late correction</>
            ) : (
              <><RefreshCw size={14} aria-hidden /> Final answer from one search on the full request</>
            )}
          </div>
          {!(committed && trace.final.product_id === committed.product.product_id) && <ProductBlock p={trace.final} accent={false} />}
        </div>
      )}
    </div>
  );
}
