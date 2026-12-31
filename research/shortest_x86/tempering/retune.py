"""Final local pass with the fitted prior and an explicit parameter penalty."""
from pathlib import Path
import json
from .records import probe
import sys
from .global_fit import configure
from .combine import schedules
from .build import r, bank, price_pair, setup
from .search import SEED



def fit(w,spans,params,raw):
    src=configure(w,spans,params,64)
    flags=(w/'reader').read_text().split('#include "composition.h"')[0].replace('#include "patch.h"','')
    return probe(w,flags+'#define REFINE\n#define REGULARIZE\n',src,raw).decode()


def run(w,pool,seed,cal):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    raw=(cal/'geo').read_bytes()
    previous=json.loads(pool.read_text())
    params=previous['params']
    initial=previous['schedules'][4]
    out=fit(w,initial,params,raw)
    grids=schedules(out,base=initial)
    report=dict(screen=r.elapsed(start),log=out,schedules=grids,rows=[])
    for idx,spans in enumerate(grids):
        header=configure(w,spans,params,64)
        data=bank.stream(w,(0,0,0),raw,header)
        price_pair(w, packet, data, report, start, 'retune.json',
                   plan=SEED, index=idx)


if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
