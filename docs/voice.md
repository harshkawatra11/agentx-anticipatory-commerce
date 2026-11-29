# Voice input

The brief lists "a voice demo using any speech-to-text" as a stretch goal. The demo supports three
recognisers behind one path into the agent, and the scored agent is unchanged by any of them.

```
microphone (AudioWorklet, 16 kHz mono PCM16, 100 ms frames)
   -> /ws/voice on the backend
   -> ElevenLabs Scribe v2 Realtime  or  Gnani Vachana Prisma v3.0
   -> normaliser (Devanagari to Latin, brand names snapped to the catalogue)
   -> stabiliser (a word is released once it holds its place across two partials, or is final)
   -> the agent, replayed on the stable word list
   -> trace back to the page
```

The browser's own recogniser (Web Speech API, `en-IN` or `hi-IN`) works with no key and uses the
same stabilising rule in the page.

## Provider contracts

| | ElevenLabs Scribe v2 Realtime | Gnani Vachana Prisma |
|---|---|---|
| Endpoint | `wss://api.elevenlabs.io/v1/speech-to-text/realtime?model_id=scribe_v2_realtime&audio_format=pcm_16000&commit_strategy=vad&language_code=en` | `wss://api.vachana.ai/stt/v3/stream` |
| Auth | header `xi-api-key` | header `x-api-key-id` |
| Settings | query string | handshake headers: `language_code` (`en-IN`, `hi-IN`, or `en-IN,hi-IN` on `prisma-v3.0`), `model`, `format`, `x-sample-rate: 16000`, `x-min-silence-ms`, `x-vad-threshold` |
| Audio in | JSON `{"message_type": "input_audio_chunk", "audio_base_64", "commit", "sample_rate": 16000}` | binary frames of exactly 1024 bytes (32 ms) |
| Text out | `partial_transcript`, `committed_transcript` | `transcript` (final only, per speech segment) |
| End of turn | chunk with `"commit": true` | `{"type": "commit"}` after padding the last frame |
| Source | [ElevenLabs realtime STT reference](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime), read 29 Nov 2026 | SwasthyaGrid's working client (`backend/app/voice/gnani_stt.py` in that project), confirmed by the live probe below |

Failover: with `provider=auto`, Hindi goes to Gnani first and English to ElevenLabs first; a
provider without a key, or one that fails to connect, is skipped.

## What the live probe found

`backend/scripts/probe_voice.py` synthesises two requests with ElevenLabs text to speech, streams
them in real time through both recognisers, and runs the agent on the result
(`docs/probes/voice-probe.json`).

| Recogniser | Language | Raw transcript (before the normaliser) | Agent's reading |
|---|---|---|---|
| ElevenLabs | English | I need black **Pachevo** running shoes, size nine, under 4,000, please. | running shoes, black, 9, Pacevo, under ₹4,000 |
| ElevenLabs | Hinglish | **मुझे काला Urbanix** jacket **चाहिए** M size, **साढ़े 3,000 तक।** | jackets, black, M, Urbanyx, under ₹3,500 |
| Gnani | English | I need black **Pterchevo** running shoes, size nine, under four thousand, please. | running shoes, black, 9, Pacevo, under ₹4,000 |
| Gnani | Hinglish | **मुझे काला अर्बनिक्स जैकेट चाहिए, एम साइज़, साढ़े तीन हज़ार तक।** | jackets, black, M, Urbanyx, under ₹3,500 |

Three fixes came out of this run, each with tests in `backend/tests/test_backend.py`:

1. Recognisers misspell the catalogue's invented brand names. The normaliser replaces a word that
   sounds close to a catalogue brand (a spelling-folded, vowel-free comparison, threshold 0.72)
   with that brand, and never touches a word the agent already understands.
2. Hindi recognisers answer in Devanagari. Common shopping words (जैकेट, साइज़, हज़ार, साढ़े, तक,
   colours and numbers) are transliterated, and Devanagari digits become ASCII digits.
3. "साढ़े 3,000" (saadhe followed by a written number) means 3,500. The agent's number grammar now
   adds half of the leading unit in that case.

The complete transcript arrived 0.5 s (ElevenLabs) and 0.8 s (Gnani) after the end of speech on
4.5 s requests. ElevenLabs streams partial transcripts, so its words reach the agent while the
shopper is still talking; Gnani returns each segment when the speaker pauses, so its words arrive
in bursts. Recognition quality on real Indian voices in noisy rooms was not measured here; the
probe uses synthesised speech, and the README says so.

## Keys

Keys are read from `backend/.env` (ignored by git) or the host's secret store: `GNANI_API_KEY`,
`ELEVENLABS_API_KEY`. `/api/status` reports only whether each key is present. Without keys the
page shows a notice and typing, replay and browser speech keep working.
