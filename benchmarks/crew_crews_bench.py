"""CrewAI Crews leg of the fan-out benchmark.

Same workload, seeds and metrics as fanout_bench.py: one event fans out to N
branches, each branch is stage A then stage B, and each stage is one simulated
LLM call with the same seeded wait times the other frameworks got.

The LLM is a stub (StubLLM) that sleeps for the stage's wait time and answers
in CrewAI's ReAct text format, so CrewAI's real agent executor, task runner
and delegation machinery all run unchanged.

Shapes:
  crew_seq    Process.sequential (CrewAI's default). Tasks A0, B0, A1, B1, ...
              Each B_i takes A_i as context.
  crew_async  Process.sequential with A_i marked async_execution=True, then the
              B_i tasks. This is CrewAI's documented way to run tasks in
              parallel inside a crew. B_i cannot itself be async with an async
              A_i in its context (CrewAI rejects that), so B_i run in order.
  crew_hier   Process.hierarchical. A manager agent receives each task and
              delegates it to the worker, then confirms the result. The manager
              is the same stub LLM; each manager call gets its own seeded wait
              from the same distribution as the stages.
"""
import json
import os
import random
import re
import sys
import time
import logging

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
logging.disable(logging.WARNING)

from crewai import Agent, Crew, Process, Task  # noqa: E402
from crewai.llms.base_llm import BaseLLM  # noqa: E402

from fanout_bench import draw_latencies, summarise, ideal, SCALE  # noqa: E402

TAG = re.compile(r"\[(A|B)(\d+)\]")


def _text(messages):
    if isinstance(messages, str):
        return messages
    return "\n".join(str(m.get("content", "")) for m in messages)


class StubLLM(BaseLLM):
    """Sleeps for the tagged stage's wait time, then answers."""

    delays: dict = {}
    role: str = "worker"
    mgr_seed: int = 0
    mgr_calls: int = 0
    mgr_state: dict = {}

    def supports_function_calling(self) -> bool:
        return False

    def supports_stop_words(self) -> bool:
        return True

    def get_context_window_size(self) -> int:
        return 128000

    def call(self, messages, tools=None, callbacks=None, available_functions=None,
             from_task=None, from_agent=None, response_model=None):
        text = _text(messages)
        if self.role == "manager":
            self.mgr_calls += 1
            rng = random.Random(self.mgr_seed * 100003 + self.mgr_calls)
            time.sleep(min(1.5, max(0.05, rng.lognormvariate(-1.5, 0.6))) * SCALE)
            tags = TAG.findall(text)
            tag = f"[{tags[0][0]}{tags[0][1]}]" if tags else "[A0]"
            # first call on a task delegates it; the next call, which carries
            # the coworker's result, closes the task
            seen = self.mgr_state.get(tag, 0)
            self.mgr_state[tag] = seen + 1
            if seen % 2 == 1:
                return f"Thought: The coworker finished.\nFinal Answer: done {tag}"
            return ("Thought: I will delegate this.\n"
                    "Action: delegate_work_to_coworker\n"
                    'Action Input: {"task": "' + tag + ' do the work", '
                    '"context": "none", "coworker": "Worker"}')
        # worker: the task being run is the first tag in the prompt (context
        # from earlier tasks comes after the task description)
        tags = TAG.findall(text)
        key = f"{tags[0][0]}{tags[0][1]}" if tags else None
        time.sleep(self.delays.get(key, 0.0) * SCALE)
        return f"Thought: I now know the final answer\nFinal Answer: done [{key}]"


def run_crew(lat, shape, seed):
    n = len(lat)
    delays = {}
    for b, (a, bb) in enumerate(lat):
        delays[f"A{b}"] = a
        delays[f"B{b}"] = bb
    worker_llm = StubLLM(model="stub-worker", delays=delays)
    worker = Agent(role="Worker", goal="Do the stage", backstory="Bench worker",
                   llm=worker_llm, allow_delegation=False, verbose=False)
    done = [0.0] * n
    t0 = [0.0]

    def mk_cb(b):
        def cb(_out):
            done[b] = time.perf_counter() - t0[0]
        return cb

    def own_agent(tag):
        # one agent per task: CrewAI refuses to run one agent instance concurrently
        return Agent(role=f"Worker {tag}", goal="Do the stage", backstory="Bench worker",
                     llm=worker_llm, allow_delegation=False, verbose=False)

    a_tasks = [Task(description=f"[A{b}] Stage A for branch {b}", expected_output="done",
                    agent=None if shape == "crew_hier" else own_agent(f"A{b}"),
                    async_execution=(shape == "crew_async"))
               for b in range(n)]
    b_tasks = [Task(description=f"[B{b}] Stage B for branch {b}", expected_output="done",
                    agent=None if shape == "crew_hier" else own_agent(f"B{b}"),
                    context=[a_tasks[b]], callback=mk_cb(b))
               for b in range(n)]
    if shape == "crew_async":
        tasks = a_tasks + b_tasks
    else:
        tasks = [t for pair in zip(a_tasks, b_tasks) for t in pair]

    kwargs = {}
    if shape == "crew_hier":
        kwargs = dict(process=Process.hierarchical,
                      manager_llm=StubLLM(model="stub-manager", role="manager", mgr_seed=seed))
    agents = [worker] if shape == "crew_hier" else [t.agent for t in tasks]
    crew = Crew(agents=agents, tasks=tasks, verbose=False, memory=False, **kwargs)
    t0[0] = time.perf_counter()
    crew.kickoff()
    return done


def main():
    ns = [int(x) for x in sys.argv[1].split(",")]
    trials = int(sys.argv[2])
    shapes = sys.argv[3].split(",") if len(sys.argv) > 3 else ["crew_seq", "crew_async", "crew_hier"]
    for n in ns:
        for t in range(trials):
            seed = 1000 * n + t
            lat = draw_latencies(n, seed=seed)
            row = {"n": n, "trial": t, "ideal": ideal(lat)}
            for shape in shapes:
                row[shape] = summarise(run_crew(lat, shape, seed))
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
