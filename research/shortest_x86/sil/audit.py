"""Reconcile model sources, pairs, arithmetic decisions, costs and output."""
import json
from pathlib import Path

from ..followers import audit as control
from ..suffix import audit as prior
from ..suffix.runner import cpu
from ..suffix.models import r
from .models import MENU, generate

HERE = Path(__file__).resolve().parent
BATCHES = {'classes': MENU[1:4], 'review': MENU[4:]}


def read(key):
    return json.loads((HERE / (key + '.json')).read_text())


def sources():
    return {name: [r.sha256(s.encode()).hexdigest() for s in generate(name)]
            for name in MENU}


def check_pair(name, a, b):
    r.check(a['name'] == b['name'] == name)
    r.check(a['columns'] is True and b['columns'] is False)
    for k in ('main', 'groups', 'forecast'):
        r.check(a[k] == b[k])
    prior.price(a)
    prior.price(b)
    r.check(cpu(b['pair_cost']) > 0)


def candidates():
    screen = read('screen')
    r.check(cpu(screen['cost']) > 0 and tuple(screen['rows']) == MENU)
    for loss, raw, nodes in screen['rows'].values():
        r.check(0 < loss < 524288 and [raw, nodes] == screen['rows']['large'][1:])
    r.check(read('sources') == sources())
    rows = list(control.read('f')['rows'])
    check_pair('large', *rows)
    for key, names in BATCHES.items():
        batch = read(key)
        r.check(len(batch['rows']) == 2 * len(names))
        elapsed = cpu(batch['setup'])
        for j, name in enumerate(names):
            pair = batch['rows'][2*j:2*j+2]
            check_pair(name, *pair)
            elapsed += cpu(pair[1]['pair_cost'])
            rows.extend(pair)
        r.check(elapsed <= cpu(batch['cost']) + .001)
    r.check(len(set(x['sha'] for x in rows)) == 2 * len(MENU))
    return rows


def certificate(rows):
    return control.certificate(rows).replace('Followers', 'Sil')


def verify():
    rows = candidates()
    best = min(rows, key=lambda x: x['total'])
    for key in ('attempt1', 'attempt2'):
        attempt = read(key)
        r.check(attempt['sha'] == rows[0]['sha'] and attempt['status'] == -9)
        r.check(attempt['exact'] is False and cpu(attempt['cost']) > 0)
    prior.verify_native(best, read('native'))
    r.check(cpu(read('native')['cost']) > 0)
    r.check((HERE / 'Prices.lean').read_text() == certificate(rows))
    return best['name'], best['total']


if __name__ == '__main__':
    print(verify())
