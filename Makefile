# Windows users: run the same commands from Git Bash, or see scripts in the README.
.PHONY: test eval eval-eager results traces stress backend web e2e all

test:            ## agent unit, contract, dev and stress tests (stdlib only)
	python -m unittest discover -s tests

eval:            ## official scorer on dev, writes outputs/dev_results.jsonl
	cd kit && python evaluate.py --agent ../agent.py --log ../outputs/dev_results.jsonl | tee ../outputs/dev_summary.txt

eval-eager:
	cd kit && AGENTX_POLICY=eager python evaluate.py --agent ../agent.py --no-baseline | tee ../outputs/dev_summary_eager.txt

stress:          ## 10,000 synthetic requests in two wording banks
	python tools/synth.py --n 10000 --seed 7

results:         ## every number in the README and the demo (about five minutes)
	python tools/make_results.py

traces:          ## stored traces for the demo's replay
	python tools/export_traces.py

backend:
	cd backend && python -m uvicorn app.main:app --port 8080

web:
	cd web && npm run dev

e2e:
	cd web && npx playwright test

all: test eval results traces
