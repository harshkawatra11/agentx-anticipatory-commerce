| On the public dev set (300 requests) | This agent | Kit baseline |
|---|---|---|
| **Score** (organisers' formula) | **44.1** | 20.0 |
| Accuracy of the final answer | 100.0% | 52.7% |
| Wrong commits | **0** | 0 |
| Earliness (share of the request still to come at the commit) | 6.8% | 0.0% |
| Best possible earliness (oracle) | 16.3% | 16.3% |
| Searches per request | 1.00 | 1.53 |
| Agent time per word (evaluate.py) | 0.44 ms mean, 1.47 ms p95 | |

Score ceiling if every request were committed at its oracle word with one search: 49.8.

| By tag | n | Accuracy | Wrong commits | Earliness | Score | Baseline score |
|---|---|---|---|---|---|---|
| plain | 177 | 100.0% | 0 | 4.7% | 42.8 | 21.2 |
| correction | 55 | 100.0% | 0 | 11.8% | 47.1 | 17.8 |
| late constraint | 50 | 100.0% | 0 | 10.7% | 46.4 | 16.7 |
| code mixed | 25 | 100.0% | 0 | 5.6% | 43.4 | 18.6 |

| Commit policy | Score | Accuracy | Wrong commits | Earliness |
|---|---|---|---|---|
| safe (submitted) | 44.1 | 100.0% | 0 | 6.8% |
| eager (option) | 47.0 | 100.0% | 6 | 15.0% |
| commit at one product left | 42.7 | 100.0% | 21 | 16.4% |
| wait for the end | 40.0 | 100.0% | 0 | 0.0% |

| Synthetic stress (tools/synth.py) | n | Score | Accuracy | Wrong commits | Eager policy wrong commits |
|---|---|---|---|---|---|
| phrasing from dev | 5,000 | 46.0 | 99.98% | 0 | 87 |
| phrasing not in dev | 5,000 | 45.5 | 99.94% | 0 | 90 |

| Synonyms removed from the lexicon | Mean accuracy | Wrong commits (worst of 3 seeds) | Mean earliness |
|---|---|---|---|
| 0% | 100.0% | 0 | 6.8% |
| 10% | 99.8% | 0 | 6.5% |
| 25% | 98.8% | 0 | 6.1% |
| 50% | 95.7% | 0 | 4.9% |

| Correction risk when one product is left (dev, tools/risk_table.py) | Commits | Later made wrong | Risk |
|---|---|---|---|
| after a closing or late-constraint cue, or a resolved correction | 59 | 0 | 0.0% |
| some filters still unnamed | 97 | 6 | 6.2% |
| every filter already named | 65 | 15 | 23.1% |
