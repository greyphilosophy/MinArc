"""Bind the finite Lean table to charged layouts and standalone receipts."""
import hashlib
import json
from pathlib import Path
from .model import MENU, render
from ..tempering.build import r

HERE = Path(__file__).resolve().parent
CONTROL = '3d4033534b28c58674a55b42152df40c1282e5bbdc8d573438f690c0b6d38849'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def read(path):
    return json.loads(path.read_text())


def collect(out, menu=MENU):
    return {n: dict(forecast=read(out/n/'results.json'),
                    layouts=read(out/(n+'-keys')/'repack.json')) for n in menu}


def validate(data, menu=MENU, renderer=render):
    r.check(list(data) == list(menu))
    rows = []
    for n in menu:
        f, layouts = data[n]['forecast'], data[n]['layouts']
        r.check(layouts['sources'] == [hashlib.sha256(s.encode()).hexdigest()
                                       for s in renderer(n)])
        a, b = f['rows']
        r.check(a['main'] == b['main'] and a['forecast'] == b['forecast'])
        r.check(a['groups'] == b['groups'] and
                sum(g['coded'] for g in a['groups']) == 18022496 - 8064)
        keys = [(c,k) for c in (True,False) for k in (0,87)]
        r.check([(x['columns'], x['key']) for x in layouts['rows']] == keys)
        for x in layouts['rows']:
            ref = a if x['columns'] else b
            r.check(ref['geo'] == 42267 and ref['name'] == n)
            if not x['key']:
                r.check(all(ref[k] == x[k] for k in ('columns','packed','total','sha')))
            r.check(x['total'] == ref['main'] + x['packed'] + 61369)
            rows.append(dict(x, name=n, main=ref['main']))
    r.check(min(rows[:4], key=lambda x:x['total'])['sha'] == CONTROL)
    return rows


def certificate(rows, menu=MENU, namespace='FisherPrices'):
    cases = ' | '.join(menu)
    modes = ', '.join(('Mode.' if not i else '.')+n for i,n in enumerate(menu))
    def line(x):
        return f"((.{x['name']},{str(x['columns']).lower()},{x['key']}),{x['main']},{x['packed']})"
    table = ',\n  '.join(map(line, rows))
    best = min(rows, key=lambda x:x['total'])
    cost = best['total']
    return f"""import Std
namespace {namespace}
inductive Mode where
  | {cases}
  deriving DecidableEq
def keys := [{modes}].flatMap fun m =>
  [true,false].flatMap fun c => [0,87].map fun k => (m,c,k)
def charges : List ((Mode × Bool × Nat) × Nat × Nat) := [
  {table}]
def totals := charges.map fun x =>
  x.2.1 + x.2.2 + (42267 - 4800) + 4573 + 18249 + 1080
theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = {4*len(menu)} := by decide
theorem attained : totals[{rows.index(best)}]? = some {cost} ∧
    totals.all (fun n => decide ({cost} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {cost} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end {namespace}
"""


def receipts(data, rows, menu):
    for label in menu:
        subset = [x for x in rows if x['name'] == label]
        best = min(subset, key=lambda x:x['total'])
        receipt = data[label]
        r.check(receipt['native'] and receipt['exact'] and receipt['status'] == 0)
        r.check(receipt['sha'] == best['sha'] and receipt['size'] == 3141622
                and receipt['output'] == OUTPUT)


def check(data):
    rows = validate(data['grid'])
    receipts(data, rows, MENU)
    return certificate(rows)


def audit():
    r.check(check(read(HERE/'results.json')) == (HERE/'FisherPrices.lean').read_text())
