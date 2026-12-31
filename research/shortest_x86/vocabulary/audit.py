"""Offline audit of the measured vocabulary alternatives."""
import json
from ..followers import audit as previous
from ..suffix import audit as suffix
from ..suffix.models import r
from ..suffix.runner import cpu
from .models import HERE, PLANS, generate

BASE = ('two-strong','state','words','medium','large')


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def diagnostic(p,d):
    possible = p['tokens']-p['distinct']
    r.check(0 < p['once'] < p['distinct'] < p['tokens'])
    r.check(d['possible'] == possible)
    r.check(PLANS['fifo32768'] >= p['distinct'])
    r.check(set(d['thresholds']) == {'90','95','99','100'})
    r.check(list(d['thresholds'].values()) == sorted(d['thresholds'].values()))
    for percent, (before,after) in d['boundary'].items():
        r.check(before*100 < int(percent)*possible <= after*100)
    r.check(set(d['boundary']) == set(d['thresholds']))
    r.check(d['prices']['0'] == d['thresholds']['100'])
    for n,popular,fifo,hot in p['rows']:
        r.check(0 < popular <= p['tokens'])
        r.check(0 < fifo <= possible and 0 < hot <= possible)
        if n >= p['distinct']:
            r.check(fifo == hot == possible)
        if str(n) in d['hits']:
            actual = d['hits'][str(n)]
            r.check(0 <= actual <= possible)
            for percent,threshold in d['thresholds'].items():
                r.check((n >= threshold) == (100*actual >= int(percent)*possible))


def candidates():
    diagnostic(read('profile'),read('distance'))
    rows = [x for x in previous.candidates() if x['name'] in BASE]
    r.check(len(rows) == 2*len(BASE))
    for name, hashes in read('sources').items():
        r.check(hashes == [r.sha256(x.encode()).hexdigest() for x in generate(name)])
    r.check(set(read('sources')) == set(PLANS))
    for name in PLANS:
        a,b = read(name)['rows']
        r.check(a['name'] == b['name'] == name)
        r.check(a['columns'] is True and b['columns'] is False)
        for field in ('forecast','main','groups'):
            r.check(a[field] == b[field])
        suffix.price(a)
        suffix.price(b)
        if name in ('wrap5120','reset5120'):
            r.check(read(name)['reused'] == 'fifo5120')
            for field in ('forecast','groups','main'):
                r.check(a[field]==read('fifo5120')['rows'][0][field])
        r.check(cpu(b['pair_cost']) > 0)
        rows.extend((a,b))
    r.check(len({x['sha'] for x in rows}) == len(rows))
    return rows


def certificate(rows):
    return previous.certificate(rows).replace('Followers','Vocabulary')


def verify():
    rows = candidates()
    r.check((HERE/'Prices.lean').read_text() == certificate(rows))
    best = min(rows,key=lambda x:x['total'])
    if best['name'] in BASE:
        r.check(best == previous.verify())
    else:
        suffix.verify_native(best,read('native'))
    return best


def ledger():
    costs = {k:cpu(read(k)['cost']) for k in ('profile','distance',*PLANS)}
    costs['pilot'] = sum(cpu(v) for v in read('pilot').values())
    if (HERE/'native.json').exists():
        costs['native'] = cpu(read('native')['cost'])
    return costs
