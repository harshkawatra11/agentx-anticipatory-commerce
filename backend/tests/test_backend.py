"""Backend tests. No live provider is called: sockets are replaced with fakes."""
import asyncio
import base64
import json

import pytest
from fastapi.testclient import TestClient

from app import main
from app.agent_bridge import run_trace
from app.settings import Settings
from app.voice.normalise import normalise_text, normalise_token, snap_brand
from app.voice.providers import ElevenLabsProvider, FrameSplitter, GnaniProvider
from app.voice.stabilizer import Stabilizer, normalise_words

client = TestClient(main.app)


# ---------------------------------------------------------------- API
def test_health():
    assert client.get("/health").json() == {"ok": True}


def test_status_reports_names_not_keys():
    body = client.get("/api/status").json()
    assert set(body["voice"]) == {"gnani", "elevenlabs"}
    assert all(isinstance(v, bool) for v in body["voice"].values())
    assert "key" not in json.dumps(body).lower().replace("keys", "")


def test_trace_commits_after_resolved_correction():
    t = client.post("/api/trace", json={"text": "show me maroon size M, oops, XS Tanaro kurta max 1500 for a wedding"}).json()
    assert t["committed"]["product"]["product_id"] == "P0553"
    assert t["committed"]["at"] == 9
    assert t["final"]["product_id"] == "P0553"
    assert t["final_check"] == "verified"
    assert t["searches"] == 1
    assert len(t["steps"]) == 14


def test_trace_step_schema():
    t = client.post("/api/trace", json={"words": "black Pacevo running shoes size nine".split()}).json()
    step = t["steps"][-1]
    for key in ("t", "word", "filters", "count", "confidence", "hazards", "p_correction_ahead", "action",
                "mentions", "markers", "corrections", "pending", "candidates", "commit"):
        assert key in step
    assert set(step["filters"]) == {"category", "colour", "size", "brand", "max_price"}


def test_trace_empty_request():
    t = client.post("/api/trace", json={"words": []}).json()
    assert t["steps"] == [] and t["final"] is None and t["committed"] is None


def test_trace_unknown_policy_falls_back_to_best():
    t = client.post("/api/trace", json={"text": "black cap", "policy": "yolo"}).json()
    assert t["policy"] == "best"


def test_trace_strict_policy():
    text = "black Pacevo running shoes size 9 under 4000 please. actually size 10"
    t = client.post("/api/trace", json={"text": text, "policy": "strict"}).json()
    assert t["policy"] == "strict"
    assert len(t["steps"]) == len(text.split())
    assert t["final"]["size"] == "10"
    assert t["committed"] is None or t["committed"]["product"]["size"] == "10"


def test_status_lists_best_policy_first():
    assert client.get("/api/status").json()["policies"][0] == "best"


@pytest.mark.parametrize("limit", [1, 2, 3])
def test_trace_search_limit(limit):
    t = client.post("/api/trace", json={"text": "zzz qqq nothing matches here", "max_searches": limit}).json()
    assert t["searches"] <= limit


def test_trace_never_policy_never_commits():
    t = run_trace("show me maroon size M, oops, XS Tanaro kurta max 1500 for a wedding".split(), "never")
    assert t["committed"] is None and t["final"]["product_id"] == "P0553"


def test_requests_filter_by_tag():
    rows = client.get("/api/requests", params={"tag": "correction"}).json()
    assert rows and all("correction" in r["tags"] for r in rows)
    plain = client.get("/api/requests", params={"tag": "plain"}).json()
    assert plain and all(not r["tags"] for r in plain)


def test_results_endpoint():
    r = client.get("/api/results")
    assert r.status_code == 200
    assert r.json()["dev"]["best"]["summary"]["wrong_commits"] == 0


def test_cors_allows_vercel_preview():
    r = client.options("/api/trace", headers={"origin": "https://agentx.vercel.app",
                                              "access-control-request-method": "POST"})
    assert r.headers.get("access-control-allow-origin") == "https://agentx.vercel.app"


# ---------------------------------------------------------------- settings
def test_origin_rules():
    s = Settings()
    s.allowed_origins = ["http://localhost:3000"]
    s.allow_vercel_previews = True
    assert s.origin_ok("http://localhost:3000")
    assert s.origin_ok("https://x-y.vercel.app")
    assert not s.origin_ok("https://evil.example.com")
    assert s.origin_ok(None)


# ---------------------------------------------------------------- stabiliser
def test_stabiliser_releases_after_two_partials():
    st = Stabilizer()
    u = st.partial("black")
    assert u.new_words == []
    u = st.partial("black Pacevo")          # "black" held its place across two partials
    assert u.new_words == ["black"]
    u = st.partial("black Pacevo running")
    assert u.new_words == ["Pacevo"]
    u = st.partial("black Pacevo runner")   # the last word is still changing: never released
    assert u.new_words == [] and u.partial_tail == ["runner"]


