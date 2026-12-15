import type { DevRequest, Policy, Trace } from "./types";

export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8080").replace(/\/$/, "");

export function wsUrl(path: string): string {
  return API_BASE.replace(/^http/, "ws") + path;
}

export async function fetchTrace(words: string[], policy: Policy = "best", maxSearches = 4, signal?: AbortSignal): Promise<Trace> {
  const r = await fetch(`${API_BASE}/api/trace`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ words, policy, max_searches: maxSearches }),
    signal,
  });
  if (!r.ok) throw new Error(`trace failed: ${r.status}`);
  return r.json();
}

/** A precomputed trace of a dev request (built by tools/export_traces.py), used when the
 *  backend is asleep or offline so replays always work. */
export async function fetchStaticTrace(id: string, policy: Policy = "best"): Promise<Trace | null> {
  if (policy === "strict") return null; // no stored traces: another policy's trace must not stand in
  const r = await fetch(`/traces/${policy}/${id}.json`);
  return r.ok ? r.json() : null;
}

export async function fetchRequests(): Promise<DevRequest[]> {
  const r = await fetch(`/traces/index.json`);
  if (!r.ok) return [];
  return r.json();
}

export interface Status {
  voice: { gnani: boolean; elevenlabs: boolean };
  provider_order: string[];
}

export async function fetchStatus(signal?: AbortSignal): Promise<Status | null> {
  try {
    const r = await fetch(`${API_BASE}/api/status`, { signal });
    return r.ok ? r.json() : null;
  } catch {
    return null;
  }
}
