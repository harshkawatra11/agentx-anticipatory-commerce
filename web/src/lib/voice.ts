/* Voice input for the live demo.
 *
 *  Gnani and ElevenLabs: the browser records 16 kHz mono PCM16 with an AudioWorklet (ported from
 *  SwasthyaGrid) and streams it to the backend's /ws/voice, which relays it to the provider and
 *  sends back the stable word list and a fresh agent trace whenever a word is confirmed.
 *  Browser: the Web Speech API, no key needed; interim results are stabilised in the page.
 */
import { wsUrl } from "./api";
import type { Policy, Trace } from "./types";

export type Provider = "elevenlabs" | "gnani" | "browser";
export type Lang = "en-IN" | "hi-IN";

export interface VoiceEvents {
  onWords: (stable: string[], partial: string[], provider: string) => void;
  onTrace?: (trace: Trace) => void;
  onState: (state: "connecting" | "listening" | "stopped" | "error", detail?: string) => void;
}

export interface VoiceSession {
  stop(): void;
}

function bytesToB64(bytes: Uint8Array): string {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

async function startMic(onFrame: (b64: string) => void) {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  const ctx = new AudioContext({ sampleRate: 16000 });
  await ctx.resume();
  await ctx.audioWorklet.addModule("/worklets/pcm-recorder.js");
  const src = ctx.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(ctx, "pcm-recorder");
  const sink = ctx.createGain();
  sink.gain.value = 0;
  node.port.onmessage = (e: MessageEvent<ArrayBuffer>) => onFrame(bytesToB64(new Uint8Array(e.data)));
  src.connect(node);
  node.connect(sink);
  sink.connect(ctx.destination);
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 256;
  src.connect(analyser);
  return {
    analyser,
    stop() {
      node.port.onmessage = null;
      node.disconnect();
      sink.disconnect();
      stream.getTracks().forEach((t) => t.stop());
      void ctx.close().catch(() => undefined);
    },
  };
}

export async function startProviderSession(provider: "elevenlabs" | "gnani", lang: Lang, policy: Policy, ev: VoiceEvents): Promise<VoiceSession> {
  ev.onState("connecting");
  const ws = new WebSocket(wsUrl("/ws/voice"));
  let mic: Awaited<ReturnType<typeof startMic>> | null = null;
  let closed = false;
  const stop = () => {
    if (closed) return;
    closed = true;
    mic?.stop();
    try {
      ws.send(JSON.stringify({ type: "stop" }));
    } catch {
      /* socket already gone */
    }
    setTimeout(() => ws.close(), 1500);
    ev.onState("stopped");
  };
  ws.onmessage = async (m) => {
    const msg = JSON.parse(m.data);
    if (msg.type === "ready") {
      try {
        mic = await startMic((b64) => ws.readyState === 1 && ws.send(JSON.stringify({ type: "audio", b64 })));
        ev.onState("listening", msg.provider);
      } catch (e) {
        ev.onState("error", `Microphone unavailable: ${(e as Error).message}`);
        stop();
      }
    } else if (msg.type === "transcript") {
      ev.onWords(msg.stable || [], msg.partial || [], msg.provider || provider);
    } else if (msg.type === "trace") {
      ev.onTrace?.(msg.trace);
    } else if (msg.type === "error") {
      ev.onState("error", msg.message);
      if (msg.fatal) stop();
    }
  };
  ws.onerror = () => ev.onState("error", "Voice service unreachable. Typing and replay still work.");
  ws.onopen = () => ws.send(JSON.stringify({ type: "hello", provider, language: lang, policy }));
  return { stop };
}

/* ---------- browser speech (no key) ---------- */

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((e: { resultIndex: number; results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
}

export function browserSpeechSupported(): boolean {
  if (typeof window === "undefined") return false;
  const w = window as unknown as Record<string, unknown>;
  return Boolean(w.SpeechRecognition || w.webkitSpeechRecognition);
}

/** Releases a word once it has held its place across two interim results (same rule as the
 *  backend stabiliser), so the agent never sees a word the recogniser later takes back. */
export class WordStabilizer {
  committed: string[] = [];
  released: string[] = [];
  private last: string[] = [];
  private streak: number[] = [];

  update(finalText: string, interimText: string): { stable: string[]; partial: string[] } {
    const words = interimText.split(/\s+/).filter(Boolean);
    const streak = words.map((w, i) => (this.last[i] === w ? (this.streak[i] || 0) + 1 : 1));
    this.last = words;
    this.streak = streak;
    if (finalText) {
      this.committed = this.committed.concat(finalText.split(/\s+/).filter(Boolean));
      this.last = [];
      this.streak = [];
    }
    let k = 0;
    while (k < words.length - 1 && streak[k] >= 2) k++;
    const candidate = finalText ? this.committed : this.committed.concat(words.slice(0, k));
    const prefixOk = this.released.every((w, i) => candidate[i] === w);
    if (prefixOk || candidate.length >= this.released.length) this.released = candidate;
    const heard = finalText ? this.committed : this.committed.concat(words);
    return { stable: [...this.released], partial: heard.slice(this.released.length) };
  }
}

export function startBrowserSession(lang: Lang, ev: VoiceEvents): VoiceSession {
  const w = window as unknown as Record<string, new () => SpeechRecognitionLike>;
  const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
  const rec = new Ctor();
  rec.lang = lang;
  rec.interimResults = true;
  rec.continuous = true;
  const stab = new WordStabilizer();
  rec.onresult = (e) => {
    let fin = "";
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) fin += r[0].transcript + " ";
      else interim += r[0].transcript + " ";
    }
    const { stable, partial } = stab.update(fin.trim(), interim.trim());
    ev.onWords(stable, partial, "browser");
  };
  rec.onerror = (e) => ev.onState("error", `Browser speech: ${e.error}`);
  rec.onend = () => ev.onState("stopped");
  rec.start();
  ev.onState("listening", "browser");
  return { stop: () => rec.stop() };
}
