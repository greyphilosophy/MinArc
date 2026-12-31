"""Reprice per-record winners in the real reader, including their descriptions."""
import json
from pathlib import Path
import sys

from .build import audit, bank, price_pair, project, r, setup
from .search import SEED


def schedules(log,wide=None,prior=None,prior64=None,base=None):
    rows=iter(log.splitlines())
    more=iter(wide.splitlines()) if wide else None
    initial=base or audit.read('compact')['trials'][7][1]
    if prior:
        initial=schedules(prior,prior64)[4]
    groups=[]
    for span in initial:
        if span[0]<0:
            groups.append([span])
        else:
            groups[-1].append(span)
    grids=[[] for _ in range(6)]
    for head,*body in groups:
        length,price=next(rows).split()
        r.check(int(length)==head[0])
        options=[(float(price),body)]
        if more:
            r.check(next(more).split()==[length,price])
        for stream in [rows]*3+([more]*3 if more else []):
            loss,*raw=next(stream).split()
            parts=[list(map(int,raw[j:j+3])) for j in range(0,len(raw),3)]
            r.check(1<=len(parts)<=4 and all(len(p)==3 for p in parts))
            r.check(all(n>=32 and 2<=k<=(64 if stream is more or prior64 or base else 28) and 8<=m<=248 for n,k,m in parts))
            r.check(sum(x[0] for x in parts)==sum(x[0] for x in body))
            options.append((float(loss),parts))
        choices=options[-3:]
        for rent,extra in [(12,0),(23,6),(32,12)]:
            def cost(item):
                bits,parts=item
                return bits+rent*len(parts)+extra*sum(
                    (n%16!=0)+(k%2!=0)+(m&(m-1)!=0) for n,k,m in parts)
            choices.append(min(options,key=cost))
        for spans,(_,parts) in zip(grids,choices):
            spans.extend([head,*parts])
    r.check(next(rows,None) is None)
    if more:
        r.check(next(more,None) is None)
    return grids


def combine(w,log,seed,cal,wide=None,prior=None,prior64=None):
    start=r.clock()
    w.mkdir()
    packet=setup(w,seed,cal)
    raw=(cal/'geo').read_bytes()
    grids=schedules(log.read_text(),wide.read_text() if wide else None,
                    prior.read_text() if prior else None,
                    prior64.read_text() if prior64 else None)
    report=dict(rows=[],schedules=grids)
    for idx,spans in enumerate(grids):
        project.bind(w,spans)
        if wide or prior64:
            reader=w/'reader'
            reader.write_text(reader.read_text().replace('#define ORDER 28','#define ORDER 64'))
        data=bank.stream(w,(0,0,0),raw)
        price_pair(w, packet, data, report, start, 'combined.json',
                   plan=SEED, index=idx, order=64 if wide or prior64 else 28)


if __name__=='__main__':
    combine(*(Path(x).resolve() for x in sys.argv[1:]))
