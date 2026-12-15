import clsx from "clsx";
import type { ReactNode } from "react";

export function Card({ title, eyebrow, right, children, className, pad = true }: {
  title?: ReactNode; eyebrow?: string; right?: ReactNode; children: ReactNode; className?: string; pad?: boolean;
}) {
  return (
    <section className={clsx("min-w-0 rounded-[14px] border border-border bg-surface-1", className)}>
      {(title || eyebrow || right) && (
        <header className="flex items-start justify-between gap-3 border-b border-border px-4 py-3">
          <div className="min-w-0">
            {eyebrow && <div className="eyebrow">{eyebrow}</div>}
            {title && <h2 className="text-[14px] font-semibold text-text">{title}</h2>}
          </div>
          {right}
        </header>
      )}
      <div className={clsx("min-w-0", pad && "p-4")}>{children}</div>
    </section>
  );
}

const TONES = {
  neutral: "bg-surface-3 text-muted",
  brand: "bg-brand-soft text-brand",
  commit: "bg-commit-soft text-commit",
  ok: "bg-[color-mix(in_srgb,var(--ok)_14%,transparent)] text-ok",
  warn: "bg-[color-mix(in_srgb,var(--warn)_14%,transparent)] text-warn",
  bad: "bg-[color-mix(in_srgb,var(--bad)_14%,transparent)] text-bad",
  info: "bg-[color-mix(in_srgb,var(--info)_14%,transparent)] text-info",
} as const;

export type Tone = keyof typeof TONES;

export function Chip({ tone = "neutral", children, className, title }: { tone?: Tone; children: ReactNode; className?: string; title?: string }) {
  return (
    <span title={title} className={clsx("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium whitespace-nowrap", TONES[tone], className)}>
      {children}
    </span>
  );
}

export function Kpi({ label, value, sub, tone = "neutral" }: { label: string; value: ReactNode; sub?: ReactNode; tone?: Tone }) {
  const color = tone === "neutral" ? "text-text" : tone === "commit" ? "text-commit" : tone === "ok" ? "text-ok" : tone === "bad" ? "text-bad" : "text-brand";
  return (
    <div className="rounded-[14px] border border-border bg-surface-1 px-4 py-3">
      <div className="eyebrow">{label}</div>
      <div className={clsx("num mt-1 text-[26px] font-semibold leading-tight", color)}>{value}</div>
      {sub && <div className="mt-0.5 text-[12px] text-muted">{sub}</div>}
    </div>
  );
}

export function Meter({ value, tone = "brand", label }: { value: number; tone?: "brand" | "commit" | "ok"; label?: string }) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  const bg = tone === "commit" ? "var(--commit)" : tone === "ok" ? "var(--ok)" : "var(--brand)";
  return (
    <div aria-label={label} role="meter" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-2 w-full overflow-hidden rounded-full bg-surface-3">
        <div className="h-full rounded-full transition-[width] duration-300" style={{ width: `${pct}%`, background: bg }} />
      </div>
    </div>
  );
}

export function Seg<T extends string>({ value, options, onChange, label }: {
  value: T; options: { value: T; label: string; title?: string }[]; onChange: (v: T) => void; label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex max-w-full flex-wrap rounded-[10px] border border-border bg-surface-2 p-0.5">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          title={o.title}
          onClick={() => onChange(o.value)}
          className={clsx(
            "rounded-[8px] px-2.5 py-1 text-[12px] font-medium transition-colors",
            value === o.value ? "bg-surface-1 text-text shadow-sm" : "text-muted hover:text-text",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function LiveDot({ on }: { on: boolean }) {
  return (
    <span className="relative inline-flex h-2 w-2">
      {on && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok opacity-60" />}
      <span className={clsx("relative inline-flex h-2 w-2 rounded-full", on ? "bg-ok" : "bg-faint")} />
    </span>
  );
}
