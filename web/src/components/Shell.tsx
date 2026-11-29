"use client";

import clsx from "clsx";
import { Activity, BarChart3, Moon, Sun, Workflow } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

const NAV = [
  { href: "/", label: "Live agent", icon: Activity },
  { href: "/benchmark", label: "Benchmark", icon: BarChart3 },
  { href: "/how-it-works", label: "How it works", icon: Workflow },
];

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    if (typeof window === "undefined") return "dark";
    try {
      return localStorage.getItem("agentx-theme") === "light" ? "light" : "dark";
    } catch {
      return "dark"; // storage blocked
    }
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("agentx-theme", theme);
    } catch {
      /* storage blocked */
    }
  }, [theme]);
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-border bg-bg/85 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-[1440px] items-center gap-4 px-4 sm:px-6">
          <Link href="/" className="flex items-center gap-2.5">
            <span className="grid h-7 w-7 place-items-center rounded-[8px] bg-brand-soft">
              <span className="h-2.5 w-2.5 rounded-sm bg-brand" />
            </span>
            <span className="leading-tight">
              <span className="block text-[13px] font-semibold">Anticipatory shopping agent</span>
              <span className="block text-[11px] text-muted">AgentX Challenge 1, Techfest IIT Bombay</span>
            </span>
          </Link>
          <nav className="ml-auto flex items-center gap-1" aria-label="Main">
            {NAV.map(({ href, label, icon: Icon }) => (
              <Link
                key={href}
                href={href}
                className={clsx(
                  "flex items-center gap-1.5 rounded-[8px] px-2.5 py-1.5 text-[13px] transition-colors",
                  path === href ? "bg-surface-2 text-text" : "text-muted hover:text-text",
                )}
              >
                <Icon size={15} aria-hidden />
                <span className="hidden sm:inline">{label}</span>
              </Link>
            ))}
            <button
              aria-label="Toggle colour theme"
              suppressHydrationWarning
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              className="ml-1 rounded-[8px] p-2 text-muted hover:text-text"
            >
              {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
            </button>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-[1440px] px-4 py-5 sm:px-6">{children}</main>
      <footer className="mx-auto max-w-[1440px] px-4 pb-8 pt-2 text-[12px] text-faint sm:px-6">
        Harsh Kawatra, Delhi Technological University. Catalogue, dev set and scorer are the organisers&apos; starter kit; all brands are fictional.
      </footer>
    </div>
  );
}
