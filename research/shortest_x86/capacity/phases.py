"""Joint rate, steering and causal phase search on differentiated 32x27."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
from . import dual
from . import discovery as d


def grid():
    return [[early,late,steer,errors] for steer in (1,2,3,4)
            for early in (9,11) for late in (7,6) for errors in (0,65536,131072,262144)]


def build(data,p):
    early,late,steer,errors=p
    blob,r=dual.build_plan(data,str(p),(1,32,27),verify=False,rate64=late,
                           differ=12,guide=(8,1),phase=(early,steer,errors))
    return blob,dict(plan=p,stream=r['stream'],sizes=[r['builds'][k] for k in d.OPTIONS],
                     ram=r['ram'],switch=r['switch'],sha256=r['sha256'])


def leaders(rows):
    if [r['plan'] for r in rows]!=grid():
        raise ValueError('missing or reordered schedules')
    groups={}
    for i,r in enumerate(rows):
        groups.setdefault(tuple(r['plan'][2:]),[]).append(i)
    return [min(indices,key=lambda j:min(rows[j]['sizes'])) for indices in groups.values()]


def proof(rows):
    idx=min(leaders(rows),key=lambda i:min(rows[i]['sizes']))
    return (Path(__file__).with_name('Phases.lean').read_text().removeprefix('import Std')
            +d.certificate(rows,idx,adaptive=True)+'''
namespace Measured
theorem exhaustive : plans = MinArc.Phases.grid := by decide
end Measured
''')


def verify(data,blob,row):
    if len(blob)!=min(row['sizes']) or dual.sfx.sha(blob)!=row['sha256']:
        raise ValueError('ELF mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        image=Path(tmp)/'reader'
        dual.standalone.write(image,blob)
        dual.replay(image,data)
    return row['sha256']


def search(data,jobs=1):
    if not 4<=len(data)<=1<<26:
        raise ValueError('input outside size bounds')
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(lambda p:build(data,p),grid()))
        rows=[r for _,r in entries]
        d.lean(proof(rows))
        ids=leaders(rows)
        hashes=list(pool.map(lambda i:verify(data,*entries[i]),ids))
    idx=min(ids,key=lambda i:min(rows[i]['sizes']))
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
