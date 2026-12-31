"""Regenerate full forecasts, both layouts and optional native output."""
import json

from ..champions.native import verify_pinned
from ..suffix import bench
from ..suffix.models import r
from ..suffix.runner import compare_rows
from . import audit, attribute, activity
from .models import RELABEL, generate


def run(w,seed,cal,path,mode):
    start = r.clock()
    rows = audit.candidates()
    winner = min(rows,key=lambda x:x['total'])
    if mode in ('joint','adaptive'):
        winner = min((row for row in rows if row['name']==mode),key=lambda x:x['total'])
    w.mkdir()
    names = audit.NAMES+RELABEL if mode=='bench' else [winner['name']]
    for name in names:
        bench.run(w/name,seed,cal,path,[name],generate)
        compare_rows([row for row in rows if row['name']==name],
                     json.loads((w/name/'results.json').read_text())['rows'])
    if mode=='bench':
        actual = attribute.measure(w/'loss',{n:w/n/'forecast' for n in audit.NAMES})
        expected = audit.read('loss')['rows']
        for n in audit.NAMES:
            for a,b in zip(actual[n],expected[n],strict=True):
                r.check(a[:2]==b[:2] and abs(a[2]-b[2])<.0001)
        for name,key in (('joint','activity'),('adaptive','moving')):
            digest = audit.read(name)['rows'][0]['forecast']
            r.check(activity.measure(w/key,path,digest,name)==audit.read(key)['metrics'])
    data = (w/winner['name']/'winner.run').read_bytes()
    r.check(len(data)==winner['total'] and r.sha256(data).hexdigest()==winner['sha'])
    exe = w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode in ('native','joint','adaptive'):
        verify_pinned(exe,cal,w/'native.json',winner['total'],winner['sha'])
    return dict(winner=winner,cost=r.elapsed(start))


ledger = audit.ledger
