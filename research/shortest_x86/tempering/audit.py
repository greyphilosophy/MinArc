"""Check physical byte accounting and regenerate the finite Lean witness."""
import json
from pathlib import Path

from .combine import schedules
from .cross import GROUPS, shortlist
from .global_fit import family
from .pool import choices, records
from .descent import moves
from .search import SEED, source, r, PIN
from ..champions import universe

HERE = Path(__file__).resolve().parent



def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def check_price(row):
    source(row['plan'])
    r.check(type(row['columns']) is bool)
    r.check(len(bytes.fromhex(row['sha']))==32)
    g,m,p = (row[k] for k in ('geo','main','packed'))
    r.check(all(type(x) is int and x>0 for x in (g,m,p)) and g>=4800)
    r.check(row['total']==g-4800+m+4573+18249+p+1080)
    return g,m,p


def candidates():
    narrow,wide,fine,fine64=[(HERE/(x+'.txt')).read_text()
                             for x in ('recs','wide','fine','fine64')]
    grids=[schedules(narrow),schedules(narrow,wide),
           schedules(fine,prior=narrow),schedules(fine64,prior=narrow,prior64=wide)]
    rows=[]
    for name,grid in zip(GROUPS,grids):
        report=read(name)
        r.check(grid==report['schedules'] and len(report['rows'])==12)
        for j,row in enumerate(report['rows']):
            r.check(row['index']==j//2 and row['columns']==(j%2==0))
            r.check(tuple(row['plan'])==SEED and row['main']==496323)
            r.check(row.get('order',28)==(64 if name in ('large','rf64') else 28))
            if j%2:
                r.check(row['geo']==rows[-1]['geo'])
            rows.append(row)
    main=read('results')['rows']
    r.check(len(main)==18 and main[0]['sha']==PIN)
    r.check(len(set(tuple(row['plan']) for row in main))==9)
    for j,row in enumerate(main):
        r.check(row['geo']==42493 and row['columns']==(j%2==0))
        if j%2:
            for key in ('main','trace','plan','long','short'):
                r.check(row[key]==main[j-1][key])
    rows.extend(main)
    groups={name:read(name) for name in (*GROUPS,'global','pool')}
    headers=read('headers')
    global_fit=groups['global']
    pool=groups['pool']
    plans=list(dict.fromkeys(tuple(x) for x in choices(
        [s for group in grids for s in group],pool['losses'])))
    r.check(json.loads(json.dumps(plans))==pool['schedules'])
    r.check(pool['params']==global_fit['trajectory'][-1][1:])
    r.check(len(headers['options'])==6)
    for j,(mode,common,spans,_) in enumerate(headers['options']):
        r.check(mode==j//2+1 and common==(j%2==0))
        r.check(len(spans)==len(grids[1][4]))
        for (n,k,m),base in zip(spans,grids[1][4]):
            if base[0]<0:
                r.check(n==base[0] and (8<=k<=30 if mode&1 else k==0))
                r.check(0<=m<=(20 if mode&2 else 0))
            else:
                r.check([n,k,m]==base)
    for group,options in [(headers,headers['options']),(global_fit,family(global_fit)),
                          (pool,plans)]:
        r.check(len(group['rows'])==2*len(options))
        for j,row in enumerate(group['rows']):
            r.check(tuple(row['plan'])==SEED and row['main']==496323)
            r.check(row['columns']==(j%2==0))
            if group is global_fit:
                r.check((tuple(row['params']),row['order'])==options[j//2])
            else:
                r.check(row['index']==j//2)
            if j%2:
                r.check(row['geo']==rows[-1]['geo'])
            rows.append(row)
    retune=read('retune')
    grids=schedules(retune['log'],base=pool['schedules'][4])
    r.check(grids==retune['schedules'] and len(retune['rows'])==12)
    for j,row in enumerate(retune['rows']):
        r.check(tuple(row['plan'])==SEED and row['main']==496323)
        r.check(row['index']==j//2 and row['columns']==(j%2==0))
        if j%2:
            r.check(row['geo']==rows[-1]['geo'])
        rows.append(row)
    descent=read('descent')
    current=records(grids[0])
    best=retune['rows'][0]['total']
    for row,(i,option) in zip(descent['rows'],moves(grids),strict=True):
        r.check(row['record']==i and row['columns'] is True)
        r.check(tuple(row['plan'])==SEED and row['main']==496323)
        if row['total']<best:
            best=row['total']
            current[i]=option
        rows.append(row)
    r.check(descent['winner']==[list(span) for group in current for span in group])
    products=shortlist(main,groups)
    crossed=read('cross')['rows']
    r.check(len(crossed)==2*len(products))
    for j,row in enumerate(crossed):
        i,name,geo=products[j//2]
        r.check(row['model']==i and row['group']==name)
        r.check(row['columns']==(j%2==0) and row['index']==geo.get('index',4))
        r.check(row['main']==main[2*i]['main'] and row['plan']==main[2*i]['plan'])
        r.check(row['geo']==geo['geo'])
    rows.extend(crossed)
    final=read('finish')['rows']
    r.check(len(final)==4)
    target=min(descent['rows'],key=lambda x:x['total'])
    for j,row in enumerate(final):
        i=(1,3)[j//2]
        r.check(row['model']==i and row['plan']==main[2*i]['plan'])
        r.check(row['main']==main[2*i]['main'] and row['geo']==target['geo'])
        r.check(row['columns']==(j%2==0))
    rows.extend(final)
    for row in rows:
        check_price(row)
    return rows


def certificate(rows):
    sizes=[check_price(row) for row in rows]
    best=min(row['total'] for row in rows)
    return f"""import Tempering

namespace Tempering

def measured : List (Nat × Nat × Nat) := {sizes}

def totals := measured.map fun x => price x.1 x.2.1 x.2.2

theorem minimum : totals.length = {len(rows)} ∧ {best} ∈ totals ∧
    totals.all (fun n => decide ({best} ≤ n)) = true := by decide +kernel

theorem least : {best} ∈ totals ∧ ∀ x ∈ totals, {best} ≤ x :=
  finiteMin _ _ minimum.2.1 minimum.2.2

end Tempering
"""


def verify():
    rows=candidates()
    r.check(certificate(rows)==(HERE/'Minimum.lean').read_text())
    winner=min(rows,key=lambda row:row['total'])
    receipts = [('control', PIN), ('native', winner['sha'])]
    for group,name in [('rf64','wide_native'),('retune','refit_native')]:
        digest = min(read(group)['rows'], key=lambda row:row['total'])['sha']
        receipts.append((name,digest))
    for name,digest in receipts:
        rec=read(name)
        r.check(rec['sha']==digest and rec['native'] and rec['status']==0)
        r.check(rec['exact'] and rec['size']==3141622 and rec['output']==universe.TARGET)
    return winner


if __name__=='__main__':
    print(verify())
