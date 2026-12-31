"""Verify the recorded trajectory before passing integer prices to Lean."""
import json
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from .search import BASE, FIXED, SEED, N, HERE, jobs, lean, decoder, digest, r


def check(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent neural price evidence')


def validate(report,plans):
    check(report['seed']==SEED and len(report['rows'])==27)
    check(report['cache']=='03d099535391edc8220bb83e4ecf94082e1319694bc41f1abe267caeb4426090')
    check(report['direct']=='57607fee5cfc11c165b3832445df3fbfe63b39cc9ef26f9abafa411b34d9efdd')
    todo=set(range(27))
    winner,layout,total,sha=0,0,BASE,SEED
    forecasts=set()
    cuts=0
    for row in report['rows']:
        k=row['key']
        check(type(k) is int and k==next(i for i in plans[winner][1] if i in todo))
        todo.remove(k)
        gains=plans[k][0]
        check(gains==row['gains'])
        check(row['sources']==[digest(decoder(gains,x).encode()) for x in (True,False)])
        check(len(bytes.fromhex(row['forecast']))==32)
        forecasts.add(row['forecast'])
        main=row['main']
        check(type(main) is int and main>0 and cpu(row['cost'])>0)
        check(sum(x['coded'] for x in row['groups'])==N-8064)
        check(abs(sum(x['ideal_bytes'] for x in row['groups'])-main)<8)
        check(len(row['layouts'])==8)
        for idx,rec in enumerate(row['layouts']):
            n=rec['lower']
            check(type(n) is int and n>=0 and type(rec['cut']) is bool)
            initial=k==0 and idx==0
            if rec['cut']:
                cuts+=1
                check(not initial and 'sha' not in rec and n==max(0,total-FIXED-main))
            else:
                check(n>0 and len(bytes.fromhex(rec['sha']))==32)
                new=FIXED+main+n
                check((new==BASE and rec['sha']==SEED) if initial else new<total)
                winner,layout,total,sha=k,idx,new,rec['sha']
    check(not todo and (winner,layout,total)==(report['winner'],report['layout'],report['total']))
    check(len(forecasts)==27)
    return sha,cuts


def certificate(report):
    rows=sorted(report['rows'],key=lambda x:x['key'])
    mains=[x['main'] for x in rows]
    prices=[[a['lower'] for a in x['layouts']] for x in rows]
    check(len(mains)==27 and all(type(x) is int and x>0 for x in mains))
    check(all(len(p)==8 and all(type(x) is int and x>=0 for x in p) for p in prices))
    w,l,n=(report[k] for k in ('winner','layout','total'))
    check(all(type(x) is int for x in (w,l,n)) and 0<=w<27 and 0<=l<8)
    arrays=','.join('#v'+str(p) for p in prices)
    return f'''
namespace Neural
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000
def payloads : Vector Nat 27 := #v{mains}
def costs : Vector (Vector Nat 8) 27 := #v[{arrays}]
def payload (m : Model) := payloads[m]
def floorAt (m : Model) (l : Layout) := costs[m][l]
theorem attained : price payload floorAt {w} {l} false = {n} := by decide
theorem closure : closed payload floorAt {n} = true := by decide
theorem measured (packed : Model → Layout → Nat)
    (sound : ∀ m l, floorAt m l ≤ packed m l)
    (exactWin : packed {w} {l} = floorAt {w} {l}) :
    ∀ edit l e, price payload packed {w} {l} false ≤ price payload packed (normalize edit) l e := by
  have ok : price payload packed {w} {l} false = {n} := by
    unfold price
    rw [exactWin]
    exact attained
  intro edit l e
  exact minimum payload floorAt packed {w} {l} {n} sound ok closure (normalize edit) l e
end Neural
'''


def audit(folder=HERE):
    start=r.clock()
    report=json.loads((folder/'results.json').read_text())
    sha,cuts=validate(report,jobs())
    native=json.loads((folder/'native.json').read_text())
    verify_native(dict(sha=sha),native)
    lean(certificate(report))
    costs=dict(capture=cpu(report['capture']),search=cpu(report['search']),native=cpu(native['cost']))
    if folder == HERE:
        for attempt in ('interrupted','retry','third','fourth'):
            failed=json.loads((folder/(attempt+'.json')).read_text())
            check(failed['status']==-9 and failed['sha']==sha and failed['exact'] is False)
            costs[attempt]=cpu(failed['cost'])
    check(min(costs.values())>0)
    return dict(total=report['total'],model=report['winner'],layout=report['layout'],
                gap=0,cuts=cuts,cpu=costs,audit=r.elapsed(start))
