"""Frontier CLI integration with the shared suffix harness."""
import json
from ..champions.native import verify_pinned
from ..suffix import bench, screen
from ..suffix.runner import compare_rows, cpu
from ..suffix.models import r
from . import audit
from .models import MENU, generate


def ledger():
    costs = {key: cpu(audit.read(key)['cost'])
             for key in ('screen', *audit.BATCHES, 'attempt1', 'attempt2', 'native')}
    costs['prior_control_build'] = cpu(audit.control.read('f')['cost'])
    return costs


def run(w, seed, cal, path, mode):
    start = r.clock()
    rows = audit.candidates()
    best = min(rows, key=lambda row: row['total'])
    w.mkdir()
    batches = {'build': (best['name'],)}
    if mode == 'bench':
        screen.screen(w/'screen', path, MENU, generate)
        scores = json.loads((w/'screen/screen.json').read_text())['rows']
        r.check(scores == audit.read('screen')['rows'])
        batches = {'control': ('large',), **audit.BATCHES}
    for key, plans in batches.items():
        bench.run(w/key, seed, cal, path, plans, generate)
        actual = json.loads((w/key/'results.json').read_text())['rows']
        compare_rows([row for row in rows if row['name'] in plans], actual)
        if best['name'] in plans:
            data = (w/key/'winner.run').read_bytes()
    r.check(len(data) == best['total'] and r.sha256(data).hexdigest() == best['sha'])
    exe = w/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    if mode == 'native':
        verify_pinned(exe, cal, w/'native.json', best['total'], best['sha'])
    return dict(winner=best, cost=r.elapsed(start))
