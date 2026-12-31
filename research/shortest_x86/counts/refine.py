"""Combine individually profitable endpoint replacements and fit the global rate."""
from pathlib import Path
import tempfile
import json
from .search import clock, elapsed, init, measure, menu, require, sha, write
import sys

def proposals(rows,masks):
    specs=list(menu(masks))
    require([r['name'] for r in rows]==[s[0] for s in specs],'parent set')
    order=sorted(range(len(rows)),key=lambda i:rows[i]['size'])
    _,best,k,d=specs[order[0]]
    for rate in range(109,122):
        if rate!=115:
            yield f'rate.{rate}',best,k,d,rate*1e-12
    # Prefixes of a deterministic ordering. This is not an exhaustive subset search.
    used=set()
    m=masks.copy()
    for i in order:
        name,trial,slot,_=specs[i]
        if rows[i]['size']>=rows[0]['size']: break
        if slot!=32: continue
        idx=int(name.split('.')[1])
        if idx in used: continue
        m[idx]=trial[idx]
        used.add(idx)
        if len(used)>1:
            yield f'joint.{len(used)}',m.copy(),32,0,1.15e-10

def refine(out):
    t=clock()
    p=json.loads((out/'prefix.json').read_text())
    base=(out/'control').read_bytes()
    best=(out/'winner').read_bytes()
    require(sha(best)==p['rows'][p['winner']]['hash'],'parent winner')
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        inner,data,masks,tail=init(w,base)
        require(sha(inner)==p['inner'],'inner')
        for name,m,k,d,rate in proposals(p['rows'],masks):
            elf,row=measure(w,inner,data,tail,name,m,k,d,rate)
            rows.append(row)
            if len(elf)<len(best): best=elf
    (out/'selected').write_bytes(best)
    (out/'selected').chmod(0o700)
    write(out/'refine.json',dict(rows=rows,total=elapsed(t)))
    print(len(rows),len(best))

if __name__=='__main__':
    refine(Path(sys.argv[1]))
