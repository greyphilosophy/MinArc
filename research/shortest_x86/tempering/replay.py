"""Rebuild the first measured minimum from the seed, without any trace."""
import json
import sys
from pathlib import Path

from . import audit
from .build import bank, link, r, setup
from .global_fit import configure
from .search import SEED, source
from ..champions.native import verify_pinned


def rebuild(w, seed, cal, execute=True):
    start = r.clock()
    expected = min(audit.candidates(), key=lambda row: row['total'])
    r.check(tuple(expected['plan']) == SEED)
    w.mkdir()
    packet = setup(w, seed, cal)
    spans = audit.read('descent')['winner']
    header = configure(w, spans, audit.read('pool')['params'], 64)
    geo = bank.stream(w, (0,0,0), (cal/'geo').read_bytes(), header)
    elf, row = link(w, geo+packet[-496323-22826:], expected['columns'], source(SEED))
    r.check(all(expected[k] == v for k,v in row.items()))
    path = w/'winner.run'
    path.write_bytes(elf)
    path.chmod(0o700)
    receipt = dict(row, cost=r.elapsed(start))
    (w/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(receipt, flush=True)
    if execute:
        verify_pinned(path, cal, w/'native.json', expected['total'], expected['sha'])


if __name__=='__main__':
    if len(sys.argv) not in (4,5) or (len(sys.argv)==5 and sys.argv[4]!='--build-only'):
        raise SystemExit('replay WORKDIR SEED CALGARY [--build-only]')
    rebuild(*(Path(x).resolve() for x in sys.argv[1:4]),execute=len(sys.argv)==4)
