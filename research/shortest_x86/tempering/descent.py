"""Local record substitutions scored by the final ELF, with strict descent."""
from pathlib import Path
import json
import sys
from .global_fit import configure
from .pool import records
from .build import bank, link, r, setup
from .search import SEED, source


def moves(grids):
    families=list(map(records,grids))
    for i,options in enumerate(zip(*families)):
        for option in list(dict.fromkeys(options))[1:]:
            yield i,option


def run(w,root,seed,cal):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    raw=(cal/'geo').read_bytes()
    params=json.loads((root/'pool/pool.json').read_text())['params']
    old=json.loads((root/'retune/retune.json').read_text())
    grids=old['schedules']
    current=records(grids[0])
    best=old['rows'][0]['total']
    report=dict(rows=[])
    for i,option in moves(grids):
        trial=current.copy()
        trial[i]=option
        spans=[s for group in trial for s in group]
        header=configure(w,spans,params,64)
        data=bank.stream(w,(0,0,0),raw,header)
        elf,row=link(w,data+packet[-496323-22826:],True,source(SEED))
        report['rows'].append(dict(row,record=i,plan=SEED))
        print(i,row['total'],flush=True)
        if len(elf)<best:
            best=len(elf)
            current=trial
            report['winner']=spans
            (w/'winner.run').write_bytes(elf)
        report['cost']=r.elapsed(start)
        (w/'descent.json').write_text(json.dumps(report)+'\n')


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
