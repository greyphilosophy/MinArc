"""Extend the 3–5/1024 grid with seven independently priced rate bands."""
import json
from functools import cache
from . import search as s
from . import audit as prior
from .models import r
from .audit import check

HERE = s.HERE/'rates'
OLD = json.loads((s.HERE/'results.json').read_text())
CONTROL = json.loads((s.HERE/'native.json').read_text())
# Above every admissible measured budget. The initial layout must finish.
FIRST = 3141622


def theory():
    return (s.HERE/'Rates.lean').read_text().removeprefix('import Neural')


def plans():
    grid = json.loads(s.lean(theory()+'\n#eval Rates.plans\n'))
    check(len(grid)==7)
    for i,band in enumerate(grid,6):
        check(len(band)==9)
        for gains,order in band:
            check(gains[2]==i and sorted(order)==list(range(9)))
    return grid


def train(w,seed,signals,levels):
    start=r.clock()
    grid=plans()
    check(s.sha(levels)==s.LEVELS and s.sha(w/'features')==OLD['cache'])
    packet=s.setup(w,seed)
    direct=s.predict(w,signals,levels,[16,16,4])
    check(direct==s.sha(w/'direct')==OLD['direct'])
    report=dict(capture=json.loads((w/'capture.json').read_text()),seed=s.SEED,
                direct=direct,cache=OLD['cache'],bands=[])
    return finish(w,signals,levels,grid,packet,report,start)


def finish(w,signals,levels,grid,packet,report,start):
    initial=report.get('search',{})
    for band in grid:
        rate=band[0][0][2]
        winner,layout,total=0,0,FIRST
        todo=set(range(9))
        record=dict(rate=rate,rows=[])
        report['bands'].append(record)
        while todo:
            key=next(i for i in band[winner][1] if i in todo)
            todo.remove(key)
            row,winner,layout,total=s.measure(
                w,signals,levels,packet,key,band[key][0],winner,layout,total,
                f'rate-{rate}.run',False)
            check(total<FIRST)
            record['rows'].append(row)
            record.update(winner=winner,layout=layout,total=total)
            report['search']={k:v+initial.get(k,0) for k,v in r.elapsed(start).items()}
            (w/'rates.json').write_text(json.dumps(report,indent=2)+'\n')
            print(rate,key,row['main'],total,flush=True)
    return report


def select(w,report,control):
    check(s.sha(control)==CONTROL['sha'] and control.stat().st_size==OLD['total'])
    total,path,sha=OLD['total'],control,CONTROL['sha']
    for band in report['bands']:
        if band['total']<total or (band['total']==total and path==control):
            total,path=band['total'],w/f"rate-{band['rate']}.run"
            row=next(x for x in band['rows'] if x['key']==band['winner'])
            sha=row['layouts'][band['layout']]['sha']
    check(path.stat().st_size==total and s.sha(path)==sha)
    (w/'winner.run').write_bytes(path.read_bytes())
    return total,sha


def run(w,seed,control,calgary,signals,levels):
    capture=s.capture(w,signals)
    (w/'capture.json').write_text(json.dumps(capture))
    data=train(w,seed,signals,levels)
    total,sha=select(w,data,control)
    s.verify_pinned(w/'winner.run',calgary,w/'native.json',total,sha)
    return audit(w)


@cache
def old_plans():
    return s.jobs()


