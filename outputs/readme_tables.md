| On the public dev set (300 requests) | This agent | Kit baseline |
|---|---|---|
| **Score** (organisers' formula) | **43.9** | 20.0 |
| Accuracy of the final answer | 100.0% | 52.7% |
| Wrong commits | **0** | 0 |
| Earliness (share of the request still to come at the commit) | 6.6% | 0.0% |
| Best possible earliness (oracle) | 16.3% | 16.3% |
| Searches per request | 1.00 | 1.53 |
| Agent time per word (evaluate.py) | 0.30 ms mean, 0.78 ms p95 | |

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
