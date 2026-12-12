import asyncio, time, statistics, json, operator
from typing import Annotated, TypedDict
from cosmonapse import Axon, Dendrite, MemorySynapse
from langgraph.graph import StateGraph, START, END
HOPS=20; REPS=30
async def zero(i,c): return {"ok":True}
async def cosmo_chain():
    s=MemorySynapse(); await s.connect()
    w=Dendrite(synapse=s,namespace="oh",role="worker",heartbeat_s=0); o=Dendrite(synapse=s,namespace="oh",heartbeat_s=0)
    for h in range(HOPS): w.attach_axon(Axon(neuron_id=f"S{h}",neuron_fn=zero,capabilities=[f"s{h}"]))
    res=[]
    async with w,o:
        for _ in range(3):
            for h in range(HOPS): await o.dispatch_and_wait(neuron=f"S{h}",input={},timeout_s=10)
        for _ in range(REPS):
            t=time.perf_counter()
            for h in range(HOPS): await o.dispatch_and_wait(neuron=f"S{h}",input={},timeout_s=10)
            res.append((time.perf_counter()-t)/HOPS*1000)
    await s.close(); return res
class St(TypedDict): x: Annotated[list, operator.add]
async def lg_chain():
    g=StateGraph(St)
    async def node(s): return {"x":[]}
    prev=START
    for h in range(HOPS):
        g.add_node(f"S{h}",node); g.add_edge(prev,f"S{h}"); prev=f"S{h}"
    g.add_edge(prev,END); app=g.compile(); res=[]
    for _ in range(3): await app.ainvoke({"x":[]})
    for _ in range(REPS):
        t=time.perf_counter(); await app.ainvoke({"x":[]}); res.append((time.perf_counter()-t)/HOPS*1000)
    return res
async def cosmo_fan(n):
    s=MemorySynapse(); await s.connect()
    w=Dendrite(synapse=s,namespace="fz",role="worker",heartbeat_s=0); o=Dendrite(synapse=s,namespace="fz",heartbeat_s=0)
    for b in range(n): w.attach_axon(Axon(neuron_id=f"A{b}",neuron_fn=zero,capabilities=[f"a{b}"]))
    async with w,o:
        t=time.perf_counter()
        await asyncio.gather(*(o.dispatch_and_wait(neuron=f"A{b}",input={},timeout_s=30) for b in range(n)))
        r=(time.perf_counter()-t)*1000
    await s.close(); return r
async def lg_fan(n):
    g=StateGraph(St)
    async def node(s): return {"x":[1]}
    for b in range(n): g.add_node(f"A{b}",node); g.add_edge(START,f"A{b}"); g.add_edge(f"A{b}",END)
    app=g.compile(); t=time.perf_counter(); await app.ainvoke({"x":[]}); return (time.perf_counter()-t)*1000
async def main():
    c=await cosmo_chain(); l=await lg_chain()
    print(json.dumps({"hop_ms":{"cosmo_median":statistics.median(c),"lg_median":statistics.median(l)}}))
    for n in [10,100,200]:
        cf=statistics.median([await cosmo_fan(n) for _ in range(5)]); lf=statistics.median([await lg_fan(n) for _ in range(5)])
        print(json.dumps({"zero_latency_fanout_ms":{"n":n,"cosmo":cf,"lg":lf}}))
asyncio.run(main())
