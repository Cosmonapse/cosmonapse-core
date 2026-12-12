# Benchmarks

Fan-out benchmarks for Cosmonapse against LangGraph and CrewAI Crews. Results and test conditions are also published at https://cosmonapse.com/benchmarks.

## Workload

One event fans out to N independent branches. Each branch runs step A, then step B. Each step is one simulated model call: a seeded lognormal wait, median about 0.22 s, identical across frameworks for the same branch count and trial. The numbers measure the framework, not the model.

Metrics per trial:

- `mean_ms`: mean time from the event to each branch's final action
- `wall_ms`: time from the event to the last branch finishing
- `p95_ms`: 95th percentile of per-branch time

`ideal` is the sum of each branch's two waits with zero framework overhead.

## Files

| File | What it runs |
|---|---|
| `fanout_bench.py` | Cosmonapse (in-memory transport) and an idiomatic LangGraph graph, `START -> A_i -> B_i -> END` |
| `crew_crews_bench.py` | CrewAI Crews in sequential, async and hierarchical modes, with a stub LLM that sleeps for the same seeded waits |
| `one.py` | One Crews shape for one branch count and trial, for running long Crews cases piece by piece |
| `overhead.py` | Framework overhead with model calls removed |
| `*.jsonl`, `*_results.txt` | Raw results from the published run |
| `summary.txt`, `crews_summary.txt` | Medians per branch count |

## Run

```bash
pip install cosmonapse langgraph==1.3.0 crewai==1.15.51

python fanout_bench.py 1,5,10,25,50,100,200 5 > fanout.jsonl
python crew_crews_bench.py 1,5,10,25,50 3 > crews.jsonl
python overhead.py > overhead_results.txt
```

## Published run

December 9, 2026. Consumer laptop (AMD Ryzen 5 5600H), Ubuntu 22.04.5 VM with 4 vCPUs and 3 GB RAM, Python 3.11.18, LangGraph 1.3.0, CrewAI 1.15.51. 5 trials per branch count (3 for CrewAI Crews, run to 50 branches); medians reported.
