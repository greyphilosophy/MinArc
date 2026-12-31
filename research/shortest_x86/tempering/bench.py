"""Reproduce the bounded experiment from a pinned seed and teacher cache."""
import json
from pathlib import Path

from . import audit, combine, cross, descent, finish, global_fit, headers, pool
from . import records, retune, search
from .build import r


def log(root, name):
    return root/name/'records.txt'


def screen_records(root, cal):
    records.candidates(root/'recs', cal, 28)
    records.candidates(root/'wide', cal, 64)
    records.candidates(root/'fine', cal, 28, log(root,'recs'))
    records.candidates(root/'fine64', cal, 64, log(root,'recs'), log(root,'wide'))


def price_records(root, seed, cal):
    narrow, wide = log(root,'recs'), log(root,'wide')
    combine.combine(root/'grid', narrow, seed, cal)
    combine.combine(root/'large', narrow, seed, cal, wide=wide)
    combine.combine(root/'rf28', log(root,'fine'), seed, cal, prior=narrow)
    combine.combine(root/'rf64', log(root,'fine64'), seed, cal, prior=narrow, prior64=wide)
    headers.headers(root/'headers', root/'large/combined.json', seed, cal)
    global_fit.run(root/'global', root/'rf64/combined.json', seed, cal)
    pool.run(root/'pool', root, seed, cal)
    retune.run(root/'retune', root/'pool/pool.json', seed, cal)
    descent.run(root/'descent', root, seed, cal)


def check(root):
    for name in ('recs','wide','fine','fine64'):
        r.check(log(root,name).read_bytes()==(audit.HERE/(name+'.txt')).read_bytes())
    for name in (*cross.GROUPS, 'headers', 'global', 'pool', 'retune', 'descent',
                 'trials', 'cross', 'finish'):
        report = 'results' if name=='trials' else name
        filename = 'combined' if name in cross.GROUPS else report
        rows = json.loads((root/name/(filename+'.json')).read_text())['rows']
        expected = audit.read(report)['rows']
        for row,ref in zip(rows,expected,strict=True):
            r.check(row['sha']==ref['sha'] and audit.check_price(row)==audit.check_price(ref))
    return min(audit.candidates(), key=lambda row:row['total'])


def run(root, seed, cal, cache):
    start = r.clock()
    root.mkdir()
    search.search(root/'trials',cache,seed,cal)
    screen_records(root,cal)
    price_records(root,seed,cal)
    cross.cross(root/'cross',root,cache,seed,cal)
    finish.finish(root/'finish',root,seed,cal)
    winner = check(root)
    return dict(winner=winner,cost=r.elapsed(start))
