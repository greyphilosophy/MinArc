"""Joint five-window search. Use a private fresh directory and pinned forecasts."""
import json
import subprocess
from pathlib import Path
from ..capacity.audit import snapshot
from ..champions.native import verify_pinned
from .reader import BASE, HERE, build, digest, r


def measure(w,seed,upper,routed):
    start=r.clock()
    w.mkdir()
    hashes={x['name']:x['trace'] for x in snapshot()['full']}
    for name,path in [('upper',upper),('routed',routed)]:
        r.check(digest(path.read_bytes())==hashes[name])
    packed,link=build(w,seed)
    build_cost=r.elapsed(start)
    begin=r.clock()
    subprocess.run(['g++','-O3','-I',w,HERE/'search.cpp','-o',w/'search'],check=True)

    def scan(*args):
        with upper.open('rb') as f:
            raw=subprocess.check_output([w/'search',routed,*map(str,args)],cwd=w,stdin=f,text=True)
        return [list(map(int,line.split())) for line in raw.splitlines()]

    rows=sorted(scan())
    r.check([x[0] for x in rows]==list(range(1024)))
    index,q,mask=min(rows,key=lambda x:x[1])
    search_cost=r.elapsed(begin)
    t=r.clock()
    cells=scan(index,mask)
    main=(w/'main').read_bytes()
    # Stop with an open gap if rounding leaves the optimum undecided.
    r.check(len(main)==(q+(1<<27)-1)//(1<<27))
    blob=link(index,mask,main)
    (w/'joint.run').write_bytes(blob)
    return dict(floors=[x[1] for x in rows],index=index,mask=mask,cells=cells,
                main=len(main),packed=packed,total=len(blob),sha=digest(blob),
                build=build_cost,search=search_cost,replay_link=r.elapsed(t))


def run(w,seed,upper,routed,cal):
    from .proof import audit
    data=measure(w,seed,upper,routed)
    verify_pinned(seed,cal,w/'base.json',569283,BASE)
    verify_pinned(w/'joint.run',cal,w/'native.json',data['total'],data['sha'])
    for key in ('base','native'):
        data[key]=json.loads((w/(key+'.json')).read_text())
    (w/'results.json').write_text(json.dumps(data,indent=1)+'\n')
    return audit(data)
