"""Four-dimensional integer trust region. Plans use rates /64, steering /16 and log2 misses."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import json
from . import phases as ph

CENTER = (11,6,8,17)
STEP = (2,1,4,1)
OFFSETS = product((-1,0,1), repeat=4)
STENCIL = [v for v in OFFSETS if sum(map(abs,v)) <= 2]


def point(c,h,x):
    return tuple(a+b*t for a,b,t in zip(c,h,x))


def build(data,p):
    a,b,s,t = p
    blob,row = ph.build(data,[a,b,s/4,1<<t])
    row['plan'] = list(p)
    return blob,row


def seed(data):
    old=json.loads(Path(__file__).with_name('phases-book1.json').read_text())
    if old['input_sha256'] != ph.dual.sfx.sha(data):
        return {}
    cache={}
    for r in old['rows']:
        a,b,s,t=r['plan']
        if t:
            p=(a,b,4*s,t.bit_length()-1)
            cache[p]=dict(r,plan=list(p))
    return cache

def model():
    return Path(__file__).with_name('Trust.lean').read_text().removeprefix('import Std')


def price(r):
    return min(r['sizes'])


def propose(costs,c,r,seen):
    if len(costs)!=33:
        raise ValueError('incomplete stencil')
    return ph.d.lean(model()+f'''
open MinArc.Trust
#eval recommend {costs} {list(c)} {r} {seen}
''',evaluate=True)


def update(radius,base,predicted,actual):
    return ph.d.lean(model()+f'''
#eval MinArc.Trust.adjust {radius} {base} ({predicted}) {actual}
''',evaluate=True)

def proof(rows,rounds):
    idx=min(range(len(rows)),key=lambda j:price(rows[j]))
    source=model()+ph.d.certificate(rows,idx,adaptive=True)+'''
namespace Measured
open MinArc.Trust
set_option maxRecDepth 8192
set_option maxHeartbeats 12000000
def points := plans.map (List.map Int.ofNat)
theorem domain : points.all MinArc.Trust.valid = true := by decide
'''
    for j,t in enumerate(rounds):
        c=t['center']
        radius=t['radius']
        base=price(rows[t['stencil'][16]])
        pred=t['trials'][0][0]
        actual=price(rows[t['first']])
        source+=f"""
theorem sampled{j} : ({t['stencil']} : List Nat).map (fun i => points[i]!) =
    MinArc.Trust.plans {c} (width {radius}) := by decide
theorem radius{j} : adjust {radius} {base} ({pred}) {actual} = {t['next']} := by decide
"""
    return source+'end Measured\n'


def optimize(data,jobs=1,*,measure=build,replay=ph.verify,reuse=False):
    if not 4<=len(data)<=1<<26:
        raise ValueError('input outside size bounds')
    cache=seed(data) if reuse else {}
    rows,rounds,ids,blobs=[],[],{},{}
    verified=[]
    def run(p):
        if p in cache:
            return None,cache[p]
        return measure(data,p)

    def batch(pool,plans):
        fresh=[p for p in plans if p not in ids]
        for p,(blob,r) in zip(fresh,pool.map(run,fresh)):
            if tuple(r['plan'])!=p:
                raise ValueError('incorrect plan')
            ids[p]=len(rows)
            blobs[len(rows)]=blob
            rows.append(r)
        return [ids[p] for p in plans]

    def winner():
        return min(range(len(rows)),key=lambda j:price(rows[j]))

    def verify(i):
        if i not in verified:
            if blobs[i] is None:
                blobs[i],r=measure(data,tuple(rows[i]['plan']))
                if r!=rows[i]:
                    raise ValueError('cached build differs, repeat without reuse')
            replay(data,blobs[i],rows[i])
            verified.append(i)

    c,r=CENTER,2
    with ThreadPoolExecutor(jobs) as pool:
        for _ in range(2):
            h={1:(1,1,1,1),2:STEP,3:(4,2,4,2)}[r]
            grid=[point(c,h,x) for x in STENCIL]
            if any(not (0<b<a<=64 and 0<=s<=16 and 1<=t<=29) for a,b,s,t in grid):
                break
            ix=batch(pool,grid)
            verify(winner())
            coeff,*trials=propose([price(rows[i]) for i in ix],c,r,[v['plan'] for v in rows])
            if not trials:
                raise ValueError('exhausted search region')
            tested=batch(pool,[tuple(q[1:]) for q in trials])
            verify(winner())
            nxt=update(r,coeff[0],trials[0][0],price(rows[tested[0]]))
            rounds.append(dict(center=list(c),radius=r,stencil=ix,coeff=coeff,trials=trials,
                               first=tested[0],next=nxt))
            if not nxt:
                break
            c,r=tuple(rows[winner()]['plan']),nxt
    ph.d.lean(proof(rows,rounds))
    return blobs[winner()],dict(input_sha256=ph.dual.sfx.sha(data),rows=rows,rounds=rounds,
                                selected=winner(),verified=verified)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--reuse',action='store_true',help='reuse matching prior book1 prices')
    args=parser.parse_args()
    blob,report=optimize(args.source.read_bytes(),args.jobs,reuse=args.reuse)
    if args.output:
        ph.dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
