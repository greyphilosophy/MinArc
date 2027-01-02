"""Adaptive direct-search continuation of the quadratic trust search."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from . import trust as tr

PROBES = [(32,2,10,17),(8,3,6,15),(24,6,12,19),(48,1,8,16)]
DIRECTIONS = [tuple(s if i==j else 0 for i in range(4))
              for j in range(4) for s in (-1,1)] + [(1,-1,1,0),(-1,1,-1,0)]


def valid(p):
    a,b,s,t=p
    return 1<=b<=16 and b<a<=64 and 0<=s<=16 and 1<=t<=29


def poll(c,r):
    h=(r,min(r,2),min(r,2),1)
    return [p for v in DIRECTIONS if valid(p:=tr.point(c,h,v))]


def search(data,rows,measure,jobs):
    ids={tuple(row['plan']):i for i,row in enumerate(rows)}
    history=[]
    def best():
        return min(range(len(rows)),key=lambda i:tr.price(rows[i]))
    r=2
    with ThreadPoolExecutor(jobs) as pool:
        while r:
            i=best()
            c=tuple(rows[i]['plan'])
            plans=poll(c,r)
            if len(history)<len(PROBES):
                plans.append(PROBES[len(history)])
            fresh=[p for p in dict.fromkeys(plans) if p not in ids]
            for p,row in zip(fresh,pool.map(lambda p:measure(data,p),fresh)):
                if tuple(row['plan'])!=p:
                    raise ValueError('wrong measurement')
                ids[p]=len(rows)
                rows.append(row)
            j=best()
            history.append([i,r,[ids[p] for p in plans],j])
            if j!=i:
                r=min(8,2*r)
            elif r>1:
                r//=2
            elif len(history)>=len(PROBES):
                r=0
    return history


def proof(rows,history):
    if not history:
        raise ValueError('missing trace')
    plans=[tuple(row['plan']) for row in rows]
    if len(set(plans))!=len(plans) or not all(map(valid,plans)):
        raise ValueError('duplicate or invalid plan')
    idx=min(range(len(rows)),key=lambda j:tr.price(rows[j]))
    path=Path(__file__).with_name('Converge.lean')
    trace=',\n'.join('⟨%d,%d,%s,%d⟩'%(i,r,js,j) for i,r,js,j in history)
    start=history[0][0]
    final=history[-1][2][:len(poll(plans[idx],1))]
    return (path.read_text().removeprefix('import Std')+
            tr.ph.d.certificate(rows,idx,adaptive=True)+f"""
namespace Measured
open MinArc.Converge
set_option maxHeartbeats 30000000
set_option maxRecDepth 16384
def trace : List Round := [{trace}]
theorem policy : check plans (rows.map Row.price) {idx} 0 {start} 2 trace = true := by decide
theorem neighborhood :
    ({final} : List Nat).map (fun j => plans[j]!) = poll plans[{idx}]! 1 ∧
    ({final} : List Nat).all (fun j => decide ({tr.price(rows[idx])} ≤ (rows[j]?.map Row.price).getD 0)) =
      true := by decide
end Measured
""")


def optimize(data,jobs=1,*,reuse=False):
    if not 4<=len(data)<=1<<26:
        raise ValueError('input outside size bounds')
    old=json.loads(Path(__file__).with_name('trust-book1.json').read_text()) if reuse else None
    digest=tr.ph.dual.sfx.sha(data)
    blobs={}
    if old is None or old['input_sha256']!=digest:
        blob,old=tr.optimize(data,jobs)
        blobs[tuple(old['rows'][old['selected']]['plan'])]=blob
    rows=list(old['rows'])
    seed=len(rows)

    def measure(data,p):
        blob,row=tr.build(data,p)
        blobs[p]=blob
        return row

    history=search(data,rows,measure,jobs)
    idx=history[-1][-1]
    verified=list(dict.fromkeys(j for i,_,_,j in history if i!=j)) or [idx]
    for j in verified:
        p=tuple(rows[j]['plan'])
        if p not in blobs and measure(data,p)!=rows[j]:
            raise ValueError('seed differs, repeat without reuse')
        tr.ph.verify(data,blobs[p],rows[j])
    tr.ph.d.lean(proof(rows,history))
    return blobs[tuple(rows[idx]['plan'])],dict(input_sha256=digest,seed=seed,rows=rows,
        history=history,selected=idx,verified=verified)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--reuse',action='store_true',help='reuse matching two-round ledger')
    args=parser.parse_args()
    blob,report=optimize(args.source.read_bytes(),args.jobs,reuse=args.reuse)
    if args.output:
        tr.ph.dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
