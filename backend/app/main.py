"""HTTP and WebSocket API for the web demo.

  GET  /health                 liveness
  GET  /api/status             which voice providers are configured (names only, never keys)
  POST /api/trace              run the scored agent word by word on a request, return every step
  GET  /api/requests           dev requests for replay (the backend may read dev.jsonl; the agent never does)
  GET  /api/results            benchmark numbers from outputs/
  WS   /ws/voice               microphone audio in, stable words and agent steps out
"""
import asyncio
import base64
import json
import logging
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .agent_bridge import ROOT, run_trace
from .settings import settings
from .voice.providers import PROVIDERS
from .voice.stabilizer import Stabilizer

log = logging.getLogger("agentx")
app = FastAPI(title="AgentX anticipatory shopping agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app" if settings.allow_vercel_previews else None,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class TraceIn(BaseModel):
    words: list[str] = Field(default_factory=list, max_length=80)
    text: str | None = None
    policy: str = "best"
    max_searches: int = 4


@app.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True}


@app.get("/api/status")
def status() -> dict[str, Any]:
    return {"voice": settings.configured(), "provider_order": settings.provider_order,
            "policies": ["best", "strict", "safe", "eager", "always", "never"]}


@app.post("/api/trace")
def trace(body: TraceIn) -> dict[str, Any]:
    words = body.words or (body.text or "").split()
    t0 = time.perf_counter()
    out = run_trace(words, body.policy, body.max_searches)
    out["server_ms"] = round(1000 * (time.perf_counter() - t0), 2)
    return out


def _read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


@app.get("/api/requests")
def requests(tag: str | None = None, limit: int = 300) -> list[dict]:
    rows = _read_jsonl(ROOT / "kit" / "dev.jsonl")
    if tag == "plain":
        rows = [r for r in rows if not r["tags"]]
    elif tag:
        rows = [r for r in rows if tag in r["tags"]]
    return [{"id": r["id"], "text": r["text"], "tags": r["tags"], "target": r["target"],
             "earliest": r["earliest"], "n": len(r["words"]), "filters": r["filters"]} for r in rows[:limit]]


@app.get("/api/results")
def results() -> dict[str, Any]:
    p = ROOT / "outputs" / "results.json"
    if not p.exists():
        raise HTTPException(404, "run tools/make_results.py first")
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ voice
@app.websocket("/ws/voice")
async def voice(ws: WebSocket) -> None:
    """Client frames: {"type":"hello","provider":"elevenlabs|gnani|auto","language":"en-IN|hi-IN",
    "policy":"best"}, {"type":"audio","b64":...}, {"type":"stop"}, {"type":"reset"}.
    Server frames: ready, transcript (stable words, partial tail), step (agent trace), error."""
    if not settings.origin_ok(ws.headers.get("origin")):
        await ws.close(code=4403)
        return
    await ws.accept()
    stab = Stabilizer()
    provider = None
    policy = "best"
    send_lock = asyncio.Lock()

    async def send(msg: dict) -> None:
        async with send_lock:
            await ws.send_text(json.dumps(msg, ensure_ascii=False))

    async def on_transcript(text: str, is_final: bool) -> None:
        upd = stab.final(text) if is_final else stab.partial(text)
        await send({"type": "transcript", "provider": provider.name if provider else None,
                    "final": is_final, "text": text, "stable": upd.stable, "new": upd.new_words,
                    "partial": upd.partial_tail, "rewind": upd.rewind})
        if upd.new_words or upd.rewind:
            result = await asyncio.to_thread(run_trace, upd.stable, policy, 4)
            await send({"type": "trace", "trace": result})

    async def on_error(msg: str) -> None:
        await send({"type": "error", "message": msg})

    async def open_provider(choice: str, language: str):
        order = [choice] if choice in PROVIDERS else (
            ["gnani"] + [p for p in settings.provider_order if p != "gnani"] if language == "hi-IN"
            else settings.provider_order)
        last_err = "no speech provider key is configured"
        for name in order:
            key = settings.key_for(name)
            if not key:
                continue
            kwargs = {"model": settings.gnani_model, "min_silence_ms": settings.gnani_min_silence_ms} \
                if name == "gnani" else {"model": settings.eleven_model}
            prov = PROVIDERS[name](key, language, on_transcript, on_error, **kwargs)
            try:
                await prov.start()
                return prov
            except Exception as e:  # failover to the next provider
                last_err = f"{name} unavailable: {type(e).__name__}"
                log.warning(last_err)
        raise RuntimeError(last_err)

    try:
        while True:
            msg = json.loads(await ws.receive_text())
            kind = msg.get("type")
            if kind == "hello":
                policy = msg.get("policy", "best")
                stab.reset()
                if provider:
                    await provider.close()
                try:
                    provider = await open_provider(msg.get("provider", "auto"), msg.get("language", "en-IN"))
                    await send({"type": "ready", "provider": provider.name, "language": provider.language})
                except Exception as e:
                    await send({"type": "error", "message": str(e), "fatal": True})
            elif kind == "audio" and provider is not None:
                try:
                    await provider.send_audio(base64.b64decode(msg.get("b64", "")))
                except Exception as e:
                    await send({"type": "error", "message": f"audio send failed: {type(e).__name__}"})
            elif kind == "stop" and provider is not None:
                with_ok = True
                try:
                    await provider.flush()
                except Exception:
                    with_ok = False
                await send({"type": "stopped", "flushed": with_ok})
            elif kind == "reset":
                stab.reset()
                await send({"type": "transcript", "stable": [], "new": [], "partial": [], "rewind": True})
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        if provider:
            await provider.close()
