"""Private full-stream experiment. Archive only aggregate receipts."""
from hashlib import sha256
import json
from pathlib import Path
from ..champions.native import verify_pinned
from ..suffix import bench, screen, audit
from ..suffix.models import r
from .models import generate, MENU

HERE = Path(__file__).resolve().parent
BATCHES = (('joint','credit','escape'), ('width','ghost','pool'),
           ('regime','blend','share'), ('shared',))
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def read(path):
    return json.loads(path.read_text())


def digest(name):
    return sha256('\0'.join(generate(name)).encode()).hexdigest()


def cpu(cost):
    return sum(cost[k] for k in ('parent','child_user','child_system'))


def validate(rows):
    pairs = {}
    for row in rows:
        audit.price(row)
        key = row['name'], row['columns']
        r.check(type(key[1]) is bool and key not in pairs)
        pairs[key] = row
    r.check(set(pairs) == {(n,c) for n in MENU for c in (True,False)})
    for n in MENU:
        for k in ('main','forecast','groups'):
            r.check(pairs[n,True][k] == pairs[n,False][k])
    return [pairs[n,c] for n in MENU for c in (True,False)]


def certificate(rows):
    # The index order is fixed by validate, independent of job completion order.
    prices = [(x['main'],x['packed']) for x in validate(rows)]
    best = min(x['total'] for x in rows)
    return f"""namespace Learning
def prices : List (Nat × Nat) := {prices}
def size (x : Nat × Nat) := x.1 + x.2 + 37467 + 4573 + 18249 + 1080
theorem attained : prices.length = 20 ∧ {best} ∈ prices.map size ∧
    prices.all (fun x => decide ({best} ≤ size x)) = true := by decide
theorem minimum (x : Nat × Nat) (h : x ∈ prices) : {best} ≤ size x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2.2 x h)
end Learning
"""


def verify():
    data = read(HERE/'results.json')
    rows = validate(data['rows'])
    r.check(data['sources'] == {n:digest(n) for n in MENU})
    r.check(certificate(rows) == (HERE/'Prices.lean').read_text())
    winner = min(rows,key=lambda x:x['total'])
    native = data['native']
    r.check(native['exact'] and native['native'] and native['status']==0)
    r.check(native['sha']==winner['sha'] and native['output']==OUTPUT and native['size']==3141622)
    r.check(set(data['screen']['rows'])==set(MENU))
    for loss,ppm,nodes in data['screen']['rows'].values():
        r.check(0 < loss < 524288 and 0 < ppm < 524288 and nodes>0)
    r.check(len(data['setup'])==len(BATCHES))
    r.check(len(data['extra'])>=3)
    for rec in data['extra']:
        r.check(rec['sha']==winner['sha'] and rec['status']==-9 and not rec['exact'])
    for names,setup,cost in zip(BATCHES,data['setup'],data['batches']):
        pairs=sum(cpu(x['pair_cost']) for x in rows if not x['columns'] and x['name'] in names)
        r.check(0 < cpu(setup) and 0 <= cpu(cost)-cpu(setup)-pairs < 1)
    costs = [data['screen']['cost'],*data['batches'],native['cost']]
    costs.extend(rec['cost'] for rec in data['extra'])
    r.check(len(data['batches'])==len(BATCHES) and all(cpu(c)>0 for c in costs))
    return dict(name=winner['name'],total=winner['total'],sha=winner['sha'],
                cpu=sum(map(cpu,costs)),offers=len(rows))


def run(mode,*paths):
    if mode=='audit':
        return verify()
    if mode=='screen':
        w,path=paths
        screen.screen(w,path,MENU,generate)
        return read(w/'screen.json')
    w,seed,cal,path=paths
    w.mkdir()
    rows=[]
    batches=[]
    for i,names in enumerate(BATCHES):
        d=w/str(i)
        bench.run(d,seed,cal,path,names,generate)
        result=read(d/'results.json')
        rows.extend(result['rows'])
        batches.append(result['cost'])
    winner=min(validate(rows),key=lambda x:x['total'])
    index=next(i for i,names in enumerate(BATCHES) if winner['name'] in names)
    exe=w/str(index)/'winner.run'
    r.check(sha256(exe.read_bytes()).hexdigest()==winner['sha'])
    (w/'Prices.lean').write_text(certificate(rows))
    total=sum(map(cpu,batches))
    if mode=='native':
        verify_pinned(exe,cal,w/'native.json',winner['total'],winner['sha'])
        total+=cpu(read(w/'native.json')['cost'])
    return dict(winner=winner,cpu=total)