def test_stabiliser_final_releases_everything():
    st = Stabilizer()
    st.partial("black Pace")
    u = st.final("black Pacevo running shoes.")
    assert u.stable == ["black", "Pacevo", "running", "shoes."]


def test_stabiliser_rewind_when_final_rewrites():
    st = Stabilizer()
    for p in ("black", "black Pacevo", "black Pacevo running", "black Pacevo running shoes"):
        st.partial(p)
    assert st.released[:1] == ["black"]
    u = st.final("block Pacevo running shoes")
    assert u.rewind and u.stable[0] == "block"


def test_stabiliser_segments_accumulate():
    st = Stabilizer()
    st.final("black Pacevo")
    u = st.final("running shoes")
    assert u.stable == ["black", "Pacevo", "running", "shoes"]


def test_normalise_drops_fillers_keeps_punctuation():
    assert normalise_words("um black, uh Pacevo .") == ["black,", "Pacevo."]


# ---------------------------------------------------------------- normaliser
@pytest.mark.parametrize("heard,brand", [
    ("Pachevo", "Pacevo"), ("Urbanix", "Urbanyx"), ("Strido", "Strydo"), ("Zentral", "Zentrail"),
    ("Loomsie", "Loomsy"), ("Tanaaro", "Tanaro"), ("अर्बनिक्स", "Urbanyx"),
    ("अर्बानिग्ज़", "Urbanyx"),  # heard live from Gnani
])
def test_snap_brand(heard, brand):
    assert snap_brand(heard) == brand


@pytest.mark.parametrize("word", ["under", "budget", "within", "wedding", "brother", "medium", "running",
                                  "shoes", "please", "thousand", "hazaar", "chahiye", "black", "navy"])
def test_common_words_never_snap(word):
    assert snap_brand(word) is None


@pytest.mark.parametrize("dev,latin", [
    ("जैकेट", "jacket"), ("काला", "kaala"),
    ("साढ़े", "saadhe"), ("हज़ार", "hazaar"),
    ("तक।", "tak."), ("एम", "M"), ("साइज़,", "size,"),
])
def test_devanagari_words(dev, latin):
    assert normalise_token(dev)[0] == latin


def test_misheard_saadhe():
    words = normalise_words("mujhe kaala Urbanyx jacket, M size, साथे 3,000 tak.")
    f = run_trace(words)["steps"][-1]["filters"]
    assert f["max_price"] == 3500


def test_devanagari_digits():
    assert normalise_token("३०००")[0] == "3000"


def test_normalise_text_reports_changes():
    words, notes = normalise_text("Pachevo जैकेट")
    assert words == ["Pacevo", "jacket"] and len(notes) == 2


def test_spoken_hinglish_reaches_the_right_reading():
    words = normalise_words("मुझे काला Urbanix jacket चाहिए M size, साढ़े 3,000 तक।")
    t = run_trace(words)
    f = t["steps"][-1]["filters"]
    assert (f["category"], f["colour"], f["size"], f["brand"], f["max_price"]) == ("jackets", "black", "M", "Urbanyx", 3500)


# ---------------------------------------------------------------- providers (fake sockets)
class FakeConn:
    def __init__(self, incoming):
        self.sent = []
        self.incoming = list(incoming)
        self.closed = False

    async def send(self, data):
        self.sent.append(data)

    async def close(self):
        self.closed = True

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self.incoming:
            raise StopAsyncIteration
        await asyncio.sleep(0)
        return self.incoming.pop(0)


def test_frame_splitter_exact_frames():
    fs = FrameSplitter(1024)
    frames = fs.feed(b"\x01" * 3200)
    assert [len(f) for f in frames] == [1024, 1024, 1024]
    frames = fs.feed(b"\x01" * 1000)
    assert [len(f) for f in frames] == [1024]
    tail = fs.pad_flush()
    assert len(tail) == 1024 and fs.pad_flush() is None


