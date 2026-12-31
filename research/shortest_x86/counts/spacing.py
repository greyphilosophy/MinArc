"""Extend only the four previously empty masks, without changing the reader."""
from pathlib import Path
import tempfile
import json
from .search import clock, elapsed, init, measure, require, sha, write
import sys

def extended(masks):
    # Two endpoints describe the change. Three describe two nested changes.
    for i,x in enumerate(masks):
        if x: continue
        for lag in range(1,17):
            for mid in (0,lag//2):
                if mid==0 and lag in (4,8): continue
                if lag==1 and mid==0: continue
                m=masks.copy()
                m[i]=1|(1<<lag)|(1<<mid)
                yield f'spacing.{i}.{lag}.{mid}',m
        m=masks.copy()
        m[i]=3
        yield f'spacing.{i}.1.0',m

def spacing(out):
    t=clock()
    p=json.loads((out/'prefix.json').read_text())
    base=(out/'control').read_bytes()
    best=(out/'selected').read_bytes()
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        inner,data,masks,tail=init(w,base)
        require(sha(inner)==p['inner'],'inner')
        for name,m in extended(masks):
            elf,row=measure(w,inner,data,tail,name,m,32,0,1.15e-10)
            rows.append(row)
            if len(elf)<len(best):
                best=elf
                print(name,len(best),flush=True)
    (out/'final').write_bytes(best)
    (out/'final').chmod(0o700)
    write(out/'spacing.json',dict(rows=rows,total=elapsed(t)))
    print(len(rows),len(best))

if __name__=='__main__':
    spacing(Path(sys.argv[1]))
