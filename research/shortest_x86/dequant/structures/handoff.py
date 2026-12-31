"""Verify the actual executable's handoff without letting the inner program run."""
import subprocess as sp
import tempfile
from pathlib import Path
from ..search import clock,elapsed,sha,write,require
from ..stream.plan import X
from .screen import read

def check(out,*,overlap=False):
    import time
    t=clock()
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        sp.run(['gcc','-O2',X/'handoff.c','-o','inspect'],cwd=d,check=True)
        for i in range(32):
            for k in range(4):
                j=i+32*k
                directory=out/('projections' if j==32 else f'b{j}')
                receipt=out/'outer.json' if j==32 else directory/'row.json'
                if overlap:
                    limit=time.monotonic()+7200
                    while not receipt.is_file():
                        if time.monotonic()>=limit:
                            raise TimeoutError(j)
                        time.sleep(4)
                r=read(receipt)
                if j==32:
                    r=r['winner']
                elf=(directory/'candidate.run').read_bytes()
                require(len(elf)==r['total'] and sha(elf)==r['sha'],'handoff binary')
                (d/'packed').write_bytes(elf)
                (d/'packed').chmod(0o700)
                inner=sp.check_output(['./inspect'],cwd=d,stdin=sp.DEVNULL,env={})
                require(sha(inner)==r['inner'] and inner==(out/f'b{i}'/'inner').read_bytes(),
                        'actual inner image')
                rows.append(dict(id=j,sha=sha(elf),inner=sha(inner)))
                print('handoff',j,len(inner),flush=True)
    result=dict(rows=sorted(rows,key=lambda r:r['id']),time=elapsed(t))
    write(out/'handoffs.json',result)
    return result
