"""Launch the standalone verifier when the shared host has room. Preserve resource costs on failure."""
import os,subprocess as sp,time,json,sys,resource
from pathlib import Path
def available():
    return int(next(v for v in Path('/proc/meminfo').read_text().splitlines() if v.startswith('MemAvailable:')).split()[1])
def memevents():
    return int(next(v for v in Path('/proc/vmstat').read_text().splitlines() if v.startswith('oom_kill ')).split()[1])
start=time.monotonic()
before=memevents()
while available()<2500000:time.sleep(20)
t=time.monotonic()
print('starting',t-start,available(),memevents(),flush=True)
with open('retry.log','w') as f:
    p=sp.run([sys.executable,'replay.py','out/tiematrix2/winner.run',sys.argv[1],'--out','native.json'],stdout=f,stderr=f)
r=resource.getrusage(-1)
a=dict(status=p.returncode,user=r.ru_utime,system=r.ru_stime,wall=time.monotonic()-t,peak=r.ru_maxrss,wait=t-start,oom_before=before,oom_after=memevents())
with open('retry.jsonl','a') as f:print(json.dumps(a),file=f)
print(a)
sys.exit(p.returncode)
