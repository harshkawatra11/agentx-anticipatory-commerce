<div align="center">

# Anticipatory Shopping Agent

*Read the request one word at a time, find the product before the shopper finishes, and show it once the catalogue leaves only one.*

[![Live demo](https://img.shields.io/badge/Live_demo-agentx--anticipatory--commerce.vercel.app-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://agentx-anticipatory-commerce.vercel.app)
[![Cloud Run](https://img.shields.io/badge/Agent_API-Cloud_Run_Mumbai_(asia--south1)-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white)](https://agentx-api-71548078115.asia-south1.run.app/health)
[![Score](https://img.shields.io/badge/dev_score-43.9_(baseline_20.0)-f5b544?style=for-the-badge)](#results)
[![Wrong commits](https://img.shields.io/badge/wrong_commits-0_of_300-19b98c?style=for-the-badge)](#results)
[![Tests](https://img.shields.io/badge/tests-511_passing-19b98c?style=for-the-badge&logo=pytest&logoColor=white)](#testing-and-evaluation)
[![License](https://img.shields.io/badge/license-MIT-93691f?style=for-the-badge)](LICENSE)

[![Python](https://img.shields.io/badge/agent-Python_3.9+_standard_library-3776AB?style=for-the-badge&logo=python&logoColor=white)](agent.py)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js_16-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org)
[![React](https://img.shields.io/badge/React_19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev)
[![ElevenLabs](https://img.shields.io/badge/ElevenLabs-Scribe_v2_Realtime-111111?style=for-the-badge)](https://elevenlabs.io)
[![Gnani](https://img.shields.io/badge/Gnani-Prisma_v3.0-5b8def?style=for-the-badge)](https://www.gnani.ai)

[Submission](#the-submission-at-a-glance) &middot;
[Run agent.py](#run-the-scored-agent-agentpy) &middot;
[The problem](#the-problem) &middot;
[The loop](#the-loop) &middot;
[Results](#results) &middot;
[Architecture](#architecture) &middot;
[The stack](#a-map-of-the-stack) &middot;
[Agent deep dive](#the-agent-deep-dive) &middot;
[Indian speech](#how-it-reads-indian-shoppers) &middot;
[Voice](#voice-deep-dive) &middot;
[Web demo](#web-demo-feature-tour) &middot;
[New 2,000-request evaluation](#independent-evaluation-2000-new-requests) &middot;
[Testing](#testing-and-evaluation) &middot;
[Deploy](#deployed-environments) &middot;
[Run it](#running-it-locally) &middot;
[Limitations](#known-limitations)

</div>

---

Techfest IIT Bombay 2026-27, **AgentX: The Agentic Commerce Challenge**, Challenge 1, Anticipatory Commerce.
Harsh Kawatra, Delhi Technological University (Team IdeaForge, solo).

## The submission at a glance

| Deliverable | Where |
|---|---|
| The scored agent | [`agent.py`](agent.py): one file, Python 3.9 or later, standard library only, run unchanged by the organisers' `kit/evaluate.py` |
| Outputs on the public dev set | [`outputs/dev_results.jsonl`](outputs/dev_results.jsonl) (one line per request, written by the official scorer) and [`outputs/dev_summary.txt`](outputs/dev_summary.txt) |
| Abstract (500 words at most) | [`docs/AgentX_Abstract_TeamIdeaForge.pdf`](docs/AgentX_Abstract_TeamIdeaForge.pdf), one A4 page, 500 counted words |
| Live demo | https://agentx-anticipatory-commerce.vercel.app (web) and https://agentx-api-71548078115.asia-south1.run.app/health (agent and voice API) |
| Every number in this README | produced by scripts in [`tools/`](tools/) from the organisers' data; nothing is typed by hand |

The hidden run needs only `agent.py`. It reads `catalogue.csv` through the kit's own `search.load_catalogue()` and never opens `dev.jsonl` or any other test file.

## Run the scored agent (agent.py)

**`agent.py` is the only file the organisers need.** It sits at the root of this repository. It holds the `Agent` class the kit expects (`start`, `observe`, `finish`), uses only the Python standard library (3.9 or later), and needs nothing installed.

**1. Get the code.** Clone the repository, or unzip `agentx-anticipatory-commerce_code.zip` from the submission folder:

```bash
git clone https://github.com/harshkawatra11/agentx-anticipatory-commerce.git
cd agentx-anticipatory-commerce
```

**2. Score it with the organisers' own scorer.** `kit/` holds the starter kit unmodified (checksums in `kit/CHECKSUMS.txt`). Run from inside `kit/`:

```bash
cd kit
python evaluate.py --agent ../agent.py                        # the public dev set (kit/dev.jsonl)
python evaluate.py --agent ../agent.py --data hidden.jsonl    # any other request file in the same format
python evaluate.py --agent ../agent.py --log results.jsonl    # also write one line per request
```

Expected output on the dev set (the start of `outputs/dev_summary.txt`; latency depends on the machine):

```
agent               ../agent.py
requests            300   (dev.jsonl)
accuracy            1.000   (baseline 0.527)
wrong commits       0 in 0 requests
earliness           0.97 words before the end (6.5% of the request, best possible 16.3%)
searches/request    1.00   (wasted 0.00)
latency             0.18 ms/word, p95 0.51 ms
SCORE               43.9   (baseline 20.0)
```

**On Windows**, keep the relative path `../agent.py` and run from inside `kit/`. `evaluate.py` splits the `--agent` argument on `:` (for `file.py:ClassName`), so an absolute path such as `C:/Users/you/agentx/agent.py` breaks it.

**Where the catalogue comes from.** The agent reads `catalogue.csv` through the kit's own `search.load_catalogue()` (the kit folder is on the path when `evaluate.py` runs), builds its vocabulary and counting table once, and looks products up only through the counted `tools.search`. It never opens `dev.jsonl` or any other request file.

**Settings (optional).** With no settings the agent runs the submitted rule; the numbers above use the defaults.

| Environment variable | Default | Effect |
|---|---|---|
| `AGENTX_POLICY` | `best` | The commit rule. `strict` waits longer after a closing phrase (fewer wrong commits on late corrections, 41.3 on dev); `safe`, `eager`, `always` and `never` are reference rules |
| `AGENTX_MAX_SEARCHES` | `4` | The most searches the agent makes per request (the stretch goal "a tunable limit on wasted searches") |

```bash
AGENTX_POLICY=strict python evaluate.py --agent ../agent.py      # bash
$env:AGENTX_POLICY="strict"; python evaluate.py --agent ../agent.py   # PowerShell
```

**Calling it from your own harness** works the same way as in `evaluate.py`:

```python
import sys
sys.path.insert(0, "kit")                 # so the agent finds search.py and catalogue.csv
from evaluate import Tools
from agent import Agent

agent = Agent(Tools())
agent.start("r1")
for word in "black Pacevo running shoes size nine under four thousand please".split():
    out = agent.observe(word)             # {"filters": ..., "confidence": ..., "commit": "P0063" once shown}
print(agent.finish())                     # the final product id
```

## The problem

A shopper asking for "black running shoes, size nine, under four thousand" has usually decided by the word "nine". The challenge asks an agent to notice that moment: predict the five filters (category, colour, size, budget, brand) after every word, show a product as early as it safely can, and still be right when the request ends.

The organisers' formula makes this a question of trust, not of guessing well:

| Outcome for one request | Points |
|---|---|
| Final answer right | `0.4 + 0.6 × earliness` (earliness is the share of the request still to come at the commit) |
| Every wrong commit along the way | `−1.0` |

The earliest possible commit earns at most 0.6 extra, and one wrong commit costs 1.0. Committing early with a chance `p` of being right pays only when `(1 − p) < 0.6e / (1 + 0.6e)`. With a typical earliness `e` of 0.2 that means a risk below about 10.7%. At an earliness of 0.15 an early commit pays only below 8.3% risk, so **a guess that is right nine times in ten loses points there.** The skill being scored is knowing when an early answer can be trusted.

## The loop

```mermaid
flowchart LR
  W[Word arrives<br/>observe&#40;word&#41;] --> P[Parser<br/>five filters, corrections,<br/>Indian numbers, Hinglish]
  P --> B[Belief<br/>unsettled slot = any value]
  B --> C{Certificate<br/>exactly one product<br/>fits every ending?}
  C -- no --> O[Report filters<br/>and confidence]
  C -- yes --> R{Correction risk<br/>measured on dev<br/>is zero?}
  R -- no --> O
  R -- yes --> S[One counted search<br/>commit the product]
  S --> O
  O --> W
  O -. request ends .-> F[finish&#40;&#41;<br/>re-read the whole request<br/>keep the commit or search once]
```

1. **The shopper speaks or types.** Words reach the agent one at a time through `observe(word)`.
2. **The parser reads the filters** from everything said so far, including corrections ("black, no wait, white"), Indian number styles ("forty five hundred", "1.5k", "saadhe teen hazaar") and Hinglish.
3. **The catalogue certifies.** Anything not yet settled counts as any value. If exactly one product fits every way the sentence could still finish, the product is pinned.
4. **The agent commits** once the request is past the point where shoppers correct themselves, with one counted search to fetch the product.
5. **The final check** (`finish()`) re-reads the whole request. The commit is kept with no new search if it still matches; otherwise one search runs on the full reading.

## Results

<!-- RESULTS START -->
| On the public dev set (300 requests) | This agent | Kit baseline |
|---|---|---|
| **Score** (organisers' formula) | **43.9** | 20.0 |
| Accuracy of the final answer | 100.0% | 52.7% |
| Wrong commits | **0** | 0 |
| Earliness (share of the request still to come at the commit) | 6.6% | 0.0% |
| Best possible earliness (oracle) | 16.3% | 16.3% |
| Searches per request | 1.00 | 1.53 |
| Agent time per word (evaluate.py) | 0.18 ms mean, 0.51 ms p95 | |

The latency row was measured on mains power. On battery the same code reads 0.30 to 0.40 ms mean and 0.78 to 0.88 ms p95 on the same laptop, so `outputs/results.json` and the Benchmark page, which were regenerated on battery, show the higher figure. Both are under 1 ms per word.

Score ceiling if every request were committed at its oracle word with one search: 49.8.

| By tag | n | Accuracy | Wrong commits | Earliness | Score | Baseline score |
|---|---|---|---|---|---|---|
| plain | 177 | 100.0% | 0 | 4.7% | 42.8 | 21.2 |
| correction | 55 | 100.0% | 0 | 10.8% | 46.5 | 17.8 |
| late constraint | 50 | 100.0% | 0 | 10.1% | 46.1 | 16.7 |
| code mixed | 25 | 100.0% | 0 | 4.9% | 42.9 | 18.6 |

| Commit policy | Score | Accuracy | Wrong commits | Earliness |
|---|---|---|---|---|
| best (submitted) | 43.9 | 100.0% | 0 | 6.6% |
| safe | 44.0 | 100.0% | 0 | 6.6% |
| eager (option) | 46.7 | 100.0% | 6 | 14.6% |
| commit at one product left | 42.4 | 100.0% | 21 | 15.8% |
| wait for the end | 40.0 | 100.0% | 0 | 0.0% |

| Synthetic stress (tools/synth.py) | n | Score | Accuracy | Wrong commits | Eager policy wrong commits |
|---|---|---|---|---|---|
| phrasing from dev | 5,000 | 45.4 | 100.00% | 0 | 80 |
| phrasing not in dev | 5,000 | 44.9 | 100.00% | 0 | 79 |
| adversarial wording (ranges, minimums, negation, new markers) | 5,000 | 46.0 | 100.00% | 0 | 236 |
| structures dev never has (second correction, correction after a closing cue) | 1,000 | 35.1 | 98.80% | 89 | 223 |

| Synonyms removed from the lexicon | Mean accuracy | Wrong commits (worst of 3 seeds) | Mean earliness |
|---|---|---|---|
| 0% | 100.0% | 0 | 6.6% |
| 10% | 100.0% | 0 | 6.3% |
| 25% | 95.9% | 0 | 5.3% |
| 50% | 95.0% | 0 | 4.6% |

| Correction risk when one product is left (dev, tools/risk_table.py) | Commits | Later made wrong | Risk |
|---|---|---|---|
| after a closing or late-constraint cue, or a resolved correction | 65 | 0 | 0.0% |
| some filters still unnamed | 94 | 6 | 6.4% |
| every filter already named | 58 | 15 | 25.9% |
<!-- RESULTS END -->

Every number above is produced by scripts in this repository: `kit/evaluate.py` (the organisers' scorer, unmodified) writes `outputs/dev_results.jsonl` and `outputs/dev_summary.txt`; `tools/make_results.py` writes `outputs/results.json`; `tools/readme_tables.py` writes these tables. Reproduce all of it with the three commands under [Testing and evaluation](#testing-and-evaluation).

## Independent evaluation: 2,000 new requests

The numbers above come from dev and from `tools/synth.py`, the generator the agent was built against. On 5 Dec 2026 two new banks were written with no shared phrasing or code (`tools/robust_eval.py`, files in `eval/`, full write-up in [`docs/robust-eval.md`](docs/robust-eval.md)). The first run was made on the code as submitted, before any fix.

```mermaid
xychart-beta
    title "Robust 1,000: accuracy (%) on 30 Nov (first bar) and now (second bar)"
    x-axis [plain, correction, late, hinglish, speech, distractor, refusal, range]
    y-axis "accuracy %" 85 --> 100
    bar [96.7, 98.6, 98.5, 100, 97.0, 88.8, 95.0, 100]
    bar [100, 100, 100, 100, 100, 100, 100, 100]
```

| Robust 1,000 | Score | Accuracy | Wrong commits | Outside the 30 trap requests |
|---|---:|---:|---:|---:|
| As submitted, 30 Nov | 40.5 | 97.1% | 17 | 3 |
| **Now (6 Dec)** | **42.3** | **100.0%** | **11** | **0** |
| `strict` option | 41.4 | 100.0% | 0 | 0 |

Every miss was a parser gap: "no higher than", "lower than" read as track lowers, "2500 or below" read as an alternative, "the sale ends at 9 pm" read as size 9, "I already own a bag" read as a backpack, "um" inside a budget. Each is fixed and pinned by a test in `tests/test_robust_eval.py`.

**The late-correction bank** is 1,000 requests that end with a correction after the request sounded finished ("...please. ugh, brown") or with a second correction; 709 use correction words no list in the agent contains. It measures the risk the commit rule carries outside what dev covers:

| Late-correction bank | Wrong commits | Final answer right |
|---|---:|---:|
| commit rule as of 30 Nov | 281 | 100% |
| 5 Dec: also wait on an unknown word or a full stop | 251 | 100% |
| **6 Dec: also wait after a clause-ending comma or a word that announces another filter** | **211** | **100%** |
| `strict` (6 Dec): and only on the word after the cue, never on "the", "for", "if" | 53 | 100% |

```mermaid
xychart-beta
    title "Dev score by commit rule: floor 40.0, ceiling 49.8"
    x-axis ["wait for end", "submitted", "eager (6 wrong)", "oracle"]
    y-axis "score" 35 --> 52
    bar [40.0, 43.9, 46.7, 49.8]
```

The ceiling of 49.8 commits at the exact word after which nothing changes, which needs knowing that no correction is coming. Every point above 44 comes from committing before the shopper signals they are done. The eager rule gets 46.7 on dev with 6 wrong commits, and 45.7 on the robust 1,000 with 35, 17 of them on ordinary requests. Under the hard rule of no wrong commits on dev, 43.9 is the best rule found.

### The external stress suite (6 Dec 2026)

An outside review then ran 10,000 more requests through the organisers' unchanged `evaluate.py`. Every miss it reported was fixed and pinned by a test (full list in [`docs/robust-eval.md`](docs/robust-eval.md)).

```mermaid
xychart-beta
    title "External suite accuracy (%): 30 Nov, 5 Dec, 6 Dec"
    x-axis ["held 4,000", "edge 1,900"]
    y-axis "accuracy %" 85 --> 100
    bar [91.8, 89.5]
    bar [98.8, 89.5]
    bar [99.9, 100]
```

| External suite | 5 Dec | **6 Dec (`best`)** | 6 Dec (`strict`) |
|---|---|---|---|
| held-out phrasings, 4,000 | 98.8%, 310 wrong-commit requests | **99.9%, 259** | 99.9%, 129 |
| mixed, 2,450 | 98.2%, 155 | **99.7%, 120** | 99.8%, 87 |
| dev-like with one new phrase, 1,650 | 100%, 0 | **100%, 0** | 100%, 0 |
| 19 edge batteries, 1,900 (two seeds) | 89.5%, 80 | **100%, 0** | 100%, 0 |

The remaining wrong commits are all corrections after the request sounded finished, or second corrections; dev has none. `AGENTX_POLICY=strict` halves them at 2.6 points of dev earliness.

### Finals blind bank (600 requests)

On 14 Dec 2026 a further bank of 600 requests was written by `tools/finals_eval.py` (seed 20261216, file `eval/finals_blind.jsonl`), independent of the earlier generators. The first run was made before any fix; the fixes were then made after reading its misses, so only the first run is a result on unseen requests. The baseline scores 22.2 at 56.3% accuracy.

| Finals blind, 600 | Score | Accuracy | Wrong commits |
|---|---:|---:|---:|
| First run, `best` | 37.1 | 97.5% | 16 |
| First run, `strict` | 37.7 | 97.5% | 12 |
| After the fixes, `best` | 38.0 | 99.7% | 16 |
| After the fixes, `strict` | 38.5 | 99.7% | 12 |

All wrong commits are in the 60 trap requests (a correction after a closing phrase, two corrections, or a correction after a late constraint). Tables by tag are in [`docs/robust-eval.md`](docs/robust-eval.md).

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[Next.js 16 demo<br/>Live agent, Benchmark, How it works]
    MIC[AudioWorklet<br/>16 kHz PCM16]
    WSR[Web Speech API<br/>no key]
  end
  subgraph Vercel
    VW[agentx-anticipatory-commerce.vercel.app]
    TR[(Stored traces<br/>web/public/traces)]
  end
  subgraph CloudRun[Google Cloud Run, asia-south1]
    API[FastAPI<br/>/api/trace, /api/requests, /api/results]
    WS[/ws/voice/]
    NORM[Normaliser<br/>Devanagari, brand snapping]
    STAB[Stabiliser<br/>word held across two partials]
    AG[agent.py<br/>the scored agent, unchanged]
  end
  EL[[ElevenLabs<br/>Scribe v2 Realtime]]
  GN[[Gnani Vachana<br/>Prisma v3.0]]
  SM[(Secret Manager<br/>two speech keys)]
  UI --> VW
  VW -- fetch --> API --> AG
  VW -. backend asleep .-> TR
  MIC -- WebSocket --> WS
  WS --> EL & GN
  EL & GN --> NORM --> STAB --> AG
  WSR --> STAB
  SM -.-> WS
```

Principles that hold across every part:

- **The scored agent is the same file everywhere.** The backend imports `agent.py` as it is; the demo, the voice path and the official scorer all run identical code.
- **The catalogue decides, never a model.** No language model sits in the scored path. A commit happens only when counting the catalogue leaves one product.
- **Unknown means open.** A word the agent does not understand leaves its slot open, which can delay a commit. It is no guarantee: a correction the agent did not see coming can still make an early commit wrong (see [Known limitations](#known-limitations)).
- **Every product id comes from a counted search.** The offline table the agent counts with holds attributes and prices, never ids.
- **The demo never goes blank.** When the Cloud Run instance is asleep, replays come from stored traces exported by the same agent. The Strict toggle is the exception: it has no stored traces and runs live only.

## A map of the stack

Every branch below is a real dependency or file in this repository.

```mermaid
mindmap
  root((Anticipatory agent))
    Scored agent
      agent.py, one file
      Python 3.9+, standard library
      Parser
        numbers, ranges, minimums
        corrections, negation
        Hinglish, Devanagari digits
      Certificate
        offline attribute table
      Correction risk
        constants measured on dev
      Crash shield
    Evidence
      kit/evaluate.py, unmodified
      tools/synth.py
        15,000 stress requests
      tools/sweep_policy.py
      tools/risk_table.py
      420 unittest cases
      tools/robust_eval.py
        2,000 new requests
    Backend
      FastAPI, uvicorn
      Pydantic v2
      websockets
      Voice
        ElevenLabs Scribe v2 Realtime
        Gnani Prisma v3.0
        normaliser, stabiliser
    Web
      Next.js 16, React 19
      TypeScript 5
      Tailwind CSS 4
      recharts
      framer-motion
      Vitest, Playwright
    Infra
      Google Cloud Run, Mumbai
      Cloud Build, Artifact Registry
      Secret Manager
      Vercel
      GitHub Actions
```

## Technology cards

| Technology | Role here | Where |
|---|---|---|
| Python standard library | The whole scored agent: tokeniser, parser, certificate, policy, crash shield | [`agent.py`](agent.py) |
| Organisers' starter kit | Catalogue (1,074 products, 18 brands, 16 categories, 16 colours), 300 dev requests, the scorer and `search.py`, unmodified and checksummed | [`kit/`](kit/) |
| `unittest` | 420 agent tests that need nothing installed, so they run on the kit's own Python | [`tests/`](tests/) |
| Synthetic request generator | Stress banks built like dev over the real catalogue: seen wording, unseen wording, adversarial traps, unseen structures | [`tools/synth.py`](tools/synth.py) |
| Policy sweep and risk table | Measure which commit rules stay at zero wrong commits, and the correction risk constants the agent stores | [`tools/sweep_policy.py`](tools/sweep_policy.py), [`tools/risk_table.py`](tools/risk_table.py) |
| FastAPI, Pydantic v2, uvicorn | Trace API for the demo, the voice WebSocket, status and results endpoints | [`backend/app/main.py`](backend/app/main.py), [`backend/app/agent_bridge.py`](backend/app/agent_bridge.py) |
| ElevenLabs Scribe v2 Realtime | English speech to text with partial transcripts, so words reach the agent while the shopper is still talking | [`backend/app/voice/providers.py`](backend/app/voice/providers.py) |
| Gnani Vachana Prisma v3.0 | Hindi and Hinglish speech to text (`en-IN,hi-IN`), exact 1024-byte binary frames | [`backend/app/voice/providers.py`](backend/app/voice/providers.py) |
| Normaliser | Devanagari to Latin, Devanagari digits to ASCII, misheard brand names snapped back to the catalogue | [`backend/app/voice/normalise.py`](backend/app/voice/normalise.py) |
| Stabiliser | Releases a word only once it has held its place across two partial transcripts | [`backend/app/voice/stabilizer.py`](backend/app/voice/stabilizer.py) |
| Next.js 16, React 19, TypeScript 5 | Three pages: Live agent, Benchmark, How it works | [`web/src/app/`](web/src/app/) |
| Tailwind CSS 4, framer-motion, lucide-react | Dark and light theme, word tape motion, icons | [`web/src/app/globals.css`](web/src/app/globals.css), [`web/src/components/`](web/src/components/) |
| recharts | Catalogue narrowing chart, earliness histogram, vocabulary ablation chart | [`web/src/components/live/CandidateChart.tsx`](web/src/components/live/CandidateChart.tsx), [`web/src/components/bench/Benchmark.tsx`](web/src/components/bench/Benchmark.tsx) |
| Vitest, Testing Library, Playwright | 24 unit tests and 6 browser tests | [`web/src/**/*.test.ts*`](web/src/), [`web/e2e/app.spec.ts`](web/e2e/app.spec.ts) |
| Google Cloud Run, Cloud Build, Artifact Registry, Secret Manager | The agent and voice API in Mumbai, scale to zero, keys never in the image | [`deploy/cloudrun.sh`](deploy/cloudrun.sh), [`deploy/cloudbuild.yaml`](deploy/cloudbuild.yaml), [`backend/Dockerfile`](backend/Dockerfile) |
| Vercel | The web demo, deployed from `web/` | [`web/`](web/) |
| GitHub Actions | Agent tests and the official scorer on Python 3.9 and 3.12, backend lint and tests, web lint, typecheck, tests and build | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |

## What is in this repository

| Part | Location | Port | Role |
|---|---|---|---|
| Scored agent | `agent.py` | none | The only file the organisers' run needs |
| Organisers' kit | `kit/` | none | Catalogue, dev set, scorer, search; unmodified, with `CHECKSUMS.txt` |
| Agent tests | `tests/` | none | 420 tests, standard library only |
| Independent evaluation | `eval/` | none | 1,000 robust requests and 1,000 late corrections, built by `tools/robust_eval.py`; 600 finals blind requests, built by `tools/finals_eval.py` |
| Evidence tools | `tools/` | none | Stress generator, policy sweep, risk table, results and README tables, trace export |
| Outputs | `outputs/` | none | Official scorer output on dev, `results.json`, policy choice |
| Backend | `backend/` | 8080 | FastAPI: trace API, voice WebSocket, provider clients; 61 tests |
| Web demo | `web/` | 3000 | Next.js: Live agent, Benchmark, How it works; 24 unit and 6 browser tests |
| Docs | `docs/` | none | Abstract PDF, architecture note, voice, cost and scale, live voice probe, build log, screenshots |
| Deploy | `deploy/`, `docker-compose.yml` | none | Cloud Run script and Cloud Build config; one-command local run |

## The agent, deep dive

### One word, end to end

```mermaid
sequenceDiagram
  participant K as kit/evaluate.py
  participant A as Agent.observe
  participant P as Parser
  participant C as Certificate
  participant G as Policy
  participant S as tools.search (counted)

  K->>A: observe("XS")
  A->>P: parse(words so far)
  P-->>A: Reading: mentions, markers, open phrases, safe cue
  A->>A: belief = settled values, any value elsewhere
  A->>C: count products consistent with the belief
  C-->>A: 1 product
  A->>G: correction resolved? safe cue heard? risk?
  G-->>A: allowed, risk 0.0
  A->>S: one search with the settled filters
  S-->>A: product id
  A-->>K: {"filters": ..., "confidence": 1.0, "commit": "P0553"}
  Note over K,A: later words only update the reading;<br/>finish() re-checks the commit against the full request
```

### The parser

The parser re-reads the whole request after every word (requests are short, so this costs a fraction of a millisecond) and returns a `Reading`: every slot mention with its span and tier, every correction marker, every phrase that may still grow, and whether a closing or late-constraint cue has been heard.

| Part | What it does |
|---|---|
| Tokeniser (`Token`) | Lowercases, strips punctuation but remembers it as a boundary, maps Devanagari digits and the danda, reads `₹4,500`, `4.5k`, `4,500/-`, `2-3k` |
| Number grammar (`parse_number`) | English and Hindi number words, `saadhe`, `dhai`, `sawa`, `paune`, lakhs and thousands, "forty five hundred", and an open end when a number may still grow |
| Number classifier (`_classify_number`) | Decides whether a number is a size, a budget maximum, a minimum, or neither, from cues on both sides ("under", "tak", "se kam", "not less than", "and above") |
| Lexicon matcher | Category, colour and brand words built from the catalogue at start-up, plus synonym tables in two tiers |
| Correction markers | "no", "oops", "sorry", "I mean", "scratch that", "nahi", "matlab", "galat" and more open a window; the later value wins and nothing commits while it is open |
| Negation | "not black", "anything but red", "black nahi chahiye" exclude a value; they never set it |
| Safe cues | Closing and late-constraint phrases ("for my brother", "if you have it", "also,", "chahiye") mark the zone where dev shows no later correction |

**Two tiers.** Tier A words are unambiguous in this catalogue and can certify a commit. Tier B words ("pants", "trainers", a cue-less number, "L/XL") help the final answer but never a commit.

### The certificate

The agent builds an offline table of attributes and prices at start-up (no product ids). After every word it turns the reading into a belief: settled slots take their value, and anything unsettled (an unsaid filter, a half-spoken price, a value right after a word that may open a correction) becomes a wildcard. It then counts the products in the table consistent with that belief.

The certificate holds when the count is one. Because every unsettled slot is a wildcard, the count can only be one if every way the sentence could still finish leads to the same product, as far as the words heard so far allow.

### Correction risk, measured not guessed

A certificate is about the words so far. A shopper can still correct a filter after the product is pinned ("size 8 UK, sorry, size 7 UK"). `tools/risk_table.py` replays dev with a commit at the first moment one product is left and counts how often a later correction made it wrong:

| When one product is left and | Commits | Later made wrong | Risk |
|---|---:|---:|---:|
| a closing or late-constraint cue was heard, or a correction was resolved | 65 | 0 | 0.0% |
| some filters are still unnamed | 94 | 6 | 6.4% |
| every filter is already named | 58 | 15 | 25.9% |

These three rates are stored as constants in `agent.py` (`RISK_PAST_ZONE`, `RISK_SLOTS_LEFT`, `RISK_ALL_SLOTS_SAID`). The agent never reads data while it runs. Confidence is `1 / consistent products × (1 − correction risk)`, reported after every word, and the agent commits when it reaches 1.0.

### The commit policy, chosen by a sweep

| Policy | Rule | Status |
|---|---|---|
| `best` | `safe`, and inside the zone also wait while the last word ends a sentence or a clause, announces another filter, or is a word the parser has no reading for | **Submitted** |
| `safe` | Commit only in the zone measured at 0% risk | The 30 Nov rule |
| `strict` | `best`, plus: commit only on the word after the cue, never on "the", "for", "if" | Option, `AGENTX_POLICY=strict`: about half the late-correction risk, 2.6 points of dev earliness |
| `eager` | Also commit once the certificate has held for one word while filters are unnamed | Option, `AGENTX_POLICY=eager` |
| `always`, `never` | Commit at one product left; wait for the end | Reference points |

The sweep tried 40 rules that also commit outside the zero-risk zone (the certificate held for 2 to 6 words, with or without extra words after punctuation, only while filters are unnamed or always) on dev and on three stress banks. A rule was eligible only with zero wrong commits on all four. None gained more than 0.002 points, and every rule that scores more makes wrong commits on unseen wording, so the submitted rule commits only inside the zone (`outputs/policy_choice.json`). On 5 Dec a second sweep over seven variants of the zone itself added the unknown-word wait: same dev score, wrong commits on 1,000 late corrections 281 to 251. On 6 Dec, after an external 10,000-request suite, the zone also waits after a clause-ending comma and on words that announce another filter: dev 43.97 to 43.93, late corrections 251 to 211, and a `strict` option for 53 ([docs/robust-eval.md](docs/robust-eval.md)).

### What decides and what does not

| Concern | Decided by | Never decided by |
|---|---|---|
| The five filters after each word | The parser's rules and the catalogue's vocabulary | A language model |
| Whether a product is pinned | Counting the catalogue (the certificate) | A score threshold on a guess |
| Whether it is safe to show it | Correction risk measured on dev, stored as constants | Data read at run time |
| Which product id is shown | One counted `tools.search` call | The offline counting table |
| The final answer | `finish()` re-reading the whole request | The early commit alone |

### Rules of the kit, and how this code keeps them

- **No test data at run time.** `agent.py` never opens `dev.jsonl` or any test file. `tests/test_agent_contract.py` patches `open` and fails if it does.
- **Every search counted.** A product id is produced only by `tools.search(...)`, once when committing and once in `finish()` only when the commit cannot be confirmed. `test_every_id_comes_from_a_counted_search` checks every id shown.
- **Catalogue as a remote store.** At start-up the agent reads the catalogue once to build vocabularies and the counting table (the kit README allows this). It never uses that table to emit a product id.
- **Accuracy at least the baseline's.** 100% against 52.7% on dev.
- **The run never stops on an error.** The kit's `evaluate.py` catches no exceptions, so one error would end the whole hidden run. `observe()` and `finish()` contain any internal error, keep the last commit, and fall back to one search on the full request (`tests/test_crash_shield.py`).
- **A tunable limit on wasted searches** (a stretch goal): `AGENTX_MAX_SEARCHES` or `Agent(max_searches=...)`; the demo has a slider for it.

## How it reads Indian shoppers

| Said | Read as |
|---|---|
| forty five hundred, 4.5k, ₹4,500, rs 4500, 4500 rupees, 4,500/- | budget 4500 |
| saadhe teen hazaar, साढ़े 3,000 | 3500 |
| pandrah sau se kam, satrah sau ke andar, dhai hazaar tak | 1500, 1700, 2500 |
| size nine, 9 UK, UK 9, das number, 32 waist | sizes 9, 9, 9, 10, 32 |
| double XL, 2XL, extra large, M size | XXL, XXL, XL, M |
| kaala, laal, gulabi, bhura, safed, काला | black, red, pink, brown, white, black |
| runners, jogging shoes, slides, floaters, bag pack, denims, joggers, tee | the catalogue's categories |
| black oops, grey; M, I mean XS; Horavo, matlab Tikkra; navy, nahi, olive; XL my mistake L | the later value |
| between 1000 and 2000, 2000 to 3000, 2-3k, do se teen hazaar tak | budget 2000, 3000, 3000, 3000 |
| not less than 1000, 1000 and above, above 3000, 2000 se zyada | a minimum: never a maximum, only a tie-break |
| white, not black; anything but red; black nahi chahiye | black and red are excluded, never chosen |
| size ९, under २००० (Devanagari digits) | 9, 2000 |
| jet-black, XL-sized, extra small-sized, shoe runners | black, XL, XS, running shoes (an unknown hyphenated word is read as its parts) |

In Hinglish requests the agent waits one more word after a resolved correction, and a budget heard at the very end of the input waits one word, because Hindi word order often puts the verb ("chahiye", "milega") after the value.

## Voice, deep dive

The brief lists "a voice demo using any speech-to-text" as a stretch goal. Three recognisers feed one path into the agent, and the scored agent is unchanged by any of them.

```mermaid
sequenceDiagram
  participant Mic as Microphone (AudioWorklet, 16 kHz PCM16)
  participant WS as /ws/voice
  participant STT as ElevenLabs Scribe v2 or Gnani Prisma v3.0
  participant N as Normaliser
  participant St as Stabiliser
  participant A as agent.py
  participant UI as Live agent page

  Mic->>WS: 100 ms audio frames
  WS->>STT: ElevenLabs: JSON chunks; Gnani: 1024-byte binary frames
  STT-->>WS: partial and final transcripts
  WS->>N: Devanagari to Latin, brand snapping
  N->>St: candidate words
  St-->>WS: stable words (held across two partials, or final)
  WS->>A: replay on the stable word list
  A-->>WS: trace: filters, confidence, commit
  WS-->>UI: transcript frame, then trace frame
```

| | ElevenLabs Scribe v2 Realtime | Gnani Vachana Prisma v3.0 | Browser Web Speech API |
|---|---|---|---|
| Used for | English | Hindi and Hinglish (`en-IN,hi-IN`) | Fallback with no key |
| Transport | WebSocket, settings in the query string, JSON audio chunks | WebSocket, settings as handshake headers, exact 1024-byte binary frames | In the browser |
| Transcripts | Partials and committed segments | Final per speech segment | Partials and finals |
| Time to full transcript after speech ended (live probe) | 0.5 s | 0.8 s | not measured |

**Failover.** With `provider=auto`, Hindi goes to Gnani first and English to ElevenLabs first. A provider without a key, or one that fails to connect, is skipped.

**What the live probe found** (`backend/scripts/probe_voice.py`, results in `docs/probes/voice-probe.json`): both recognisers misspell the catalogue's invented brands ("Pachevo", "Pterchevo", "Urbanix", "अर्बनिक्स"), and Hindi comes back in Devanagari. Three fixes came out of it, each with tests:

1. **Brand snapping.** A word that sounds close to a catalogue brand (a spelling-folded, vowel-free comparison with a g/k fold, threshold 0.72) becomes that brand. A word the agent already understands is never touched.
2. **Transliteration.** Common shopping words in Devanagari (जैकेट, साइज़, हज़ार, साढ़े, तक, colours and numbers) become Latin, and Devanagari digits become ASCII.
3. **"साढ़े 3,000" means 3,500.** The number grammar adds half of the leading unit when "saadhe" precedes a written number.

**Why a stabiliser.** A recogniser revises its partial transcript as it hears more. If the agent committed on a word the recogniser later took back, the commit would be wrong for a reason the shopper never said. The stabiliser releases a word only after it has held its place across two partials, or once the segment is final.

Provider contracts, probe transcripts and sources are in [`docs/voice.md`](docs/voice.md).

## Web demo, feature tour

| Page | Route | What it shows |
|---|---|---|
| Live agent | `/` | Replay any of the 300 dev requests word by word (filter by tag), type a request, or speak one. Words are coloured by the filter they fill; the filter panel shows each slot as not said, forming, settled, unsure or corrected; a chart shows the consistent products falling with the confidence line; the commit card shows the product, the word it was shown at and the final check. Policy toggle: Submitted, Zero-risk, Eager, Strict (late corrections). Strict commits one word after the cue, to leave room for a late correction, and runs live only (no stored traces). Search limit slider. |
| Benchmark | `/benchmark` | Every table in this README, read from `outputs/results.json`, plus the earliness histogram against the oracle and the vocabulary ablation chart |
| How it works | `/how-it-works` | The pipeline and the decision arithmetic |

<table>
<tr>
<td width="50%"><img src="docs/screens/live-correction.png" alt="Live agent, correction request"><br/><sub>dev-0003, "maroon size M, oops, XS": the marker opens a correction, M is struck through, and the agent commits at word 9 of 14 with one search.</sub></td>
<td width="50%"><img src="docs/screens/live-hinglish.png" alt="Live agent, Hinglish request"><br/><sub>dev-0068, "kaala Urbanyx jacket budget saadhe teen hazaar": black, Urbanyx, jackets, under ₹3,500.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/screens/benchmark-top.png" alt="Benchmark, headline"><br/><sub>Benchmark: score, accuracy, wrong commits and earliness against the kit baseline, by policy and by tag.</sub></td>
<td width="50%"><img src="docs/screens/benchmark-stress.png" alt="Benchmark, stress and risk"><br/><sub>Stress banks, measured correction risk, earliness against the oracle and the vocabulary ablation.</sub></td>
</tr>
<tr>
<td colspan="2" align="center"><img src="docs/screens/how-it-works.png" alt="How it works" width="60%"><br/><sub>How it works: the pipeline and the decision arithmetic.</sub></td>
</tr>
</table>

Screenshots were taken from the live deployment on 30 Nov 2026.

## Testing and evaluation

511 automated tests, all passing: 420 agent, 61 backend, 24 web unit and 6 browser tests.

```bash
cd kit && python evaluate.py --agent ../agent.py --log ../outputs/dev_results.jsonl   # official scorer
python -m unittest discover -s tests                                                   # 420 agent tests
python tools/make_results.py && python tools/readme_tables.py                         # every table above
cd backend && python -m ruff check app tests scripts && python -m pytest -q --cov=app  # 61 tests
cd web && npm run lint && npm run typecheck && npm test && npm run build                # 24 tests
cd web && npx playwright test                                                          # 6 browser tests
```

On Windows run `evaluate.py` from inside `kit/` with a relative `--agent` path: the kit splits that argument on `:`, so a `C:/...` path breaks it.

| Evidence | What it covers |
|---|---|
| 420 agent tests (`tests/`) | 71 budget phrasings, 32 sizes, 47 category and 22 colour phrasings, every brand in six forms, 34 correction requests checked twice (final value, and no commit at the marker), 12 late constraints, the interface and type contract, 10,000 random requests that must never crash, search accounting, no reading of test data, Python 3.9 syntax, standard library only, p95 latency under 2 ms per word, the dev set end to end, 1,200 fresh synthetic requests, the crash shield, 74 edge cases found by probing and by hunting wrong commits over 20,000 adversarial requests, and the regressions from the independent evaluations, the external stress suite and its 600-request retest |
| Independent evaluation (`tools/robust_eval.py`) | 2,000 requests written after Round 1 with no shared phrasing; see [the section above](#independent-evaluation-2000-new-requests) |
| 15,000 synthetic requests (`tools/synth.py`) | 5,000 in dev's phrasing; 5,000 in phrasing dev never uses (new openers and closers, synonyms outside the lexicon, typos such as "snekers", "2 grand", "INR 1500", "scratch that"); 5,000 adversarial traps (ranges, minimum prices, negated values, Devanagari digits, fillers, unseen markers such as "my mistake", "hold on", "galat", and late corrections). Zero wrong commits in all three |
| 1,000 requests with structures dev never has | A second correction, or a correction after a closing cue. Dev has none of these (0 of 300) and no rule that commits before the end can be safe against them, so this bank is reported and not tuned for |
| Vocabulary ablation | With up to half the synonyms deleted, accuracy and earliness fall and wrong commits stay at zero |
| Live voice probe | Two spoken requests through both recognisers into the agent; see [Voice](#voice-deep-dive) |
| Latency | 0.18 ms mean and 0.51 ms p95 per word inside `evaluate.py` |

## System health heatmap

🟢 solid, 🟡 partial, 🔴 known gap. Cross-checked against [Known limitations](#known-limitations).

| Module | Tests | Live in production | Evidence on unseen input |
|---|---|---|---|
| Scored agent, dev set | 🟢 420 tests, official scorer in CI | 🟢 Cloud Run | 🟢 0 wrong commits on 15,000 synthetic requests |
| Scored agent, structures dev never has | 🟢 reported in CI tables | 🟢 | 🟡 89 wrong commits on 1,000 double or late corrections; 211 on the late-correction bank (53 with `strict`) |
| Voice, ElevenLabs | 🟢 backend tests with fakes | 🟢 live probe passed | 🟡 synthesised speech only |
| Voice, Gnani | 🟢 backend tests with fakes | 🟢 live probe passed | 🟡 synthesised speech only |
| Web demo | 🟢 24 unit, 6 browser tests | 🟢 Vercel | 🟢 falls back to stored traces when the API sleeps |
| Deploy | 🟡 manual script for the backend | 🟢 | n/a |

## Deployed environments

| Environment | URL | Notes |
|---|---|---|
| Web demo (Vercel) | https://agentx-anticipatory-commerce.vercel.app | Builds from `web/` |
| Agent and voice API (Cloud Run, Mumbai) | https://agentx-api-71548078115.asia-south1.run.app/health | `min-instances 0`, so the first request after a quiet spell takes a few seconds; replays use stored traces meanwhile |

```mermaid
flowchart LR
  GH[GitHub main] --> CI[GitHub Actions<br/>agent on 3.9 and 3.12,<br/>backend, web]
  GH -->|Git integration| V[Vercel<br/>web/]
  DEV[bash deploy/cloudrun.sh] --> CB[Cloud Build] --> AR[Artifact Registry] --> CR[Cloud Run<br/>agentx-api, asia-south1]
  SM[(Secret Manager<br/>agentx-gnani-key,<br/>agentx-elevenlabs-key)] -.-> CR
  V -->|NEXT_PUBLIC_API_BASE| CR
```

Deploy your own backend:

```bash
PROJECT=<your gcp project> bash deploy/cloudrun.sh
```

The script creates the Artifact Registry repository if needed, builds `backend/Dockerfile` with Cloud Build, and deploys with `--min-instances 0 --max-instances 3`. It expects two Secret Manager secrets, `agentx-gnani-key` and `agentx-elevenlabs-key` (create each once with `gcloud secrets create NAME --data-file=-`). Set `ALLOWED_ORIGINS` to your web origin.

## Running it locally

The agent needs nothing installed. The demo needs Python 3.12 and Node.js 20.9 or newer.

```bash
# one command
docker compose up --build             # web on http://localhost:3000, API on http://localhost:8080

# or by hand
cd backend && pip install -r requirements.txt && python -m uvicorn app.main:app --port 8080
cd web && npm install && npm run dev  # http://localhost:3000
```

Without keys, typing, replay, the benchmark and browser speech all work. `make` targets cover the common jobs: `make test`, `make eval`, `make results`, `make traces`, `make e2e`.

## Environment variables

None of the values below are real. `backend/.env` is ignored by git; `.env.example` lists every key with an empty value.

| Key | Default | Purpose |
|---|---|---|
| `GNANI_API_KEY` | none | Gnani Vachana speech to text |
| `GNANI_STT_MODEL` | `prisma-v3.0` | `prisma-v3.0` takes `en-IN,hi-IN` together for Hinglish |
| `GNANI_MIN_SILENCE_MS` | `250` | Pause that ends a Gnani speech segment |
| `ELEVENLABS_API_KEY` | none | ElevenLabs Scribe v2 Realtime |
| `ELEVENLABS_STT_MODEL` | `scribe_v2_realtime` | ElevenLabs model id |
| `VOICE_PROVIDER_ORDER` | `elevenlabs,gnani` | Order for `provider=auto` |
| `ALLOWED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | CORS and the voice WebSocket origin check |
| `ALLOW_VERCEL_PREVIEWS` | `1` | Also accept `https://*.vercel.app` origins |
| `AGENTX_POLICY` | `best` | Commit policy; the scored run uses the default |
| `AGENTX_MAX_SEARCHES` | kit default | Limit on searches per request |
| `NEXT_PUBLIC_API_BASE` | none | The web demo's API base; inlined at build time |

`/api/status` reports only whether each key is present, never its value.

## CI/CD

- **Quality gate.** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push and pull request. The agent job runs on Ubuntu 22.04 with Python 3.9 (the oldest the kit supports) and 3.12: all agent tests, then the official scorer on dev, failing the run unless it prints `wrong commits       0 in 0 requests` and no `BELOW BASELINE`. The backend job runs Ruff and pytest with coverage. The web job runs lint, typecheck, Vitest and a production build.
- **Web deploy.** Vercel builds `web/` from the repository.
- **Backend deploy.** `deploy/cloudrun.sh`, run by hand. There is no automated backend deploy; a push does not change the running API.

## Demo script (about two and a half minutes)

The submitted video follows these steps on the live site.

1. **Live agent**, replay dev-0001, then dev-0002 ("show me olive Urbanyx size 6 UK slides not more than seven hundred nothing too flashy"). One product is left by word six; the agent commits at "nothing too flashy" with one search.
2. Replay **dev-0003** ("maroon size M, oops, XS Tanaro kurta"). The marker opens a correction, the later size wins, and the commit lands at word 9.
3. Replay **dev-0006** (late constraint "also, in blue") and **dev-0068** (Hinglish "saadhe teen hazaar").
4. **Speak** tab, Gnani, Hindi + English: "mujhe kaala Urbanyx jacket chahiye, M size, saadhe teen hazaar tak". The words appear as the recogniser settles them, and the jacket is committed.
5. **Benchmark**: the headline, the policy table, the stress banks and the measured risk.
6. **How it works**, then this repository.

## Cost and scale

| Quantity | Value |
|---|---|
| Agent time per word | 0.18 ms mean, 0.51 ms p95 |
| Model or network calls in the scored path | none |
| Store searches per request | 1.00, against the baseline's 1.53 |
| Text requests on Cloud Run's published prices | under ₹60 per million |
| Voice, ElevenLabs listed realtime rate | about ₹0.03 per 5-second request |

Counting consistent products is a scan of 1,074 attribute rows today. For a million-product catalogue the same count comes from an inverted index of attribute values, and the commit still needs exactly one store search. A new brand needs no code change, because vocabularies are built from the catalogue at start-up. Sources and the full argument are in [`docs/cost-and-scale.md`](docs/cost-and-scale.md).

## Brief to code

| The brief asks for | Where | Evidence |
|---|---|---|
| Predict category, colour, size, budget, brand from the words so far | `Parser` in `agent.py` | filter accuracy 1.00 for every key in `outputs/dev_summary.txt` |
| A confidence score that decides commit now or wait | `Agent._confidence`, `_policy_allows` | `confidence` returned after every word |
| Early searches, checked against the full request | `Agent._certify`, `Agent.finish` | `final_check` in the demo; 1.00 searches per request |
| Mid-request corrections and late constraints | correction windows, last-value rule, safe cues | correction and late-constraint rows in [Results](#results); `tests/test_corrections.py` |
| Hindi-English code-mixed requests | Hindi numbers, colours, postpositions, `nahi` and `matlab` | code-mixed row in [Results](#results) |
| Voice demo with any speech to text | `backend/app/voice/`, `web/src/lib/voice.ts` | [`docs/voice.md`](docs/voice.md), `docs/probes/voice-probe.json` |
| Tunable limit on wasted searches | `AGENTX_MAX_SEARCHES`, `max_searches=` | `test_search_limit_is_respected`; demo slider |
| Accuracy not below the baseline, wrong commits near zero | | 100% against 52.7%; 0 wrong commits |
| Code repository and outputs on the public dev set | this repository | `outputs/dev_results.jsonl`, `outputs/dev_summary.txt` |
| Round 1 abstract (500 words at most) | [`docs/AgentX_Abstract_TeamIdeaForge.pdf`](docs/AgentX_Abstract_TeamIdeaForge.pdf) | one page, 500 counted words |

## Known limitations

- **The risk constants come from the public dev set.** The closing and late-constraint cues and the three risk rates were measured on dev. The hidden set comes from the same kinds of requests, and 15,000 synthetic requests in unseen and adversarial wording show zero wrong commits, but that is evidence, not proof.
- **Two structures can still cause a wrong commit.** A shopper who corrects themselves after saying "for my brother", or corrects twice, falls outside what dev measured (89 wrong commits in the 1,000-request structure bank, 211 in the 1,000-request late-correction bank, 53 with `AGENTX_POLICY=strict`; final answers stay 100% right). Dev has no such request, and no rule that commits before the end can be safe against them.
- **About 40% of the oracle's earliness.** The rest sits in requests where every filter is already named and nothing yet signals that the shopper is done, exactly where 26% of early commits on dev turned wrong.
- **Voice was tested with synthesised speech.** Recognition on real Indian voices in noisy rooms was not measured.
- **Cold starts.** The API scales to zero. The first request after a quiet spell takes a few seconds; the demo covers this with stored traces, but live typing and voice wait for the instance.
- **The backend deploy is manual.** See [CI/CD](#cicd).

## Further reading

- [`docs/architecture.md`](docs/architecture.md) and [`docs/architecture.pdf`](docs/architecture.pdf): the one-page architecture note.
- [`docs/voice.md`](docs/voice.md): provider contracts, the live probe and the normaliser fixes.
- [`docs/cost-and-scale.md`](docs/cost-and-scale.md): cost per request, sources, scaling.
- [`docs/build-log.md`](docs/build-log.md): dated decisions made while hardening the agent.
- [`docs/abstract.md`](docs/abstract.md): the abstract's text.

## Repository map

```
agent.py              the scored agent (one file, standard library only)
kit/                  the organisers' starter kit, unmodified, with checksums
tests/                420 agent tests
eval/                 robust1000.jsonl and late_corrections.jsonl (independent evaluation, 2,000 requests), finals_blind.jsonl (600)
tools/                robust_eval.py, finals_eval.py, tag_table.py, synth.py, risk_table.py, sweep_policy.py, safe_cues.py, make_results.py, readme_tables.py, export_traces.py
outputs/              dev_results.jsonl and dev_summary.txt (official scorer), results.json, policy_choice.json
backend/              FastAPI: /api/trace, /ws/voice, provider clients, normaliser, stabiliser; 61 tests
web/                  Next.js demo: live agent, benchmark, how it works; 24 unit and 6 browser tests
deploy/               Cloud Run script and Cloud Build config
docs/                 robust-eval.md, abstract, architecture note, voice, cost and scale, live voice probe, build log, screenshots
```

## License

MIT for this code; see [`LICENSE`](LICENSE). The files in `kit/` belong to the organisers. All brands in the catalogue are fictional.

<div align="center">

*Every number here is computed by a script in this repository, or it says where it came from.*

</div>
