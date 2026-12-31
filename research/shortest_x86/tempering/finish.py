"""Cross the two best main alternatives with the final descent schedule."""
from pathlib import Path
import json
import subprocess
import sys

from .build import bank, link, r, setup
from .global_fit import configure
from .search import source


def finish(w,root,seed,cal):
    t=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    data=json.loads((root/'descent/descent.json').read_text())
    params=json.loads((root/'pool/pool.json').read_text())['params']
    header=configure(w,data['winner'],params,64)
    geo=bank.stream(w,(0,0,0),(cal/'geo').read_bytes(),header)
    main=json.loads((root/'trials/results.json').read_text())['rows']
    # Model one is the first minimum of trials. Model three is the
    # final forecast left by cross. Verify both identities before use.
    raw=(root/'trials/winner.run').read_bytes()
    r.check(r.sha256(raw).hexdigest()==main[2]['sha'])
    stream=r.handoff(raw)[-22826-main[2]['main']:-22826]
    report=dict(rows=[])
    best=float('inf')
    for i in (1,3):
        ref=main[2*i]
        if i==1:
            (w/'main').write_bytes(stream)
        else:
            tape=root/'cross/forecast'
            r.check(r.sha256(tape.read_bytes()).hexdigest()==ref['trace'])
            subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
            with tape.open('rb') as f:
                subprocess.run([w/'trace','0','8'],cwd=w,stdin=f,stdout=subprocess.PIPE,check=True)
        for columns in (True,False):
            elf,row=link(w,geo+packet[-496323-22826:],columns,source(ref['plan']))
            r.check(row['main']==ref['main'])
            report['rows'].append(dict(row,model=i,plan=ref['plan']))
            if len(elf)<best:
                best=len(elf)
                (w/'winner.run').write_bytes(elf)
            print(i,row,flush=True)
    report['cost']=r.elapsed(t)
    (w/'finish.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    finish(*(Path(x).resolve() for x in sys.argv[1:]))
