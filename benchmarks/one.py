import json, sys, time
import crew_crews_bench as cb
from fanout_bench import draw_latencies, summarise
n, t, shapes = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(",")
seed=1000*n+t; lat=draw_latencies(n,seed)
for s in shapes:
    t0=time.perf_counter(); r=summarise(cb.run_crew(lat,s,seed))
    print(json.dumps({"n":n,"trial":t,"shape":s,**r,"secs":round(time.perf_counter()-t0,1)}),flush=True)
