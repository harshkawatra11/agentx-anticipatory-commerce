"use client";

import { Mic, MicOff, Pause, Play, RotateCcw, SkipBack, SkipForward } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchRequests, fetchStaticTrace, fetchStatus, fetchTrace, type Status } from "@/lib/api";
import type { DevRequest, Policy, Trace } from "@/lib/types";
import { browserSpeechSupported, startBrowserSession, startProviderSession, type Lang, type Provider, type VoiceSession } from "@/lib/voice";
import { Card, Chip, LiveDot, Seg } from "../ui";
import { CandidateChart } from "./CandidateChart";
import { CommitCard } from "./CommitCard";
import { EventLog } from "./EventLog";
import { FilterPanel } from "./FilterPanel";
import { WordTape } from "./WordTape";

type Source = "replay" | "type" | "voice";
const TAGS = [
  { value: "all", label: "All" },
  { value: "plain", label: "Plain" },
  { value: "correction", label: "Corrections" },
  { value: "late_constraint", label: "Late constraints" },
  { value: "code_mixed", label: "Hinglish" },
] as const;
const FEATURED = ["dev-0002", "dev-0003", "dev-0006", "dev-0068", "dev-0040", "dev-0130"];

export function LiveAgent() {
  const [source, setSource] = useState<Source>("replay");
  const [policy, setPolicy] = useState<Policy>("best");
  const [maxSearches, setMaxSearches] = useState(4);
  const [status, setStatus] = useState<Status | null>(null);
  const [backendUp, setBackendUp] = useState<boolean | null>(null);

  // replay
  const [requests, setRequests] = useState<DevRequest[]>([]);
  const [tag, setTag] = useState<string>("all");
  const [selected, setSelected] = useState<string>("dev-0003");
  const [trace, setTrace] = useState<Trace | null>(null);
  const [upto, setUpto] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<"1" | "2">("1");
  const [usedStatic, setUsedStatic] = useState(false);

  // typing
  const [text, setText] = useState("");
  // voice
  const [providerPick, setProvider] = useState<Provider | null>(null);
  const [lang, setLang] = useState<Lang>("en-IN");
  const [voiceState, setVoiceState] = useState<string>("stopped");
  const [voiceDetail, setVoiceDetail] = useState<string>("");
  const [partial, setPartial] = useState<string[]>([]);
  const [wordProvider, setWordProvider] = useState<string>("");
  const session = useRef<VoiceSession | null>(null);
  const abort = useRef<AbortController | null>(null);

  useEffect(() => {
    const ac = new AbortController();
    fetchRequests().then(setRequests);
    fetchStatus(ac.signal).then((s) => {
      setStatus(s);
      setBackendUp(Boolean(s));
    });
    return () => ac.abort();
  }, []);

  // default to a provider that has a key on the agent service
  const provider: Provider = providerPick ?? (!status || status.voice.elevenlabs ? "elevenlabs" : status.voice.gnani ? "gnani" : "browser");

  const runTrace = useCallback(async (words: string[]) => {
    abort.current?.abort();
    const ac = new AbortController();
    abort.current = ac;
    try {
      const t = await fetchTrace(words, policy, maxSearches, ac.signal);
      setTrace(t);
      setUpto(t.steps.length);
      setBackendUp(true);
    } catch (e) {
      if ((e as Error).name !== "AbortError") {
        setBackendUp(false);
        // Strict has no stored traces, so do not leave another policy's result on screen
        if (policy === "strict") {
          setTrace(null);
          setUpto(0);
        }
      }
    }
  }, [policy, maxSearches]);

  // load a replay
  const loadReplay = useCallback(async (id: string) => {
    const req = requests.find((r) => r.id === id);
    let t: Trace | null = null;
    await Promise.resolve();
    setPlaying(false);
    // Strict runs live only, so it retries the service even after an earlier failure
    if (req && (backendUp !== false || policy === "strict")) {
      try {
        t = await fetchTrace(req.text.split(" "), policy, maxSearches);
        setUsedStatic(false);
        setBackendUp(true);
      } catch {
        setBackendUp(false);
      }
    }
    if (!t && policy === "strict") {
      setUsedStatic(false);
    } else if (!t) {
      t = await fetchStaticTrace(id, policy);
      setUsedStatic(true);
    }
    setTrace(t);
    setUpto(0);
    if (t) setPlaying(true);
  }, [requests, backendUp, policy, maxSearches]);

  useEffect(() => {
    // loadReplay only sets state after awaiting the trace request
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (source === "replay" && requests.length) void loadReplay(selected);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [source, selected, requests.length, policy, maxSearches]);

  // playback clock
  useEffect(() => {
    if (!playing || !trace || source !== "replay" || upto >= trace.steps.length) return;
    const id = setTimeout(() => setUpto((u) => u + 1), speed === "2" ? 260 : 520);
    return () => clearTimeout(id);
  }, [playing, upto, trace, speed, source]);

  // typing: a word counts once the shopper types a space after it
  useEffect(() => {
    if (source !== "type") return;
    const words = text.endsWith(" ") ? text.trim().split(/\s+/).filter(Boolean) : text.trim().split(/\s+/).filter(Boolean).slice(0, -1);
    const handle = setTimeout(() => {
      if (words.length === 0) {
        setTrace(null);
        setUpto(0);
      } else void runTrace(words);
    }, 90);
    return () => clearTimeout(handle);
  }, [text, source, runTrace]);

  const stopVoice = useCallback(() => {
    session.current?.stop();
    session.current = null;
  }, []);

  const startVoice = useCallback(async () => {
    stopVoice();
    setTrace(null);
    setUpto(0);
    setPartial([]);
    const ev = {
      onWords: (stable: string[], part: string[], prov: string) => {
        setPartial(part);
        setWordProvider(prov);
        if (provider === "browser" && stable.length) void runTrace(stable);
      },
      onTrace: (t: Trace) => {
        setTrace(t);
        setUpto(t.steps.length);
      },
      onState: (s: "connecting" | "listening" | "stopped" | "error", detail?: string) => {
        setVoiceState(s);
        setVoiceDetail(detail || "");
      },
    };
    if (provider === "browser") session.current = startBrowserSession(lang, ev);
    else session.current = await startProviderSession(provider, lang, policy, ev);
  }, [provider, lang, policy, runTrace, stopVoice]);

  useEffect(() => () => stopVoice(), [stopVoice]);

  const list = useMemo(() => {
    const rows = requests.filter((r) => (tag === "all" ? true : tag === "plain" ? r.tags.length === 0 : r.tags.includes(tag)));
    const feat = rows.filter((r) => FEATURED.includes(r.id));
    return [...feat, ...rows.filter((r) => !FEATURED.includes(r.id))];
  }, [requests, tag]);

  const isPlaying = playing && Boolean(trace) && upto < (trace?.steps.length ?? 0);
  const finished = Boolean(trace) && (source !== "replay" || upto >= (trace?.steps.length ?? 0));
  const selectedReq = requests.find((r) => r.id === selected);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-[22px] font-semibold tracking-tight">The agent reads the request one word at a time</h1>
          <p className="mt-1 max-w-[760px] text-[13px] text-muted">
            It predicts the five filters after every word, counts the catalogue products that still fit every way the sentence could finish, and commits only when exactly one is left and a correction is no longer likely. Then it checks the answer against the full request.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="flex items-center gap-1.5 text-[12px] text-muted">
            <LiveDot on={Boolean(backendUp)} /> {backendUp ? "agent service live" : backendUp === false ? "agent service offline: replays use stored traces" : "connecting"}
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Seg label="Input" value={source} onChange={(v) => { stopVoice(); setSource(v); setTrace(null); setUpto(0); }}
          options={[{ value: "replay", label: "Replay dev request" }, { value: "type", label: "Type a request" }, { value: "voice", label: "Speak" }]} />
        <Seg label="Commit policy" value={policy} onChange={setPolicy}
          options={[
            { value: "best", label: "Submitted", title: "The submitted rule: zero wrong commits on dev and on every stress bank built like dev" },
            { value: "safe", label: "Zero-risk", title: "Commit only past a closing or late-constraint cue, or a resolved correction" },
            { value: "eager", label: "Eager", title: "Also commit while filters are still unnamed: earlier, with a small measured risk" },
            { value: "strict", label: "Strict (late corrections)", title: "The submitted rule, but commit one word after the cue, to leave room for a late correction. Runs live only" },
          ]} />
        {policy === "strict" && backendUp === false && (
          <span role="status"><Chip tone="warn">Strict runs live only</Chip></span>
        )}
        <label className="flex items-center gap-2 rounded-[10px] border border-border bg-surface-2 px-2.5 py-1 text-[12px] text-muted">
          Search limit
          <input type="range" min={1} max={6} value={maxSearches} onChange={(e) => setMaxSearches(Number(e.target.value))} aria-label="Search limit per request" />
          <span className="num w-3 text-text">{maxSearches}</span>
        </label>
      </div>

      <div className="grid gap-4 xl:grid-cols-[320px_minmax(0,1fr)_360px]">
        {/* left: input */}
        <Card eyebrow="Input" title={source === "replay" ? "Dev requests" : source === "type" ? "Type like a shopper" : "Speak a request"} pad={false}>
          {source === "replay" && (
            <div>
              <div className="flex flex-wrap gap-1 border-b border-border p-3">
                {TAGS.map((t) => (
                  <button key={t.value} onClick={() => setTag(t.value)}
                    className={`rounded-full px-2 py-0.5 text-[11px] ${tag === t.value ? "bg-brand-soft text-brand" : "text-muted hover:text-text"}`}>
                    {t.label}
                  </button>
                ))}
              </div>
              <ul className="max-h-[240px] overflow-auto xl:max-h-[560px]">
                {list.map((r) => (
                  <li key={r.id}>
                    <button onClick={() => setSelected(r.id)}
                      className={`w-full border-b border-border px-3 py-2 text-left text-[12.5px] leading-snug hover:bg-surface-2 ${selected === r.id ? "bg-surface-2" : ""}`}>
                      <div className="mb-0.5 flex items-center gap-1.5">
                        <span className="num text-[11px] text-faint">{r.id}</span>
                        {r.tags.map((t) => <Chip key={t} tone={t === "correction" ? "bad" : t === "late_constraint" ? "info" : "warn"}>{t.replace("_", " ")}</Chip>)}
                      </div>
                      <span className="text-text">{r.text}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {source === "type" && (
            <div className="space-y-3 p-3">
              <textarea value={text} onChange={(e) => setText(e.target.value)} rows={4} autoFocus
                placeholder="black Pacevo running shoes size nine under four thousand please"
                className="w-full resize-none rounded-[10px] border border-border bg-bg-elevated p-3 text-[14px] outline-none focus:border-brand" />
              <p className="text-[12px] text-muted">A word reaches the agent when you type the space after it. Try a correction (&ldquo;size M, oops, XS&rdquo;) or Hinglish (&ldquo;kaala Urbanyx jacket saadhe teen hazaar tak&rdquo;).</p>
              <div className="flex flex-wrap gap-1.5">
                {["show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy ",
                  "mujhe like kaala Urbanyx jacket budget saadhe teen hazaar, M size milega? ",
                  "I need Pacevo navy tshirt medium, below eight hundred. no, change that to large "].map((s) => (
                  <button key={s} onClick={() => setText(s)} className="rounded-[8px] border border-border px-2 py-1 text-left text-[11.5px] text-muted hover:text-text">{s.trim()}</button>
                ))}
              </div>
              <button onClick={() => setText("")} className="flex items-center gap-1 text-[12px] text-muted hover:text-text"><RotateCcw size={13} /> Clear</button>
            </div>
          )}
          {source === "voice" && (
            <div className="space-y-3 p-3">
              <Seg label="Speech provider" value={provider} onChange={(v) => { stopVoice(); setProvider(v); }}
                options={[
                  { value: "elevenlabs", label: "ElevenLabs", title: "Scribe v2 Realtime, streams words as you speak" },
                  { value: "gnani", label: "Gnani", title: "Vachana Prisma, Indian languages and Hinglish" },
                  { value: "browser", label: "Browser", title: "The browser's own recogniser, no key" },
                ]} />
              <Seg label="Language" value={lang} onChange={(v) => { stopVoice(); setLang(v); }}
                options={[{ value: "en-IN", label: "English (India)" }, { value: "hi-IN", label: "Hindi + English" }]} />
              {status && provider !== "browser" && !status.voice[provider] && (
                <p className="rounded-[10px] bg-[color-mix(in_srgb,var(--warn)_12%,transparent)] p-2 text-[12px] text-warn">
                  No {provider === "gnani" ? "Gnani" : "ElevenLabs"} key is set on the agent service. Typing, replay and browser speech still work.
                </p>
              )}
              {provider === "browser" && !browserSpeechSupported() && (
                <p className="text-[12px] text-warn">This browser has no speech recogniser. Chrome or Edge do.</p>
              )}
              <button
                onClick={() => (voiceState === "listening" || voiceState === "connecting" ? stopVoice() : void startVoice())}
                className={`flex w-full items-center justify-center gap-2 rounded-[12px] py-3 text-[14px] font-semibold ${voiceState === "listening" ? "bg-bad text-white" : "bg-brand text-white"}`}>
                {voiceState === "listening" ? <><MicOff size={16} /> Stop</> : <><Mic size={16} /> {voiceState === "connecting" ? "Connecting" : "Start speaking"}</>}
              </button>
              <div className="flex items-center gap-2 text-[12px] text-muted">
                <LiveDot on={voiceState === "listening"} /> {voiceState}{voiceDetail ? `: ${voiceDetail}` : ""}
              </div>
              {wordProvider && <Chip tone="brand">words from {wordProvider}</Chip>}
            </div>
          )}
        </Card>

        {/* centre: what the agent hears and thinks */}
        <div className="min-w-0 space-y-4">
          <Card eyebrow="Stream" title={source === "replay" ? selectedReq?.id ?? "" : source === "type" ? "Typed request" : "Spoken request"}
            right={
              <div className="flex items-center gap-1.5">
                {source === "replay" && trace && (
                  <>
                    {usedStatic && <Chip tone="warn">stored trace</Chip>}
                    <button aria-label="Step back" onClick={() => { setPlaying(false); setUpto((u) => Math.max(0, u - 1)); }} className="rounded p-1.5 text-muted hover:text-text"><SkipBack size={15} /></button>
                    <button aria-label={isPlaying ? "Pause" : "Play"} onClick={() => { if (upto >= trace.steps.length) { setUpto(0); setPlaying(true); } else setPlaying(!isPlaying); }} className="rounded bg-surface-2 p-1.5 text-text">{isPlaying ? <Pause size={15} /> : <Play size={15} />}</button>
                    <button aria-label="Step forward" onClick={() => { setPlaying(false); setUpto((u) => Math.min(trace.steps.length, u + 1)); }} className="rounded p-1.5 text-muted hover:text-text"><SkipForward size={15} /></button>
                    <Seg label="Speed" value={speed} onChange={setSpeed} options={[{ value: "1", label: "1x" }, { value: "2", label: "2x" }]} />
                  </>
                )}
              </div>
            }>
            <WordTape trace={trace} upto={upto} partial={source === "voice" ? partial : []} />
          </Card>
          <Card eyebrow="Catalogue narrowing" title="Products still consistent, and confidence"
            right={<div className="flex gap-3 text-[11px] text-muted"><span className="flex items-center gap-1"><span className="h-0.5 w-3 bg-brand" />products (log)</span><span className="flex items-center gap-1"><span className="h-0.5 w-3 bg-commit" />confidence</span></div>}>
            <CandidateChart trace={trace} upto={upto} />
          </Card>
          <Card eyebrow="Decisions" title="What the agent did and why">
            <EventLog trace={trace} upto={upto} />
          </Card>
        </div>

        {/* right: filters and the product */}
        <div className="space-y-4">
          <Card eyebrow="Reading" title="Predicted filters" pad={false}>
            <div className="px-4 py-1"><FilterPanel trace={trace} upto={upto} /></div>
          </Card>
          <Card eyebrow="Commit" title="Product shown to the shopper"
            right={trace ? <Chip tone="info"><span className="num">{trace.searches}</span> {trace.searches === 1 ? "search" : "searches"}</Chip> : null}>
            <CommitCard trace={trace} upto={upto} finished={finished} />
          </Card>
        </div>
      </div>
    </div>
  );
}
