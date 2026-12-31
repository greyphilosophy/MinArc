"""Recompute the word trace analysis or reproduce the full experiment."""
import json
from ..champions.native import verify_pinned
from ..suffix import bench
from ..suffix.models import r
from ..suffix.runner import compare_rows
from . import audit, profile, distance
from .models import PLANS, generate


def run(w,seed,cal,path,mode):
    start = r.clock()
    rows = audit.candidates()
    winner = min(rows,key=lambda x:x['total'])
    w.mkdir()
    if mode == 'bench':
        for key,fn in [('profile',profile.profile),('distance',distance.measure)]:
            measured = fn(path)
            (w/(key+'.json')).write_text(json.dumps(measured,indent=2)+'\n')
            expected = audit.read(key)
            del measured['cost'], expected['cost']
            r.check(measured == expected)
    names = (*audit.BASE,*PLANS) if mode=='bench' else [winner['name']]
    for name in names:
        bench.run(w/name,seed,cal,path,[name],generate)
        compare_rows([row for row in rows if row['name']==name],
                     json.loads((w/name/'results.json').read_text())['rows'])
    data = (w/winner['name']/'winner.run').read_bytes()
    r.check(len(data)==winner['total'] and r.sha256(data).hexdigest()==winner['sha'])
    exe = w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode=='native':
        verify_pinned(exe,cal,w/'native.json',winner['total'],winner['sha'])
    return dict(winner=winner,cost=r.elapsed(start))


ledger = audit.ledger
