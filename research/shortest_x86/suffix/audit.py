"""Offline checks for the sealed experiment. All costs are measured in bytes."""
import json
import math
from .models import PLANS, SECOND, THIRD, FOURTH, r
from .screen import HERE
from ..champions import universe
from ..champions.geo import PIN
from ..tempering import audit as previous

BATCHES = {
    'a': ('control', 'epstein', 'routed', 'aging'),
    'b': ('overlap', 'discount', 'singletons', 'deterministic'),
    'c': ('short', 'centered', 'fast', 'long'),
    'd': ('rare', 'twice', 'discount-gate', 'regime'),
    'e': ('two-strong', 'two-rare', 'two-soft'),
    'f': ('gain-2.5','gain-2.25'),
}


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def evidence():
    for filename, menu in [('first', PLANS), ('second', SECOND), ('third', THIRD), ('fourth', FOURTH)]:
        rows=read(filename)['rows']
        r.check(list(rows)==list(menu))
        for name,(loss,raw,nodes) in rows.items():
            depth=menu[name][0] if menu[name] else 12
            r.check(0 < nodes <= (524288//8)*(depth+1))
            r.check(0 < loss < 524288 and 0 < raw < 524288)
    for name,bits in [('reference',16626856),('expanded',r.N)]:
        result=read(name)
        r.check(result['source']==PIN and result['bits']==bits)
        r.check(result.get('expanded',False)==(name=='expanded'))
        r.check(result['max_delta']==result['different']==0)
        r.check(result['reference_loss']==result['local_loss'])
    r.check(read('reference')['nodes'] < 8100000 < read('expanded')['nodes'])
    fourth=read('fourth')['rows']
    r.check(tuple(sorted(fourth,key=lambda k:fourth[k][0])[:2])==BATCHES['f'])
    second=read('second')['rows']
    r.check(tuple(sorted(second,key=lambda k:second[k][0])[:3])==BATCHES['d'][:3])
    third=read('third')['rows']
    r.check(tuple(sorted(third,key=lambda k:third[k][0])[:3])==BATCHES['e'])


def price(row):
    g,m,p=(row[k] for k in ('geo','main','packed'))
    r.check(g==42267 and all(type(x) is int and x>0 for x in (g,m,p)))
    r.check(row['total']==(g-4800)+m+4573+(18253-4)+1080+p)
    for key in ('sha','forecast'):
        r.check(len(bytes.fromhex(row[key]))==32)
    r.check(sum(x['coded'] for x in row['groups'])==r.N-8064)
    ideal=sum(x['ideal_bytes'] for x in row['groups'])
    r.check(math.isfinite(ideal) and abs(ideal-m)<8)
    return m,p


def candidates():
    evidence()
    rows=[]
    for key,names in BATCHES.items():
        batch=read(key)['rows']
        r.check(len(batch)==len(names)*2)
        for j,row in enumerate(batch):
            r.check(row['name']==names[j//2] and row['columns'] is (j%2==0))
            price(row)
            if j%2:
                for field in ('groups','forecast','main'):
                    r.check(row[field]==rows[-1][field])
            rows.append(row)
    r.check(rows[0]['sha']==previous.read('build')['sha'])
    r.check(rows[0]['forecast']==previous.read('results')['rows'][0]['trace'])
    return rows


def certificate(rows):
    best=min(row['total'] for row in rows)
    return f"""import Suffix

namespace Suffix

def prices : List (Nat × Nat) := {[price(row) for row in rows]}

def size (pair : Nat × Nat) :=
  pair.1 + pair.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem certified : prices.length = {len(rows)} ∧
    {best} ∈ prices.map size ∧
    prices.all (fun x => decide ({best} ≤ size x)) = true := by decide +kernel

theorem minimum (x : Nat × Nat) (hx : x ∈ prices) : {best} ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp certified.2.2 x hx)

end Suffix
"""


def verify_native(row, rec):
    r.check(rec['sha']==row['sha'] and rec['status']==0)
    r.check(rec['native'] is True and rec['exact'] is True)
    r.check(rec['size']==3141622 and rec['output']==universe.TARGET)


def verify():
    rows=candidates()
    r.check((HERE/'Prices.lean').read_text()==certificate(rows))
    winner=min(rows,key=lambda x:x['total'])
    verify_native(next(row for row in rows if row['name']=='discount'),read('discount-native'))
    verify_native(winner,read('native'))
    return winner
