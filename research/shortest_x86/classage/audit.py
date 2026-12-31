"""Reconcile the control and three new pairs with the measured certificate."""
import json
from pathlib import Path
from ..followers.audit import certificate as prices
from ..sil.audit import check_pair
from ..suffix.audit import verify_native
from ..suffix.models import r
from ..suffix.runner import cpu
from ..vocabulary.models import HERE as VOCAB
from .models import MENU, RELINK, render

HERE = Path(__file__).resolve().parent


def read(name):
    directory = VOCAB if name in ('cross4096', 'native') else HERE
    return json.loads((directory / (name + '.json')).read_text())


def sources():
    return {n: [r.sha256(s.encode()).hexdigest() for s in render(n)] for n in (*MENU, *RELINK)}


def candidates():
    scores = read('screen')['rows']
    r.check(tuple(scores) == MENU and read('sources') == sources())
    rows = []
    for n in MENU:
        loss, ppm, nodes = scores[n]
        r.check(0 < loss < 524288 and [ppm, nodes] == scores[MENU[0]][1:])
        batch = read(n)
        a, b = batch['rows']
        check_pair(n, a, b)
        r.check(cpu(batch['cost']) + .001 >= cpu(batch['setup']) + cpu(b['pair_cost']))
        rows.extend((a, b))
    check = read('equivalence')['rows']
    r.check(tuple(check) == tuple(RELINK))
    for n, parent in RELINK.items():
        r.check(check[n] == scores[parent])
        batch = read(n)
        r.check(batch['reused'] == parent)
        a, b = batch['rows']
        check_pair(n, a, b)
        old = read(parent)['rows'][0]
        r.check(all(a[k] == old[k] for k in ('forecast', 'main', 'groups')))
        r.check(cpu(batch['cost']) >= cpu(b['pair_cost']))
        rows.extend((a, b))
    r.check(len({row['sha'] for row in rows}) == len(rows))
    return rows


def certificate(rows):
    return prices(rows).replace('Followers', 'ClassAge')


def verify():
    rows = candidates()
    best = min(rows, key=lambda x: x['total'])
    for key in ('interrupted', 'retry', 'third'):
        rec = read(key)
        r.check(rec['sha'] == best['sha'] and rec['status'] == -9)
        r.check(rec['exact'] is False and cpu(rec['cost']) > 0)
    verify_native(best, read('native'))
    r.check((HERE/'Prices.lean').read_text() == certificate(rows))
    return best['name'], best['total']
