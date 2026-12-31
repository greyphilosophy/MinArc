"""Full-stream PR 156 comparisons on the pinned shared-lookup reader."""
import json
from pathlib import Path
import resource
import subprocess as sp
import sys

from .base import render, once
from ..suffix import bench
from ..sharing import run as r
from ..tempering.build import link
from ..champions.native import verify_pinned

HERE = Path(__file__).resolve().parent
PIN = 'd8e513e0b3317d302e6dd2d2b5e260af733d368e2bac1629ab6ca3d86340c06b'
MODES = (0, 4, 5, 6, 7)


def choose(rows):
    if [(a['mode'], a['columns']) for a in rows] != [
            (m, c) for m in MODES for c in (True, False)]:
        raise ValueError('incomplete reader grid')
    return min(rows, key=lambda a: a['total'])


def source(mode):
    src, _ = render('local')
    if mode == 0:
        return src
    if mode not in MODES:
        raise ValueError(mode)
    code = f'#define ROUTE_MODE {mode}\n' + (HERE/'route.h').read_text()
    src = once(src, 'struct Expert {', code+'\nstruct Expert {\n    NeuralRoute route{};')
    src = once(src, 'return v>32767?32767:v;', 'return route.forecast(v>32767?32767:v);')
    return once(src, 'void learn(U y){for(int i=0;i<16;i++)',
                'void learn(U y){route.learn(y);for(int i=0;i<16;i++)')


def compile_filter(w, mode):
    sp.run(['g++','-std=c++17','-O3',f'-DROUTE_MODE={mode}',HERE/'recode.cpp',
            '-o',w/'recode'],check=True)


def price(w):
    start = r.clock()
    base = json.loads((w/'results.json').read_text())
    rows = base['rows']
    elf = (w/'winner.run').read_bytes()
    r.check(len(elf)==569499 and r.sha256(elf).hexdigest()==PIN)
    r.check(rows[0]['sha']==PIN and rows[0]['main']==493731)
    packet = r.handoff(elf)[-(42267+493731+22826):]
    r.check(packet[42267:-22826]==(w/'main').read_bytes())
    r.check((w/'forecast').stat().st_size==4*r.N)
    r.check(r.sha256((w/'forecast').read_bytes()).hexdigest()==rows[0]['forecast'])
    for row in rows:
        row['mode']=0
    costs = []
    for mode in MODES[1:]:
        t = r.clock()
        compile_filter(w,mode)
        with (w/'forecast').open('rb') as f, (w/'filtered').open('wb') as out:
            sp.run([w/'recode'],stdin=f,stdout=out,check=True)
        r.check((w/'filtered').stat().st_size==4*r.N)
        digest = r.sha256((w/'filtered').read_bytes()).hexdigest()
        with (w/'filtered').open('rb') as f:
            stats = json.loads(sp.check_output([w/'trace','0','8'],cwd=w,stdin=f))
        for columns in (True,False):
            image,row = link(w,packet,columns,source(mode),old_main=493731)
            row.update(mode=mode,forecast=digest,groups=stats)
            rows.append(row)
            if len(image)<len(elf):
                elf=image
            print(mode,columns,row['main'],len(image),flush=True)
        costs.append(r.elapsed(t))
    best = choose(rows)
    r.check(r.sha256(elf).hexdigest()==best['sha'])
    (w/'selected.run').write_bytes(elf)
    report = dict(rows=rows, winner=best['sha'], base=base['cost'],
                  modes=costs, pricing=r.elapsed(start),
                  peak_child_kib=resource.getrusage(-1).ru_maxrss)
    (w/'prices.json').write_text(json.dumps(report,indent=2)+'\n')
    return best


def main(w,seed,cal,signals):
    bench.run(w,seed,cal,signals,['local'],render)
    best = price(w)
    verify_pinned(w/'selected.run',cal,w/'native.json',best['total'],best['sha'])


if __name__ == '__main__':
    main(*(Path(p).resolve() for p in sys.argv[1:]))
