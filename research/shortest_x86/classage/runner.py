"""Rebuild the selected winner or the full measured universe."""
import json
from ..champions.native import verify_pinned
from ..suffix import bench, screen
from ..suffix.runner import compare_rows, cpu
from ..suffix.models import r
from . import audit, relink
from .models import MENU, RELINK, render


def ledger():
    names = ('screen', 'equivalence', *MENU[1:], *RELINK, 'interrupted', 'retry', 'third')
    costs = {n: cpu(audit.read(n)['cost']) for n in names}
    for n in ('cross4096', 'native'):
        costs['prior_' + n] = cpu(audit.read(n)['cost'])
    return costs


def run(w, seed, cal, path, mode):
    start = r.clock()
    rows = audit.candidates()
    best = min(rows, key=lambda x: x['total'])
    w.mkdir()
    plans = (best['name'],)
    if mode == 'bench':
        plans = (*MENU, *RELINK)
        for key, menu in [('screen', MENU), ('equivalence', RELINK)]:
            screen.screen(w/key, path, menu, render)
            scores = json.loads((w/key/'screen.json').read_text())['rows']
            r.check(scores == audit.read(key)['rows'])
    for name in plans:
        if name in RELINK and mode == 'bench':
            relink.run(w/name, w/RELINK[name], name)
        else:
            bench.run(w/name, seed, cal, path, (name,), render)
        actual = json.loads((w/name/'results.json').read_text())['rows']
        compare_rows([x for x in rows if x['name'] == name], actual)
    data = (w/best['name']/'winner.run').read_bytes()
    r.check(len(data) == best['total'] and r.sha256(data).hexdigest() == best['sha'])
    exe = w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode == 'native':
        verify_pinned(exe, cal, w/'native.json', best['total'], best['sha'])
    return dict(winner=best, cost=r.elapsed(start))
