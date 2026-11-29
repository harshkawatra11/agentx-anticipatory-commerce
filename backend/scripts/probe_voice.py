"""Live contract probe for the speech providers, end to end into the agent.

1. Synthesises two spoken shopping requests (English and Hinglish) with ElevenLabs text to
   speech as 16 kHz PCM, or reads WAV files you recorded (--wav-en / --wav-hi).
2. Streams each one in real time (100 ms chunks) through ElevenLabs Scribe v2 Realtime and
   Gnani Vachana Prisma, the same provider classes the demo uses.
3. Feeds the transcripts through the stabiliser into the agent and records what it committed.
Writes docs/probes/voice-probe.json and prints a summary. Keys come from backend/.env.

    cd backend && python scripts/probe_voice.py
"""
import argparse
import asyncio
import json
import sys
import time
import urllib.request
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from app.agent_bridge import ROOT, run_trace  # noqa: E402
from app.settings import settings  # noqa: E402
from app.voice.providers import PROVIDERS  # noqa: E402
from app.voice.stabilizer import Stabilizer  # noqa: E402

REQUESTS = {
    "en-IN": "I need black Pacevo running shoes, size nine, under four thousand please.",
    "hi-IN": "mujhe kaala Urbanyx jacket chahiye, M size, saadhe teen hazaar tak.",
}


def tts_pcm(text: str) -> bytes:
    key = settings.eleven_api_key
    voice = "JBFqnCBsd6RMkjVDRZzb"  # a premade voice; scoped keys may not list voices
    body = json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_16000",
        data=body, headers={"xi-api-key": key, "content-type": "application/json"})
    return urllib.request.urlopen(req, timeout=60).read()


def read_wav(path: str) -> bytes:
    with wave.open(path, "rb") as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1 and w.getsampwidth() == 2, \
            "need 16 kHz mono 16-bit WAV"
        return w.readframes(w.getnframes())


async def run_one(provider: str, lang: str, pcm: bytes) -> dict:
    stab = Stabilizer()
    events = []
    t0 = time.perf_counter()
    first_word = None

    async def on_transcript(text: str, final: bool) -> None:
        nonlocal first_word
        upd = stab.final(text) if final else stab.partial(text)
        if upd.new_words and first_word is None:
            first_word = time.perf_counter() - t0
        events.append({"t": round(time.perf_counter() - t0, 3), "final": final, "text": text,
                       "released": upd.new_words})

    async def on_error(msg: str) -> None:
        events.append({"t": round(time.perf_counter() - t0, 3), "error": msg})

    kwargs = {"model": settings.gnani_model, "min_silence_ms": settings.gnani_min_silence_ms} \
        if provider == "gnani" else {"model": settings.eleven_model}
    prov = PROVIDERS[provider](settings.key_for(provider), lang, on_transcript, on_error, **kwargs)
    try:
        await prov.start()
    except Exception as e:
        return {"provider": provider, "language": lang, "error": f"connect failed: {e}"}
    chunk = 3200  # 100 ms
    audio_s = len(pcm) / 32000.0
    for i in range(0, len(pcm), chunk):
        await prov.send_audio(pcm[i:i + chunk])
        await asyncio.sleep(0.1)
    await prov.send_audio(b"\x00" * 16000)  # half a second of silence
    await prov.flush()
    end_audio = time.perf_counter() - t0
    await asyncio.sleep(3.0)
    await prov.close()
    words = stab.released
    trace = run_trace(words, "safe", 4) if words else None
    return {
        "provider": provider, "language": lang, "audio_seconds": round(audio_s, 2),
        "transcript_words": words,
        "first_word_latency_s": round(first_word, 2) if first_word else None,
        "words_after_audio_end": None if not events else round(max(e["t"] for e in events) - end_audio, 2),
        "agent": None if not trace else {
            "committed": trace["committed"]["product"]["title"] if trace["committed"] else None,
            "committed_at_word": trace["committed"]["at"] if trace["committed"] else None,
            "final": trace["final"]["title"] if trace["final"] else None,
            "filters": trace["steps"][-1]["filters"], "searches": trace["searches"]},
        "events": events,
    }


async def main(args) -> None:
    audio = {}
    for lang, text in REQUESTS.items():
        path = args.wav_en if lang == "en-IN" else args.wav_hi
        audio[lang] = read_wav(path) if path else tts_pcm(text)
    results = []
    for provider in ("elevenlabs", "gnani"):
        if not settings.key_for(provider):
            results.append({"provider": provider, "error": "no key"})
            continue
        for lang in REQUESTS:
            r = await run_one(provider, lang, audio[lang])
            r["spoken_text"] = REQUESTS[lang]
            r["audio_source"] = "recorded wav" if (args.wav_en or args.wav_hi) else "ElevenLabs text to speech"
            results.append(r)
            print("{:10} {} words={} first_word={}s agent={}".format(
                provider, lang, " ".join(r.get("transcript_words", [])), r.get("first_word_latency_s"),
                r.get("agent") and (r["agent"]["final"], r["agent"]["filters"])))
            if r.get("error"):
                print("   error:", r["error"])
    out = ROOT / "docs" / "probes"
    out.mkdir(parents=True, exist_ok=True)
    (out / "voice-probe.json").write_text(json.dumps({"run_at": time.strftime("%Y-%m-%d %H:%M"), "results": results},
                                                     indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav-en")
    ap.add_argument("--wav-hi")
    asyncio.run(main(ap.parse_args()))
