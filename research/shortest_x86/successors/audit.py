"""Bind a finite Lean price list to the measured plans and native winner."""
import hashlib
import json
from pathlib import Path
from .models import PLANS, render
from .bench import CONTROL, FEATURES, SEED, check

HERE = Path(__file__).parent
TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def read(name):
    return json.loads((HERE/name).read_text())


def sources():
    return {n: hashlib.sha256(('\0'.join((*render(n),render(n,True)[0]))).encode()).hexdigest()
            for n in PLANS}


def validate(rows):
    check([(r['name'],r['columns']) for r in rows] ==
          [(name,c) for name in PLANS for c in (True,False)])
    for a,b in zip(rows[::2],rows[1::2]):
        for k in ('main','forecast','groups'):
            check(a[k]==b[k])
        check(sum(g['coded'] for g in a['groups'])==18014432)
        for r in (a,b):
            check(r['geo']==42267 and r['main']+r['packed']+61369==r['total'])
            check(len(bytes.fromhex(r['sha']))==len(bytes.fromhex(r['forecast']))==32)
    check(rows[0]['sha']==SEED and rows[0]['forecast']==CONTROL and rows[0]['total']==569632)
    return min(rows,key=lambda r:r['total'])


def certificate(rows):
    best=validate(rows)['total']
    pairs=[(r['main'],r['packed']) for r in rows]
    return f"""import Std

namespace Successors

def prices : List (Nat × Nat) := {pairs}
def size (x : Nat × Nat) := x.1 + x.2 + 42267 + 19102
theorem checked : prices.length = {len(rows)} ∧ {best} ∈ prices.map size ∧
    prices.all (fun x => decide ({best} ≤ size x)) = true := by decide +kernel
theorem minimum (x : Nat × Nat) (hx : x ∈ prices) : {best} ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp checked.2.2 x hx)

end Successors
"""


def audit():
    rows=read('ledger.json')['rows']
    check(read('ledger.json')['features']==FEATURES)
    best=validate(rows)
    check(sources()==read('sources.json'))
    check(set(read('screen.json')['rows'])==set(PLANS))
    check((HERE/'Prices.lean').read_text()==certificate(rows))
    cached=read("cached.json")
    addition=min((r for r in rows if r["name"]!="large"),key=lambda r:r["total"])
    check(cached["cached"] and cached["exact"] and cached["size"]==3141622)
    check(cached["sha"]==addition["sha"]==rows[-2]["sha"])
    native=read('native.json')
    check(native['native'] and native['exact'] and native['status']==0)
    check(native['output']==TARGET and native['sha']==best['sha'] and native['size']==3141622)
    return best
