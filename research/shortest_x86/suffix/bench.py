"""Recompute the PPM input from causal outcomes, recode, and price a full ELF."""
import json
import subprocess
import sys
from pathlib import Path
from .screen import compile_model, signals
from .models import PLANS, r, generate
from ..tempering import audit
from ..tempering.global_fit import configure
from ..tempering.build import setup, bank, link


def run(w,seed,cal,path,names,render=generate):
    start=r.clock()
    w.mkdir()
    signals(path)
    packet=setup(w,seed,cal)
    header=configure(w,audit.read('descent')['winner'],audit.read('pool')['params'],64)
    geo=bank.stream(w,(0,0,0),(cal/'geo').read_bytes(),header)
    r.check(len(geo)==42267)
    packet=geo+packet[-496323-22826:]
    subprocess.run(['g++','-O3','-I',w,r.X/'precision/trace.cpp','-o',w/'trace'],check=True)
    report=dict(setup=r.elapsed(start),rows=[])
    best=float('inf')
    for name in names:
        t=r.clock()
        src=compile_model(w,name,render)
        with (w/'forecast').open('wb') as f:
            subprocess.run([w/'probe',path,str(r.N)],stdout=f,check=True)
        digest=r.sha256((w/'forecast').read_bytes()).hexdigest()
        if name=='control':
            r.check(digest==audit.read('results')['rows'][0]['trace'])
        with (w/'forecast').open('rb') as f:
            stats=json.loads(subprocess.check_output([w/'trace','0','8'],cwd=w,stdin=f))
        print(name,'stream',(w/'main').stat().st_size,flush=True)
        for columns in (True,False):
            elf,row=link(w,packet,columns,src)
            if name=='control' and columns:
                r.check(row['sha']==audit.read('build')['sha'])
            report['rows'].append(dict(row,name=name,forecast=digest,groups=stats))
            print(name,columns,row['total'],flush=True)
            if len(elf)<best:
                best=len(elf)
                (w/'winner.run').write_bytes(elf)
        report['rows'][-1]['pair_cost']=r.elapsed(t)
        report['cost']=r.elapsed(start)
        (w/'results.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:5]),sys.argv[5:] or list(PLANS))
