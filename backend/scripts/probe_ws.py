"""End-to-end check of the running app's voice path: speech audio -> /ws/voice -> provider ->
normaliser and stabiliser -> agent trace, exactly as the browser uses it.

    python scripts/probe_ws.py [--url ws://127.0.0.1:8080/ws/voice] [--origin https://your-site]
"""
import argparse
import asyncio
import base64
import json
import sys
import time
from pathlib import Path

import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.probe_voice import REQUESTS, tts_pcm  # noqa: E402

ORIGIN = "http://localhost:3000"  # a deployed backend only accepts its own site: pass --origin


async def one(url, provider, lang, pcm):
    t0 = time.perf_counter()
    async with websockets.connect(url, additional_headers={"origin": ORIGIN}, max_size=None) as ws:
        await ws.send(json.dumps({"type": "hello", "provider": provider, "language": lang, "policy": "best"}))
        ready = json.loads(await asyncio.wait_for(ws.recv(), 15))
        if ready.get("type") != "ready":
            return {"provider": provider, "language": lang, "error": ready}
        last_trace, transcripts = None, 0

        async def reader():
            nonlocal last_trace, transcripts
            async for raw in ws:
                m = json.loads(raw)
                if m["type"] == "transcript":
                    transcripts += 1
                elif m["type"] == "trace":
                    last_trace = m["trace"]
                elif m["type"] == "error":
                    print("   error from service:", m.get("message"))

        task = asyncio.create_task(reader())
        for i in range(0, len(pcm), 3200):
            await ws.send(json.dumps({"type": "audio", "b64": base64.b64encode(pcm[i:i + 3200]).decode()}))
            await asyncio.sleep(0.1)
        await ws.send(json.dumps({"type": "audio", "b64": base64.b64encode(b"\x00" * 16000).decode()}))
        await ws.send(json.dumps({"type": "stop"}))
        await asyncio.sleep(4)
        task.cancel()
    f = last_trace["steps"][-1]["filters"] if last_trace and last_trace["steps"] else None
    return {"provider": ready["provider"], "language": lang, "seconds": round(time.perf_counter() - t0, 1),
            "transcript_messages": transcripts, "words": last_trace["words"] if last_trace else None,
            "filters": f, "final": last_trace["final"]["title"] if last_trace and last_trace["final"] else None}


async def main(url):
    audio = {lang: tts_pcm(text) for lang, text in REQUESTS.items()}
    ok = True
    for provider in ("elevenlabs", "gnani"):
        for lang in REQUESTS:
            r = await one(url, provider, lang, audio[lang])
            good = bool(r.get("filters")) and r["filters"]["brand"] in ("Pacevo", "Urbanyx")
            ok &= good
            print("{} {:10} {} -> {} | {}".format("PASS" if good else "FAIL", provider, lang,
                                                 " ".join(r.get("words") or []), r.get("final") or r.get("error")))
    print("ALL PASS" if ok else "SOME FAILED")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:8080/ws/voice")
    ap.add_argument("--origin", default=ORIGIN)
    args = ap.parse_args()
    ORIGIN = args.origin
    asyncio.run(main(args.url))