def test_gnani_headers_and_transcripts():
    got, captured = [], {}

    async def on_t(text, final):
        got.append((text, final))

    async def on_e(msg):
        got.append(("ERR", msg))

    conn = FakeConn([json.dumps({"type": "connected"}), json.dumps({"type": "transcript", "text": "kaala jacket"}),
                     json.dumps({"type": "error", "message": "bad"})])

    async def connect(url, headers):
        captured["url"], captured["headers"] = url, headers
        return conn

    async def go():
        p = GnaniProvider("KEY", "hi-IN", on_t, on_e, connect=connect)
        await p.start()
        await p.send_audio(b"\x00" * 3200)
        await p.flush()
        await asyncio.sleep(0.01)
        await p.close()
    asyncio.run(go())
    assert captured["url"].startswith("wss://api.vachana.ai/stt/v3/stream")
    assert captured["headers"]["x-api-key-id"] == "KEY"
    assert captured["headers"]["language_code"] == "hi-IN"
    assert captured["headers"]["x-sample-rate"] == "16000"
    binary = [m for m in conn.sent if isinstance(m, bytes)]
    assert all(len(m) == 1024 for m in binary) and len(binary) == 4
    assert json.loads(conn.sent[-1]) == {"type": "commit"}
    assert ("kaala jacket", True) in got and ("ERR", "bad") in got


def test_gnani_auto_language_uses_both_for_v3():
    p = GnaniProvider("K", "auto", None, None, model="prisma-v3.0")
    assert p.headers()["language_code"] == "en-IN,hi-IN"


def test_elevenlabs_url_auth_and_messages():
    got, captured = [], {}

    async def on_t(text, final):
        got.append((text, final))

    async def on_e(msg):
        got.append(("ERR", msg))

    conn = FakeConn([json.dumps({"message_type": "session_started", "session_id": "s"}),
                     json.dumps({"message_type": "partial_transcript", "text": "black Pace"}),
                     json.dumps({"message_type": "committed_transcript", "text": "black Pacevo"}),
                     json.dumps({"message_type": "quota_exceeded", "error": "no credit"})])

    async def connect(url, headers):
        captured["url"], captured["headers"] = url, headers
        return conn

    async def go():
        p = ElevenLabsProvider("KEY", "en-IN", on_t, on_e, connect=connect)
        await p.start()
        await p.send_audio(b"\x01\x02" * 1600)
        await p.flush()
        await asyncio.sleep(0.01)
        await p.close()
    asyncio.run(go())
    assert "model_id=scribe_v2_realtime" in captured["url"] and "audio_format=pcm_16000" in captured["url"]
    assert "language_code=en" in captured["url"]
    assert captured["headers"] == {"xi-api-key": "KEY"}
    first = json.loads(conn.sent[0])
    assert first["message_type"] == "input_audio_chunk" and first["sample_rate"] == 16000 and first["commit"] is False
    assert base64.b64decode(first["audio_base_64"]) == b"\x01\x02" * 1600
    assert json.loads(conn.sent[-1])["commit"] is True
    assert ("black Pace", False) in got and ("black Pacevo", True) in got
    assert any(g[0] == "ERR" and "quota_exceeded" in g[1] for g in got)


# ---------------------------------------------------------------- voice websocket
def test_voice_ws_without_keys_reports_error(monkeypatch):
    monkeypatch.setattr(main.settings, "gnani_api_key", "")
    monkeypatch.setattr(main.settings, "eleven_api_key", "")
    with client.websocket_connect("/ws/voice") as ws:
        ws.send_text(json.dumps({"type": "hello", "provider": "auto", "language": "en-IN"}))
        msg = json.loads(ws.receive_text())
        assert msg["type"] == "error" and msg["fatal"]


def test_voice_ws_rejects_foreign_origin():
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/voice", headers={"origin": "https://evil.example.com"}) as ws:
            ws.receive_text()


def test_voice_ws_end_to_end_with_fake_provider(monkeypatch):
    class FakeProvider:
        name = "fake"

        def __init__(self, key, language, on_t, on_e, **kw):
            self.on_t, self.language = on_t, language

        async def start(self):
            pass

        async def send_audio(self, pcm):
            await self.on_t("show me maroon size M, oops, XS Tanaro kurta", True)

        async def flush(self):
            pass

        async def close(self):
            pass

    monkeypatch.setitem(main.PROVIDERS, "elevenlabs", FakeProvider)
    monkeypatch.setattr(main.settings, "eleven_api_key", "K")
    with client.websocket_connect("/ws/voice") as ws:
        ws.send_text(json.dumps({"type": "hello", "provider": "elevenlabs", "language": "en-IN"}))
        assert json.loads(ws.receive_text())["type"] == "ready"
        ws.send_text(json.dumps({"type": "audio", "b64": base64.b64encode(b"\x00" * 10).decode()}))
        tr = json.loads(ws.receive_text())
        assert tr["type"] == "transcript" and tr["stable"][-1] == "kurta"
        trace = json.loads(ws.receive_text())
        assert trace["type"] == "trace"
        assert trace["trace"]["committed"]["product"]["product_id"] == "P0553"
