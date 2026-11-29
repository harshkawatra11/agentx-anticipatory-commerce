"use client";

import { useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, Chip, Kpi } from "../ui";

/* eslint-disable @typescript-eslint/no-explicit-any */
type Results = any;

const pct = (x: number, d = 1) => `${(100 * x).toFixed(d)}%`;
const f1 = (x: number) => x.toFixed(1);
const TIP = { background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10, fontSize: 12 };
const AX = { fill: "var(--text-faint)", fontSize: 11 };

export function Benchmark() {
  const [r, setR] = useState<Results | null>(null);
  useEffect(() => {
    fetch("/results.json").then((x) => x.json()).then(setR).catch(() => setR(null));
  }, []);

  const hist = useMemo(() => {
    if (!r) return [];
    const m = new Map<number, { w: number; agent: number; oracle: number }>();
    for (const h of r.dev.early_words_histogram) m.set(h.early_words, { w: h.early_words, agent: h.requests, oracle: 0 });
    for (const h of r.dev.oracle_words_histogram) {
      const row = m.get(h.early_words) ?? { w: h.early_words, agent: 0, oracle: 0 };
      row.oracle = h.requests;
      m.set(h.early_words, row);
    }
    return [...m.values()].sort((a, b) => a.w - b.w);
  }, [r]);

  const ablation = useMemo(() => {
    if (!r) return [];
    const by = new Map<number, { share: string; accuracy: number[]; wrong: number[]; early: number[] }>();
    for (const a of r.lexicon_ablation) {
      const k = a.share_removed;
      const row = by.get(k) ?? { share: `${Math.round(k * 100)}%`, accuracy: [], wrong: [], early: [] };
      row.accuracy.push(a.accuracy);
      row.wrong.push(a.wrong_commits);
      row.early.push(a.early_share);
      by.set(k, row);
    }
    const mean = (xs: number[]) => xs.reduce((s, x) => s + x, 0) / xs.length;
    return [...by.entries()].sort((a, b) => a[0] - b[0]).map(([, v]) => ({
      share: v.share, accuracy: 100 * mean(v.accuracy), wrong: Math.max(...v.wrong), earliness: 100 * mean(v.early),
    }));
  }, [r]);

  if (!r) return <div className="text-muted">Loading results.</div>;
  const s = r.dev.best.summary;
  const b = r.dev.baseline.summary;
  const tags = ["plain", "correction", "late_constraint", "code_mixed"];

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight">
          {f1(s.score)} on the public dev set against the baseline&apos;s {f1(b.score)}, with zero wrong commits in {s.requests} requests
        </h1>
        <p className="mt-1 max-w-[860px] text-[13px] text-muted">
          Every number on this page is read from <span className="num">outputs/results.json</span>, built by <span className="num">tools/make_results.py</span> with the organisers&apos; scoring formula. The submitted setting is the best policy, chosen with zero wrong commits as a hard rule. Generated {r.generated_at}.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Kpi label="Score" value={f1(s.score)} sub={`baseline ${f1(b.score)}, ceiling ${f1(r.dev.theoretical_max_score)}`} tone="brand" />
        <Kpi label="Accuracy" value={pct(s.accuracy)} sub={`baseline ${pct(b.accuracy)}`} tone="ok" />
        <Kpi label="Wrong commits" value={s.wrong_commits} sub={`in ${s.requests} requests`} tone="ok" />
        <Kpi label="Earliness" value={pct(s.early_share)} sub={`of the request; oracle ${pct(s.oracle_share)}`} tone="commit" />
        <Kpi label="Searches" value={s.searches.toFixed(2)} sub="per request, none wasted" />
        <Kpi label="Latency" value={`${r.latency_ms_per_word.mean.toFixed(2)} ms`} sub={`per word, p95 ${r.latency_ms_per_word.p95.toFixed(2)} ms`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card eyebrow="Commit policy" title="The safe policy is the only one with zero wrong commits and a better score than waiting">
          <div className="overflow-x-auto"><table className="w-full min-w-[520px] text-[13px]">
            <thead className="text-left text-[11px] uppercase tracking-wide text-muted">
              <tr><th className="py-1.5">Policy</th><th>Score</th><th>Accuracy</th><th>Wrong commits</th><th>Earliness</th><th>Searches</th></tr>
            </thead>
            <tbody className="num">
              {[["best", "Submitted"], ["safe", "Zero-risk"], ["eager", "Eager"], ["always", "Commit at one product left"], ["never", "Wait for the end"], ["baseline", "Kit baseline"]].map(([k, label]) => {
                const x = r.dev[k].summary;
                return (
                  <tr key={k} className={`border-t border-border ${k === "best" ? "text-text" : "text-muted"}`}>
                    <td className="py-2 font-sans">{label} {k === "best" && <Chip tone="brand">submitted</Chip>}</td>
                    <td>{f1(x.score)}</td><td>{pct(x.accuracy)}</td>
                    <td className={x.wrong_commits ? "text-bad" : "text-ok"}>{x.wrong_commits}</td>
                    <td>{pct(x.early_share)}</td><td>{x.searches.toFixed(2)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table></div>
          <p className="mt-3 text-[12px] text-muted">
            A wrong commit costs 1.0 and an early commit earns at most 0.6, so the eager setting, which scores more on dev, is kept as an option and not submitted: it buys {pct(r.dev.eager.summary.early_share - s.early_share)} more earliness with {r.dev.eager.summary.wrong_commits} wrong commits on dev and {r.stress.held_out.eager.wrong_commits} on the unseen-wording stress set.
          </p>
        </Card>

        <Card eyebrow="Robustness" title="Corrections and late constraints score as well as plain requests">
          <div className="overflow-x-auto"><table className="w-full min-w-[520px] text-[13px]">
            <thead className="text-left text-[11px] uppercase tracking-wide text-muted">
              <tr><th className="py-1.5">Tag</th><th>n</th><th>Accuracy</th><th>Wrong</th><th>Earliness</th><th>Score</th><th>Baseline</th></tr>
            </thead>
            <tbody className="num">
              {tags.map((t) => {
                const x = r.dev.best.by_tag[t];
                const y = r.dev.baseline.by_tag[t];
                return (
                  <tr key={t} className="border-t border-border">
                    <td className="py-2 font-sans">{t.replace("_", " ")}</td><td>{x.requests}</td><td>{pct(x.accuracy)}</td>
                    <td className="text-ok">{x.wrong_commits}</td><td>{pct(x.early_share)}</td><td className="text-text">{f1(x.score)}</td><td className="text-muted">{f1(y.score)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table></div>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card eyebrow="Earliness" title="Words committed before the end, agent against the oracle">
          <div className="h-[240px]">
            <ResponsiveContainer>
              <BarChart data={hist} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="2 4" vertical={false} />
                <XAxis dataKey="w" tick={AX} stroke="var(--border)" tickLine={false} label={{ value: "words before the end", position: "insideBottom", offset: -2, fill: "var(--text-faint)", fontSize: 11 }} height={34} />
                <YAxis tick={AX} stroke="var(--border)" tickLine={false} />
                <Tooltip contentStyle={TIP} />
                <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="oracle" name="best possible" fill="var(--series-6)" radius={[3, 3, 0, 0]} />
                <Bar dataKey="agent" name="agent (safe)" fill="var(--commit)" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-[12px] text-muted">
            The oracle knows when the request ends and that no correction follows. The agent gives up some of that lead to avoid committing just before a correction.
          </p>
        </Card>

        <Card eyebrow="Unknown wording" title="Removing vocabulary costs accuracy and earliness, not wrong commits">
          <div className="h-[240px]">
            <ResponsiveContainer>
              <LineChart data={ablation} margin={{ top: 8, right: 16, bottom: 0, left: -12 }}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="2 4" vertical={false} />
                <XAxis dataKey="share" tick={AX} stroke="var(--border)" tickLine={false} label={{ value: "synonyms removed", position: "insideBottom", offset: -2, fill: "var(--text-faint)", fontSize: 11 }} height={34} />
                <YAxis yAxisId="a" domain={[80, 100]} tick={AX} stroke="var(--border)" tickLine={false} unit="%" />
                <YAxis yAxisId="w" orientation="right" domain={[0, 5]} allowDecimals={false} tick={AX} stroke="var(--border)" tickLine={false} />
                <Tooltip contentStyle={TIP} />
                <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 12 }} />
                <Line yAxisId="a" dataKey="accuracy" name="accuracy %" stroke="var(--brand)" strokeWidth={2} />
                <Line yAxisId="w" dataKey="wrong" name="wrong commits (worst seed)" stroke="var(--bad)" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-[12px] text-muted">A word the agent does not know leaves its slot open, which can only delay a commit.</p>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card eyebrow="Stress" title={`Zero wrong commits on ${(r.stress.seen.summary.requests + r.stress.held_out.summary.requests + r.stress.adversarial.summary.requests).toLocaleString("en-IN")} synthetic requests built like dev`}>
          <div className="overflow-x-auto"><table className="w-full min-w-[520px] text-[13px]">
            <thead className="text-left text-[11px] uppercase tracking-wide text-muted">
              <tr><th className="py-1.5">Wording</th><th>n</th><th>Score</th><th>Accuracy</th><th>Wrong</th><th>Earliness</th><th>Baseline score</th></tr>
            </thead>
            <tbody className="num">
              {[["seen", "Phrasing from dev"], ["held_out", "Phrasing not in dev"], ["adversarial", "Adversarial wording"], ["structure", "Structures dev never has"]].map(([k, label]) => {
                const x = r.stress[k].summary;
                return (
                  <tr key={k} className="border-t border-border">
                    <td className="py-2 font-sans">{label}</td><td>{x.requests.toLocaleString("en-IN")}</td><td>{f1(x.score)}</td><td>{pct(x.accuracy, 2)}</td>
                    <td className={x.wrong_commits ? "text-bad" : "text-ok"}>{x.wrong_commits}</td><td>{pct(x.early_share)}</td><td className="text-muted">{f1(r.stress[k].baseline_first_1000.score)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table></div>
          <p className="mt-3 text-[12px] text-muted">Generated by <span className="num">tools/synth.py</span> over the real catalogue. The unseen-wording bank adds new openers, closers, synonyms, typos, number styles and markers; the adversarial bank adds ranges, minimum prices, negations, Devanagari digits, fillers and late corrections. The last row stacks structures dev never has (a second correction, a correction after a closing cue); no early-commit rule can be safe there, so it is reported, not tuned for.</p>
        </Card>

        <Card eyebrow="Measured risk" title="Committing is safe only past the point where shoppers correct themselves">
          <div className="overflow-x-auto"><table className="w-full min-w-[520px] text-[13px]">
            <thead className="text-left text-[11px] uppercase tracking-wide text-muted">
              <tr><th className="py-1.5">When one product is left and</th><th>Commits</th><th>Later wrong</th><th>Risk</th><th>Net value</th></tr>
            </thead>
            <tbody className="num">
              {[["past_zone", "a closing or late-constraint cue was heard"], ["slots_left", "some filters are still unnamed"], ["all_slots_said", "every filter is already named"]].map(([k, label]) => {
                const x = r.risk_table[k];
                return (
                  <tr key={k} className="border-t border-border">
                    <td className="py-2 font-sans">{label}</td><td>{x.commits}</td><td>{x.wrong}</td><td>{pct(x.risk)}</td>
                    <td className={x.net_value >= 0 ? "text-ok" : "text-bad"}>{x.net_value.toFixed(2)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table></div>
          <p className="mt-3 text-[12px] text-muted">Measured on dev by replaying with commits at the first moment one product is left. Net value is 0.6 times earliness won minus 1.0 per wrong commit. The agent stores these three numbers as constants and never reads data while it runs.</p>
        </Card>
      </div>
    </div>
  );
}
