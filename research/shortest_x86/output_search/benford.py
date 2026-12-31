"""Replay cached forecasts, then build and verify selected standalone readers."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import subprocess
import sys
from compact_search import HERE, calgary, clock, digest, elapsed
from overlap import trial

MODES = [(b,x,l) for b in (2,3,5,10,16,31,64,256,0)
         for x in (0,1) for l in (0,1)]


def screen(data, trace, out, mode):
    b,x,l = mode
    exe = out.resolve()/'bf-screen'
    subprocess.run(['gcc','-O3',f'-DBENFORD={b}',f'-DBF_XOR={x}',f'-DBF_LEARN={l}',
                    HERE/'benford_screen.c','-lm','-o',exe], check=True)
    run = subprocess.run([exe,trace], input=data, capture_output=True, check=True)
    if len(run.stdout) != 16*len(data):
        raise ValueError('incomplete replay')
    return dict(mode=mode,bits=float(run.stderr),trace=digest(run.stdout))


def main(target, trace, out):
    start = clock()
    data = calgary(target) if target.is_dir() else target.read_bytes()
    if not 0 < len(data) < 1<<24:
        raise ValueError('invalid size')
    out.mkdir(mode=0o700)
    if trace == Path("-"):
        from compact_search import run_case
        run_case(data,out,True,True)
        trace = out/"aug-shared.trace"
    with ProcessPoolExecutor(max_workers=3) as pool:
        control = pool.submit(trial,data,out,0)
        scores = sorted([screen(data,trace,out,m) for m in MODES],key=lambda s:s['bits'])
        (out/'scores.json').write_text(json.dumps(scores))
        selected = [next(s for s in scores if bool(s['mode'][0]) == fixed)
                    for fixed in (True,False)]
        jobs = [pool.submit(trial,data,out,s['mode']) for s in selected]
        rows = [control.result()]+[j.result() for j in jobs]
    for row,h in zip(rows,[digest(trace.read_bytes())]+[s['trace'] for s in selected],strict=True):
        if row['costs']['trace_sha'] != h:
            raise ValueError('cached and native forecasts differ')
    best = min(rows,key=lambda r:r['bytes'])
    report = dict(target=digest(data),scores=scores,rows=rows,winner=best['sha'],
                  elapsed=elapsed(start))
    (out/'benford.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
