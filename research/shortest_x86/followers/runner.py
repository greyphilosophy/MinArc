"""Reproduce the pinned search or build and verify one selected candidate."""
import json
from ..champions.native import verify_pinned
from ..suffix import screen, bench
from ..suffix.models import r
from ..suffix.runner import compare_rows
from . import audit
from .models import generate


def run(w,seed,cal,path,mode):
    start = r.clock()
    rows = audit.candidates()
    if mode == 'joint':
        rows = [x for x in rows if x['name']=='joint']
    if mode == 'obligations':
        from . import obligations
        plan = obligations.run()
        r.check(plan['status'] == 'optimal')
        winner = obligations.index(rows)[plan['winner']]
    else:
        winner = min(rows,key=lambda row:row['total'])
    w.mkdir()
    if mode == 'bench':
        screen.screen(w/'screen',path,audit.SCREEN,generate)
        scores = json.loads((w/'screen/screen.json').read_text())['rows']
        r.check(scores == audit.read('screen')['rows'])
        batches = audit.BATCHES
    elif mode == 'obligations':
        # A single encode yields both layouts. Follow the Lean order once per model.
        names = dict.fromkeys(key.split(':')[0] for key in plan['queue'])
        batches = {name: (name,) for name in names}
    else:
        batches = {'build':(winner['name'],)}
    for key,names in batches.items():
        bench.run(w/key,seed,cal,path,names,generate)
        compare_rows([row for row in rows if row['name'] in names],
                     json.loads((w/key/'results.json').read_text())['rows'])
        if winner['name'] in names:
            data = (w/key/'winner.run').read_bytes()
    r.check(len(data)==winner['total'] and r.sha256(data).hexdigest()==winner['sha'])
    exe = w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode in ('native','joint','obligations'):
        verify_pinned(exe,cal,w/'native.json',winner['total'],winner['sha'])
    return dict(winner=winner,cost=r.elapsed(start))


ledger = audit.ledger
