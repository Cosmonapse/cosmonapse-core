"""Fan-out benchmark: Cosmonapse (MemorySynapse) vs LangGraph.

Workload: one incoming event fans out to N branches. Each branch is two
stages, A_i (e.g. analyze) then B_i (e.g. act). Stage latency is simulated
with asyncio.sleep, drawn from a seeded distribution that stands in for an
LLM call. Every system gets the identical latency draws per trial.

Systems:
  cosmo        Cosmonapse. Each branch's B_i is dispatched as soon as its own
               A_i output lands on the bus. No step barrier.
  lg_graph     LangGraph, idiomatic graph: START -> A_i (parallel) -> B_i -> END.
               B_i runs in the superstep after A_i, so it waits for every A.

Metrics per trial:
  wall_ms      time from event to the last branch finishing
  mean_ms      mean time from event to each branch finishing (per-branch
               latency: how long each downstream action waited)
  p95_ms       95th percentile of per-branch latency
"""
import asyncio
import json
import random
import statistics
import sys
import time
import operator
from typing import Annotated, TypedDict

from cosmonapse import Axon, Dendrite, MemorySynapse
from langgraph.graph import StateGraph, START, END

SCALE = 1.0  # seconds per simulated "LLM second"; draws below are in seconds


def draw_latencies(n, seed):
    rng = random.Random(seed)
    # Lognormal centred near 0.25 s with a long tail, typical LLM call shape
    # scaled down 4x to keep runs short. Clamp to [0.05, 1.5] s.
    def one():
        return min(1.5, max(0.05, rng.lognormvariate(-1.5, 0.6)))
    return [(one(), one()) for _ in range(n)]


# ---------------------------------------------------------------- Cosmonapse

async def run_cosmo(lat):
    n = len(lat)
    s = MemorySynapse()
    await s.connect()
    worker = Dendrite(synapse=s, namespace="bench", role="worker", heartbeat_s=0)
    orch = Dendrite(synapse=s, namespace="bench", heartbeat_s=0)

    async def stage(i, c):
        await asyncio.sleep(i["delay"] * SCALE)
        return {"ok": True, "branch": i["branch"]}

    for b in range(n):
        worker.attach_axon(Axon(neuron_id=f"A{b}", neuron_fn=stage, capabilities=[f"a{b}"]))
        worker.attach_axon(Axon(neuron_id=f"B{b}", neuron_fn=stage, capabilities=[f"b{b}"]))

    done = [0.0] * n
    async with worker, orch:
        t0 = time.perf_counter()

        async def branch(b):
            await orch.dispatch_and_wait(neuron=f"A{b}", input={"delay": lat[b][0], "branch": b}, timeout_s=60)
            await orch.dispatch_and_wait(neuron=f"B{b}", input={"delay": lat[b][1], "branch": b}, timeout_s=60)
            done[b] = time.perf_counter() - t0

        await asyncio.gather(*(branch(b) for b in range(n)))
    await s.close()
    return done


# ---------------------------------------------------------------- LangGraph

class St(TypedDict):
    done: Annotated[list, operator.add]


def build_lg_graph(lat, t0_box):
    g = StateGraph(St)
    n = len(lat)
    for b in range(n):
        def mk_a(b):
            async def a(state):
                await asyncio.sleep(lat[b][0] * SCALE)
                return {"done": []}
            return a

        def mk_b(b):
            async def bb(state):
                await asyncio.sleep(lat[b][1] * SCALE)
                return {"done": [(b, time.perf_counter() - t0_box[0])]}
            return bb
        g.add_node(f"A{b}", mk_a(b))
        g.add_node(f"B{b}", mk_b(b))
        g.add_edge(START, f"A{b}")
        g.add_edge(f"A{b}", f"B{b}")
        g.add_edge(f"B{b}", END)
    return g.compile()


async def run_lg(builder, lat):
    t0_box = [0.0]
    app = builder(lat, t0_box)
    t0_box[0] = time.perf_counter()
    out = await app.ainvoke({"done": []}, {"recursion_limit": 1000})
    done = [0.0] * len(lat)
    for b, t in out["done"]:
        done[b] = t
    return done


# ---------------------------------------------------------------- harness

def summarise(done):
    ms = sorted(x * 1000 for x in done)
    p95 = ms[min(len(ms) - 1, int(round(0.95 * (len(ms) - 1))))]
    return {"wall_ms": ms[-1], "mean_ms": statistics.mean(ms), "p95_ms": p95}


def ideal(lat):
    # Lower bound with zero framework overhead and no barrier
    per = [a + b for a, b in lat]
    return {"wall_ms": max(per) * 1000, "mean_ms": statistics.mean(per) * 1000}


async def main():
    ns = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [1, 5, 10, 25, 50, 100]
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    rows = []
    for n in ns:
        for t in range(trials):
            lat = draw_latencies(n, seed=1000 * n + t)
            row = {"n": n, "trial": t, "ideal": ideal(lat)}
            # rotate order so no system always runs first
            systems = [("cosmo", lambda: run_cosmo(lat)),
                       ("lg_graph", lambda: run_lg(build_lg_graph, lat))]
            systems = systems[t % 2:] + systems[:t % 2]
            for name, fn in systems:
                row[name] = summarise(await fn())
            rows.append(row)
            print(json.dumps(row), flush=True)
    return rows


if __name__ == "__main__":
    asyncio.run(main())