def validate(report,grid):
    """Replay all budget changes. A capped observation is only a lower bound."""
    old_sha,old_cuts=prior.validate(OLD,old_plans())
    prior.verify_native(dict(sha=old_sha),CONTROL)
    check(report['seed']==s.SEED and report['direct']==OLD['direct']
          and report['cache']==OLD['cache'])
    rows={(x['gains'][2],x['key']%9):x for x in OLD['rows']}
    check(len(rows)==27 and len(report['bands'])==len(grid)==7)
    winner=(OLD['total'],5,OLD['winner']%9,OLD['layout'],old_sha)
    check(rows[5,winner[2]]['layouts'][winner[3]]['sha']==old_sha)
    cuts=0
    for rate,(record,band) in enumerate(zip(report['bands'],grid,strict=True),6):
        check(record['rate']==rate and len(record['rows'])==9)
        best,key,slot,sha=FIRST,0,0,None
        todo=set(range(9))
        for x in record['rows']:
            k=x['key']
            check(type(k) is int and k==next(i for i in band[key][1] if i in todo))
            todo.remove(k)
            gains=band[k][0]
            check(x['gains']==gains and len(x['layouts'])==8)
            check(x['sources']==[s.digest(s.decoder(gains,v).encode()) for v in (True,False)])
            check(len(bytes.fromhex(x['forecast']))==32 and prior.cpu(x['cost'])>0)
            main=x['main']
            check(type(main) is int and main>0)
            check(sum(g['coded'] for g in x['groups'])==s.N-8064)
            check(abs(sum(g['ideal_bytes'] for g in x['groups'])-main)<8)
            for j,layout in enumerate(x['layouts']):
                n=layout['lower']
                check(type(n) is int and n>=0 and type(layout['cut']) is bool)
                if layout['cut']:
                    check('sha' not in layout and n==max(0,best-s.FIXED-main))
                    cuts+=1
                else:
                    size=s.FIXED+main+n
                    check(n>0 and size<best and len(bytes.fromhex(layout['sha']))==32)
                    best,key,slot,sha=size,k,j,layout['sha']
            check(sha is not None)
            rows[rate,k]=x
        check(not todo and (record['total'],record['winner'],record['layout'])==(best,key,slot))
        if best<winner[0] or (best==winner[0] and winner[1]==5):
            winner=(best,rate,key,slot,sha)
    check(len(rows)==90 and len({x['forecast'] for x in rows.values()})==90)
    return rows,winner,cuts,old_cuts


def certificate(rows,winner,bands):
    n,rate,p,l,_=winner
    check(all(type(x) is int for x in (n,rate,p,l)) and 3<=rate<=12 and 0<=p<9 and 0<=l<8)
    def vec(items):
        return '#v['+','.join(items)+']'
    def prices(x):
        values=[s.FIXED+x['main']+a['lower'] for a in x['layouts']]
        check(all(type(v) is int and v>0 for v in values))
        return vec(map(str,values))
    data=vec(vec(prices(rows[i,j]) for j in range(9)) for i in range(3,13))
    out=theory()+f'''
namespace Rates
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000
def table : Vector (Vector (Vector Nat 8) 9) 10 := {data}
def floorAt : Cost := fun i p l => table[i][p][l]
theorem attained : floorAt {rate-3} {p} {l} = {n} := by decide
theorem closure : rates.all (fun i => coversAt floorAt i {n}) = true := by decide
theorem certified (cost : Cost) (sound : ∀ r p l, floorAt r p l ≤ cost r p l)
    (exactWin : cost {rate-3} {p} {l} = {n}) :
    ∀ i j k (e : Bool), {n} ≤ cost i j k + (if e then 18 else 0) := by
  have h := minimum floorAt cost {rate-3} {p} {l} {n} sound exactWin closure
  rwa [exactWin] at h
'''
    for band in bands:
        i,j,k,b=(band[a] for a in ('rate','winner','layout','total'))
        check(all(type(v) is int for v in (i,j,k,b)) and 6<=i<=12 and 0<=j<9 and 0<=k<8)
        out+=f'''theorem band{i} : coversAt floorAt {i-3} {b} = true ∧
    floorAt {i-3} {j} {k} = {b} := by decide
'''
    return out+'end Rates\n'


def audit(folder=HERE):
    start=r.clock()
    report=json.loads((folder/'rates.json').read_text())
    rows,winner,cuts,old_cuts=validate(report,plans())
    native=json.loads((folder/'native.json').read_text())
    prior.verify_native(dict(sha=winner[-1]),native)
    s.lean(certificate(rows,winner,report['bands']))
    costs={k:prior.cpu(report[k]) for k in ('capture','search')}
    costs['native']=prior.cpu(native['cost'])
    if folder==HERE:
        control=json.loads((folder/'control.json').read_text())
        prior.verify_native(dict(sha=CONTROL['sha']),control)
        costs['control']=prior.cpu(control['cost'])
    check(min(costs.values())>0)
    minima={b['rate']:b['total'] for b in report['bands']}
    return dict(total=winner[0],rate=winner[1],pair=winner[2],layout=winner[3],
                gap=0,minima=minima,new_cuts=cuts,prior_cuts=old_cuts,cpu=costs,audit=r.elapsed(start))
