"""Reconcile arithmetic decisions, charged layouts and native output receipts."""
import json

from ..suffix import audit as prior
from ..suffix.models import r
from ..suffix.runner import compare_rows, cpu
from .models import HERE, PLANS, generate

BATCHES = {'control': ('two-strong',), 'a': ('state','recall'),
           'b': ('joint','words'), 'c': ('wide-words','wide-joint'), 'd': ('conditional',),
           'e': ('medium',), 'f': ('large',)}
SCREEN = tuple(PLANS)[:5]


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def candidates():
    screen = read('screen')['rows']
    r.check(list(screen) == list(SCREEN))
    for loss, ppm, nodes in screen.values():
        r.check(0 < loss < 524288 and [ppm,nodes] == screen['state'][1:])
    rows = []
    sources = read('sources')
    r.check(set(PLANS) == set(sources))
    for key, names in BATCHES.items():
        batch = read(key)['rows']
        r.check(len(batch) == len(names)*2)
        for j, name in enumerate(names):
            r.check([r.sha256(s.encode()).hexdigest() for s in generate(name)] == sources[name])
            a, b = batch[2*j:2*j+2]
            r.check(a['name'] == b['name'] == name)
            r.check(a['columns'] is True and b['columns'] is False)
            for field in ('main','groups','forecast'):
                r.check(a[field] == b[field])
            prior.price(a)
            prior.price(b)
            r.check(cpu(b['pair_cost']) > 0)
            rows.extend((a,b))
    r.check(len(rows) == 2*len(PLANS) == len({x['sha'] for x in rows}))
    r.check({x['name'] for x in rows} == set(PLANS))
    compare_rows([x for x in prior.candidates() if x['name']=='two-strong'], rows[:2])
    return rows


def certificate(rows):
    best = min(row['total'] for row in rows)
    return f"""import Followers

namespace Followers

def costs : List (Nat × Nat) := {[prior.price(row) for row in rows]}

def size (x : Nat × Nat) :=
  x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : costs.length = {len(rows)} ∧
    {best} ∈ costs.map size ∧
    costs.all (fun x => decide ({best} ≤ size x)) = true := by decide

theorem minimum (x : Nat × Nat) (hx : x ∈ costs) : {best} ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 x hx)

end Followers
"""


def verify():
    rows = candidates()
    r.check((HERE/'Prices.lean').read_text() == certificate(rows))
    best = min(rows,key=lambda x:x['total'])
    for name in REPLAYS:
        row = min((x for x in rows if x['name']==name),key=lambda x:x['total'])
        prior.verify_native(row,read(name+'-native'))
    r.check(best['name'] in REPLAYS)
    compare_rows([best],[read('rebuild')['winner']])
    for key in INTERRUPTED:
        failed = read(key)
        r.check(failed['sha']==best['sha'] and failed['status']==-9)
        r.check(failed['size']==0 and failed['exact'] is False)
    return best


INTERRUPTED = ('interrupted','retry')
REPLAYS = ('two-strong','joint','large')


def ledger():
    keys = ['screen', *BATCHES, 'rebuild', *INTERRUPTED, *(k+'-native' for k in REPLAYS)]
    result = {k:cpu(read(k)['cost']) for k in keys}
    r.check(min(result.values()) > 0)
    return result
