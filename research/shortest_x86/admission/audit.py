"""Validate the measured search domain and bind its prices to Lean."""
import hashlib
import json
from pathlib import Path
from .models import PLANS, render
from .measure import SEED, check

HERE=Path(__file__).parent
TARGET='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def read(name):
    return json.loads((HERE/name).read_text())


def sources():
    return {n:hashlib.sha256('\0'.join(render(n)).encode()).hexdigest() for n in PLANS}


def validate(records):
    check([x['name'] for x in records]==list(PLANS))
    rows=[]
    for entry in records:
        check(len(bytes.fromhex(entry['forecast']))==32)
        check([g['coded'] for g in entry['groups']]==[15875936,2138496])
        a,b=entry['rows']
        check(a['columns'] is True and b['columns'] is False and a['main']==b['main'])
        for r in (a,b):
            check(r['geo']==42267 and r['total']==61369+r['main']+r['packed'])
            check(len(bytes.fromhex(r['sha']))==32 and min(r['main'],r['packed'])>0)
            rows.append(dict(r,name=entry['name']))
    check(rows[0]['sha']==SEED and rows[0]['total']==569449)
    check(records[0]['forecast']=='aa3b77c2c080873d60ede3124d2d20e78fdf880387c26e09148a9b3070f2cde8')
    return rows


def certificate(records):
    rows=validate(records)
    best=min(r['total'] for r in rows)
    pairs=[(r['main'],r['packed']) for r in rows]
    return f"""import Std

namespace Admission
def prices : List (Nat × Nat) := {pairs}
def size (p : Nat × Nat) := 42267 + 19102 + p.1 + p.2
theorem checked : prices.length = 8 ∧ {best} ∈ prices.map size ∧
    prices.all (fun p => decide ({best} ≤ size p)) = true := by decide +kernel

theorem minimum (x : Nat × Nat) (hx : x ∈ prices) : {best} ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp checked.2.2 x hx)
end Admission
"""


def audit():
    records=read('ledger.json')
    check(read('sources.json')==sources())
    check((HERE/'Prices.lean').read_text()==certificate(records))
    winner=min(validate(records),key=lambda r:r['total'])
    native=read('native.json')
    check(native['native'] and native['exact'] and native['status']==0)
    check(native['sha']==winner['sha'] and native['size']==3141622 and native['output']==TARGET)
    return winner
