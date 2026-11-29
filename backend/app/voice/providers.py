"""Speech-to-text providers behind one small interface.

Both providers stream 16 kHz mono PCM16 audio over a WebSocket and call `on_transcript(text,
is_final)`. Gnani (Vachana Prisma) is the default for Hindi and Hinglish; ElevenLabs Scribe v2
Realtime is the default for English and is the one that streams partial transcripts, which is
what lets the agent hear words as they are spoken.

Wire contracts:
  Gnani      ported from SwasthyaGrid's working client (backend/app/voice/gnani_stt.py there):
             wss://api.vachana.ai/stt/v3/stream, settings in handshake headers, binary frames of
             exactly 1024 bytes, JSON events {"type": "transcript", "text": ...} (final only).
  ElevenLabs https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime :
             wss://api.elevenlabs.io/v1/speech-to-text/realtime?model_id=scribe_v2_realtime
             &audio_format=pcm_16000&commit_strategy=vad, header xi-api-key, client sends
             {"message_type": "input_audio_chunk", "audio_base_64", "commit", "sample_rate"},
             server sends partial_transcript / committed_transcript / error types.
"""
import asyncio
import base64
import contextlib
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import websockets

log = logging.getLogger("agentx.voice")

OnTranscript = Callable[[str, bool], Awaitable[None]]
OnError = Callable[[str], Awaitable[None]]
Connect = Callable[..., Awaitable[Any]]

GNANI_URL = "wss://api.vachana.ai/stt/v3/stream"
ELEVEN_URL = "wss://api.elevenlabs.io/v1/speech-to-text/realtime"
FRAME_BYTES = 1024
ELEVEN_ERRORS = {"error", "auth_error", "quota_exceeded", "commit_throttled", "unaccepted_terms",
                 "rate_limited", "queue_overflow", "resource_exhausted", "session_time_limit_exceeded",
                 "input_error", "invalid_request", "chunk_size_exceeded", "insufficient_audio_activity",
                 "transcriber_error"}


async def _default_connect(url: str, headers: dict[str, str]):
    return await websockets.connect(url, additional_headers=headers, max_size=None, open_timeout=8)


class FrameSplitter:
    """Re-chunks arbitrary PCM into exact frames (Gnani needs 1024-byte frames)."""

    def __init__(self, frame_bytes: int = FRAME_BYTES):
        self.n = frame_bytes
        self.carry = b""

    def feed(self, pcm: bytes) -> list[bytes]:
        buf = self.carry + pcm
        cut = len(buf) - len(buf) % self.n
        self.carry = buf[cut:]
        return [buf[i:i + self.n] for i in range(0, cut, self.n)]

    def pad_flush(self) -> bytes | None:
        if not self.carry:
            return None
        out = self.carry + b"\x00" * (self.n - len(self.carry))
        self.carry = b""
        return out


class Provider:
    name = "base"

    def __init__(self, api_key: str, language: str, on_transcript: OnTranscript, on_error: OnError,
                 connect: Connect = _default_connect):
        self.api_key, self.language = api_key, language
        self.on_transcript, self.on_error = on_transcript, on_error
        self._connect = connect
        self.conn = None
        self.task: asyncio.Task | None = None
        self.got_output = False

    async def start(self) -> None:
        raise NotImplementedError

    async def send_audio(self, pcm: bytes) -> None:
        raise NotImplementedError

    async def flush(self) -> None:
        raise NotImplementedError

    async def close(self) -> None:
        if self.task is not None:
            self.task.cancel()
        if self.conn is not None:
            with contextlib.suppress(Exception):
                await self.conn.close()
        self.conn = None


class GnaniProvider(Provider):
    name = "gnani"

    def __init__(self, *a, model: str = "prisma-v3.0", min_silence_ms: int = 250, **k):
        super().__init__(*a, **k)
        self.model, self.min_silence_ms = model, min_silence_ms
        self.splitter = FrameSplitter()

    def headers(self) -> dict[str, str]:
        lang = self.language
        if lang not in ("en-IN", "hi-IN"):
            lang = "en-IN,hi-IN" if self.model == "prisma-v3.0" else "hi-IN"
        return {"x-api-key-id": self.api_key, "language_code": lang, "model": self.model,
                "format": "verbatim", "x-sample-rate": "16000", "x-idle-timeout-sec": "120",
                "x-min-silence-ms": str(self.min_silence_ms), "x-vad-threshold": "0.5"}

    async def start(self) -> None:
        self.conn = await self._connect(GNANI_URL, self.headers())
        self.task = asyncio.create_task(self._recv())

    async def _recv(self) -> None:
        try:
            async for raw in self.conn:
                if isinstance(raw, bytes):
                    continue
                try:
                    ev = json.loads(raw)
                except ValueError:
                    continue
                kind = ev.get("type")
                if kind == "transcript" and ev.get("text"):
                    self.got_output = True
                    await self.on_transcript(str(ev["text"]), True)
                elif kind == "error":
                    await self.on_error(str(ev.get("message") or "gnani error"))
        except asyncio.CancelledError:
            raise
        except Exception as e:  # socket closed
            log.info("gnani socket ended: %s", e)

    async def send_audio(self, pcm: bytes) -> None:
        for frame in self.splitter.feed(pcm):
            await self.conn.send(frame)

    async def flush(self) -> None:
        frame = self.splitter.pad_flush()
        if frame:
            await self.conn.send(frame)
        await self.conn.send(json.dumps({"type": "commit"}))


class ElevenLabsProvider(Provider):
    name = "elevenlabs"

    def __init__(self, *a, model: str = "scribe_v2_realtime", **k):
        super().__init__(*a, **k)
        self.model = model

    def url(self) -> str:
        lang = {"en-IN": "en", "hi-IN": "hi"}.get(self.language, "")
        q = f"model_id={self.model}&audio_format=pcm_16000&commit_strategy=vad"
        if lang:
            q += "&language_code=" + lang
        return f"{ELEVEN_URL}?{q}"

    async def start(self) -> None:
        self.conn = await self._connect(self.url(), {"xi-api-key": self.api_key})
        self.task = asyncio.create_task(self._recv())

    async def _recv(self) -> None:
        try:
            async for raw in self.conn:
                if isinstance(raw, bytes):
                    continue
                try:
                    ev = json.loads(raw)
                except ValueError:
                    continue
                kind = ev.get("message_type")
                if kind == "partial_transcript":
                    if ev.get("text"):
                        self.got_output = True
                        await self.on_transcript(str(ev["text"]), False)
                elif kind in ("committed_transcript", "committed_transcript_with_timestamps"):
                    if ev.get("text"):
                        self.got_output = True
                        await self.on_transcript(str(ev["text"]), True)
                elif kind in ELEVEN_ERRORS:
                    await self.on_error("{}: {}".format(kind, ev.get("error") or ""))
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.info("elevenlabs socket ended: %s", e)

    def chunk(self, pcm: bytes, commit: bool = False) -> str:
        return json.dumps({"message_type": "input_audio_chunk",
                           "audio_base_64": base64.b64encode(pcm).decode("ascii"),
                           "commit": commit, "sample_rate": 16000})

    async def send_audio(self, pcm: bytes) -> None:
        await self.conn.send(self.chunk(pcm))

    async def flush(self) -> None:
        # 100 ms of silence carrying commit=true closes the current segment
        await self.conn.send(self.chunk(b"\x00" * 3200, commit=True))


PROVIDERS = {"gnani": GnaniProvider, "elevenlabs": ElevenLabsProvider}
