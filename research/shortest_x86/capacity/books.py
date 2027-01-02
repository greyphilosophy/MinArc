"""Framed two-file search. Both coding orders decode to LE32(len(a)) || a || b."""
from pathlib import Path
import json
import struct
from concurrent.futures import ThreadPoolExecutor
from . import competition_dual as dual

# order, reset, steering /256, late rate /128, width, residual spread, cohorts
PLANS = [(rev, reset, 252, 2, 27, 0, 0) for rev in (0,1) for reset in (0,1,2)]
PLANS += [(rev, 0, 252, 2, 27, -1, 0) for rev in (0,1)]
PLANS += [(rev, 0, 248, 2, 27, 0, 3) for rev in (0,1)]
PLANS += [(0, 3, 252, 2, 27, 0, 0)]


def measure(a,b,plan):
    rev, reset, t, rate, width, spread, cohorts = plan
    x,y = (b,a) if rev else (a,b)
    blob,row=dual.build_plan(x+y,str(plan),(1,32,width),verify=False,
        rate64=".5f" if rate==1 else rate//2, differ=12, guide=(8,1), phase=(64,t/64,32768),
        reuse=spread, competition=(cohorts,True) if cohorts else None,
        fused=bool(cohorts), pair=(len(x),bool(rev),reset))
    row.pop('name')
    return blob,dict(plan=list(plan),**row)


def refinement(rows):
    # Compare continuous orders by complete file size. Preserve first on ties.
    rev = int(rows[3]['total'] < rows[0]['total'])
    first = [(rev,0,t,r,w,0,0) for t in (248,252) for r in (1,2)
            for w in (27,32) if (t,r,w)!=(252,2,27)] + [(1-rev,0,248,2,27,0,0)]
    return first + [(1-rev,0,t,r,w,0,0) for t in (248,252) for r in (1,2)
                    for w in (27,32) if (r,w)!=(2,27)]


def wide(data):
    blob, row = dual.build_plan(data, 'wide', (1,32,32), verify=False, rate64=1,
                                differ=12, guide=(8,1), phase=(64,248/64,32768))
    row.pop('name')
    return blob, dict(plan=[248,0,32], **row)


def certificate(singles, rows):
    if len(rows) < len(PLANS):
        raise ValueError('missing base plans')
    plans = PLANS + refinement(rows)
    controls = [[252,0], [248,3,"fused"], [248,0], [248,0,32]]
    if ([r['plan'] for r in singles] != [p for p in controls for _ in range(2)]
            or [r['plan'] for r in rows] != list(map(list,plans))):
        raise ValueError('incomplete or reordered plans')

    def literal(r):
        sizes = [r['builds'][k] for k in ('', '-fno-tree-ter', '-fno-inline')]
        if (any(type(v) is not int or v<=0 for v in [*sizes,r['reader'],r['stream']])
                or r['total'] != min(sizes) or r['builds'][r['option']]!=r['total']
                or r['reader']+r['stream']!=r['total']):
            raise ValueError('invalid price')
        return f"⟨{r['stream']},{r['reader']},{sizes}⟩"

    first, second, third, fourth, fifth, sixth, seventh, eighth = map(literal, singles)
    costs = ',\n'.join(map(literal,rows))
    best = min(range(len(rows)),key=lambda i: rows[i]['total'])
    price = min(rows[best]['total'],sum(min(r['total'] for r in singles[i::2]) for i in (0,1)))
    return f"""
open MinArc.Books
set_option maxRecDepth 8192
set_option maxHeartbeats 4000000
def a : Price := {first}
def b : Price := {second}
def c : Price := {third}
def d : Price := {fourth}
def e : Price := {fifth}
def f : Price := {sixth}
def g : Price := {seventh}
def h : Price := {eighth}
def ledger : List Price := [{costs}]
def plans : List Plan := {list(map(list,plans))}
theorem coverage : plans = menu ledger ∧ plans.length = ledger.length := by decide
theorem result : minimumCost [a,c,e,g] [b,d,f,h] ledger {price} := by
  unfold minimumCost
  decide
#print axioms coverage
#print axioms result
"""


def check(singles,rows):
    import tempfile
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'Check.lean'
        f.write_text(Path(__file__).with_name('Books.lean').read_text()+certificate(singles,rows))
        subprocess.run(['lean',f],check=True,timeout=180)


def frame(a,b):
    return struct.pack('<I',len(a))+a+b


def optimize(a,b,jobs=1):
    from . import reuse
    import tempfile
    if min(len(a),len(b))<4 or len(a)+len(b)>=2**32-4:
        raise ValueError('unsupported input lengths')
    with ThreadPoolExecutor(jobs) as pool:
        singles=list(pool.map(lambda data: reuse.measure(data,(252,0)),(a,b)))
        singles.extend(pool.map(lambda data: reuse.measure(data,reuse.FUSED),(a,b)))
        singles.extend(pool.map(lambda data: reuse.measure(data,(248,0)),(a,b)))
        singles.extend(pool.map(wide,(a,b)))
        paired=list(pool.map(lambda p: measure(a,b,p),PLANS))
        more=refinement([r for _,r in paired])
        paired.extend(pool.map(lambda p: measure(a,b,p),more))
    rows=[r for _,r in paired]
    independent=[r for _,r in singles]
    check(independent,rows)
    best=min(range(len(rows)),key=lambda i:rows[i]['total'])
    with tempfile.TemporaryDirectory() as tmp:
        for i,((blob,row),expected) in enumerate(zip(
                [*singles,paired[best]],(a,b)*4+(frame(a,b),))):
            if dual.sfx.sha(blob)!=row['sha256'] or len(blob)!=row['total']:
                raise ValueError('wrong reader')
            image=Path(tmp)/str(i)
            dual.standalone.write(image,blob)
            row['decode']=dual.replay(image,expected)
    chosen=[min(singles[i::2],key=lambda x:x[1]['total']) for i in (0,1)]
    separate=sum(r['total'] for _,r in chosen)
    joint=rows[best]['total']
    images=[paired[best][0]] if joint<=separate else [v for v,_ in chosen]
    return images,dict(inputs=[dual.sfx.sha(a),dual.sfx.sha(b)],singles=independent,
                       rows=rows,best_pair=best,minimum=min(joint,separate))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first',type=Path)
    parser.add_argument('second',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    images,report=optimize(args.first.read_bytes(),args.second.read_bytes(),args.jobs)
    args.output.mkdir()
    for i,blob in enumerate(images):
        dual.standalone.write(args.output/str(i),blob)
    print(json.dumps(report,indent=2))
