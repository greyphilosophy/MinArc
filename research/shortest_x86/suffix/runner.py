"""Opt-in full search, digest-checked rebuild and unmodified ELF execution."""
import json
from . import audit, bench, screen
from .models import PLANS, SECOND, THIRD, FOURTH, r
from ..champions.native import verify_pinned


def compare_rows(expected, rows):
    for a,b in zip(expected,rows,strict=True):
        for k in ('name','columns','sha','forecast','total','packed','main'):
            r.check(a[k]==b[k])


def run(w,seed,cal,path,mode):
    start=r.clock()
    expected=audit.candidates()
    winner=min(expected,key=lambda row:row['total'])
    w.mkdir()
    if mode=='bench':
        for name,menu in [('first',PLANS),('second',SECOND),("third",THIRD),("fourth",FOURTH)]:
            screen.screen(w/name,path,menu)
            scores=json.loads((w/name/'screen.json').read_text())['rows']
            r.check(scores==audit.read(name)['rows'])
        for key,names in audit.BATCHES.items():
            bench.run(w/key,seed,cal,path,names)
            compare_rows(audit.read(key)['rows'],json.loads((w/key/'results.json').read_text())['rows'])
        key=next(k for k,v in audit.BATCHES.items() if winner['name'] in v)
        build=w/key
    else:
        build=w/'build'
        bench.run(build,seed,cal,path,[winner['name']])
        compare_rows([row for row in expected if row['name']==winner['name']],
                     json.loads((build/'results.json').read_text())['rows'])
    data=(build/'winner.run').read_bytes()
    r.check(len(data)==winner['total'] and r.sha256(data).hexdigest()==winner['sha'])
    exe=w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode=='native':
        verify_pinned(exe,cal,w/'native.json',winner['total'],winner['sha'])
    return dict(winner=winner,cost=r.elapsed(start))


def cpu(cost):
    return sum(cost[k] for k in ('parent','child_user','child_system'))


def ledger():
    names=['reference','expanded','first','second','third','fourth',*audit.BATCHES,'rebuild','discount-native','native']
    return {k:cpu(audit.read(k)['cost']) for k in names}
