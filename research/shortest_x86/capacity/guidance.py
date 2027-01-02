"""Causal steering of a permanent 32x27 learner."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from . import dual

RULES = ['control','ensemble','decay','fast','teacher','coupling','slow','ensemble_fast']
GRID = [(0,0)]+[(r,t) for r in range(1,7) for t in (1,2,3)]+[(r,4) for r in range(1,7)]+[(7,t) for t in (1,2,3,4)]


def build(data,plan):
    r,t=plan
    aux=(t,4,0) if r==4 else (0,0,0)
    return dual.build_plan(data,RULES[r],(1,32,27),verify=False,rate64=7,
                           differ=12,aux=aux,guide=plan)


def leaders(rows):
    if [r['name'] for r in rows]!=[RULES[r] for r,_ in GRID]:
        raise ValueError('incomplete guidance grid')
    return [min((i for i,(j,t) in enumerate(GRID) if r==j and t<4),
                key=lambda i:rows[i]['total']) for r in range(len(RULES))] + [
                    min((i for i,(_,t) in enumerate(GRID) if t==4),
                        key=lambda i:rows[i]['total'])]


def gains(rows,i):
    t=GRID[i][1]
    diff=[(a-b)/8 for a,b in zip(rows[0]['loss_bits'],rows[i]['loss_bits'])]
    return sum(diff[:t]),sum(diff[t:])


def proof(rows):
    from . import discovery as d
    leaders(rows)
    prices=[dict(plan=[32,27,r,t],stream=row['stream'],
                 sizes=[row['builds'][k] for k in d.OPTIONS])
            for (r,t),row in zip(GRID,rows)]
    idx=min(range(len(rows)),key=lambda i:rows[i]['total'])
    return (Path(__file__).with_name('Guidance.lean').read_text().removeprefix('import Std')
            +d.certificate(prices,idx,adaptive=True)+'''
namespace Measured
theorem exhaustive : plans = MinArc.Guidance.grid := by decide
end Measured
''')


def verify(data,blob,row):
    import tempfile
    if len(blob)!=row['total'] or dual.sfx.sha(blob)!=row['sha256']:
        raise ValueError('ELF mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'reader'
        dual.standalone.write(exe,blob)
        dual.replay(exe,data)
    return row['sha256']


def search(data,jobs=1):
    from . import discovery as d
    if not 4<=len(data)<=1<<26:
        raise ValueError('invalid input length')
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(lambda p:build(data,p),GRID))
        rows=[row for _,row in entries]
        d.lean(proof(rows))
        ids=leaders(rows)
        hashes=list(pool.map(lambda i:verify(data,*entries[i]),ids))
    idx=min(ids,key=lambda i:rows[i]['total'])
    return entries[idx][0],dict(input_sha256=dual.sfx.sha(data),rows=rows,
                                selected=idx,verified=hashes)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    blob,report=search(args.source.read_bytes(),args.jobs)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
