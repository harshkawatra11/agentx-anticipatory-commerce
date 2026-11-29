"use client";

import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { candidateSeries } from "@/lib/trace";
import type { Trace } from "@/lib/types";

/** Products still consistent with every way the sentence could finish (log scale), and the
 *  agent's confidence, word by word. */
export function CandidateChart({ trace, upto }: { trace: Trace | null; upto: number }) {
  const data = trace ? candidateSeries(trace).slice(0, upto) : [];
  const commitAt = trace?.committed?.at ?? null;
  return (
    <div className="h-[220px] w-full">
      {data.length === 0 ? (
        <div className="grid h-full place-items-center text-[13px] text-faint">The catalogue narrows here as words arrive.</div>
      ) : (
        <ResponsiveContainer>
          <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -8 }}>
            <CartesianGrid stroke="var(--border)" strokeDasharray="2 4" vertical={false} />
            <XAxis dataKey="t" tick={{ fill: "var(--text-faint)", fontSize: 11 }} stroke="var(--border)" tickLine={false} />
            <YAxis yAxisId="c" scale="log" domain={[1, 1100]} allowDataOverflow ticks={[1, 10, 100, 1000]}
              tick={{ fill: "var(--text-faint)", fontSize: 11 }} stroke="var(--border)" tickLine={false} width={44} />
            <YAxis yAxisId="p" orientation="right" domain={[0, 1]} hide />
            <Tooltip
              contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10, fontSize: 12 }}
              labelFormatter={(t) => `word ${t}: ${data[Number(t) - 1]?.word ?? ""}`}
              formatter={(v, name) => (name === "count" ? [`${v} products`, "consistent"] : [`${Math.round(Number(v) * 100)}%`, "confidence"])}
            />
            <Area yAxisId="c" type="stepAfter" dataKey="count" stroke="var(--brand)" fill="var(--brand-soft)" strokeWidth={2} isAnimationActive={false} />
            <Line yAxisId="p" type="stepAfter" dataKey="confidence" stroke="var(--commit)" strokeWidth={1.5} dot={false} isAnimationActive={false} />
            {commitAt !== null && commitAt <= upto && (
              <ReferenceLine yAxisId="c" x={commitAt} stroke="var(--commit)" strokeDasharray="4 3"
                label={{ value: "commit", fill: "var(--commit)", fontSize: 11, position: "insideTopLeft" }} />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
