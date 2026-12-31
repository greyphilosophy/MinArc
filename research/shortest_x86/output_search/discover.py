"""Bounded joint discovery on the independent reader."""
import argparse
import itertools
import json
from optimality import incumbent
import resource
import tempfile
from pathlib import Path

from predict import HERE, SHORT, build, calgary, clock, command, digest, elapsed

LAWS = [(255,5,4,2),(63,3,2,2),(255,2,1,1)]
GRID = list(itertools.product(range(3), (2,5), (0,1), (12,13)))


def flags(key):
    law, lag, route, rate = key
    values = (*LAWS[law],lag,route,rate)
    names = ('CAP','LIMIT','FLOOR','DECAY','LAG','ROUTE','RATE')
    return ['-URATE']+[f'-D{k}={v}' for k,v in zip(names,values)]


def encode(folder, data, definitions):
    command(folder,'gcc','-O3','-DENCODE','-DEXTRA=1','-DMIX=3','-DBITS=25',
            f'-DORDER={sum(1<<i for i in SHORT)}',f'-DSIZE={len(data)}',
            *definitions,HERE/'predict.c','-o','screen')
    return command(folder,'./screen',data=data)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('target',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    start=clock()
    data=calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if not 0<len(data)<1<<24:
        p.error('expected 1..16777215 bytes')
    args.out.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        prices=[len(encode(folder,data[:32768],flags(k))) for k in GRID]
        # Retain the cheapest packet in each routing family.
        finalists=[min((k for k in GRID if k[2]==r),key=lambda k:prices[GRID.index(k)])
                   for r in (0,1)]
        report=dict(target=digest(data),size=len(data),grid=GRID,prices=prices,
                    screen=elapsed(start),rows=[])
        for key in [None]+finalists:
            blob,row=build(folder,data,data,9,False,definitions=flags(key) if key else ())
            report['rows'].append(dict(row,key=key))
            if len(blob)<report.get('bytes',1<<40):
                report.update(bytes=len(blob),winner=digest(blob))
                (args.out/'winner.run').write_bytes(blob)
            report.update(total=elapsed(start),peak=[resource.getrusage(j).ru_maxrss for j in (0,-1)])
            report['optimality'] = incumbent(report)
            (args.out/'discovery.json').write_text(json.dumps(report,indent=2)+'\n')
            print(key,len(blob),flush=True)


if __name__=='__main__':
    main()
