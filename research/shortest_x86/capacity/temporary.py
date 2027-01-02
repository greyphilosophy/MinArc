"""Context-routed temporary residual heads for permanent recurrent readers."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import json

from . import dual
from . import discovery as d

BASES = [(4,64,2,0),(32,27,7,12)]


def grid():
    return [[b,0,0,0] for b in range(2)] + [
        [b,end,rate,fold] for b in range(2) for rate in (1,4)
        for end in (1,2,3,4) for fold in range(1 if end==4 else 2)]


def build(data,p):
    b,end,rate,fold=p
    k,w,r,m=BASES[b]
    blob,row=dual.build_plan(data,str(p),(1,k,w),verify=False,
                             rate64=r,differ=m,aux=(end,rate,fold))
    return blob,dict(plan=p,stream=row['stream'],sizes=[row['builds'][key] for key in d.OPTIONS],
                     ram=row['ram'],sha256=row['sha256'])


def select(rows):
    if [r['plan'] for r in rows]!=grid():
        raise ValueError('missing or reordered plans')
    groups={}
    for i,row in enumerate(rows):
        b,end,_,fold=row['plan']
        kind='fixed' if not end else 'always' if end==4 else 'fold' if fold else 'drop'
        groups.setdefault((b,kind),[]).append(i)
    return [min(group,key=lambda i:min(rows[i]['sizes'])) for group in groups.values()]


def proof(rows):
    idx=min(select(rows),key=lambda i:min(rows[i]['sizes']))
    return (Path(__file__).with_name('Temporary.lean').read_text().removeprefix('import Std')
            +d.certificate(rows,idx,adaptive=True)+'''
namespace Measured
theorem exhaustive : plans = MinArc.Temporary.grid := by decide
end Measured
''')


def verify(data,blob,row):
    if len(blob)!=min(row['sizes']) or dual.sfx.sha(blob)!=row['sha256']:
        raise ValueError('reader mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        image=Path(tmp)/'reader'
        dual.standalone.write(image,blob)
        dual.replay(image,data)
    return row['sha256']


def search(data,jobs=1):
    if not 4<=len(data)<=1<<26:
        raise ValueError('input outside benchmark bounds')
    with ThreadPoolExecutor(jobs) as pool:
        entries=list(pool.map(lambda p:build(data,p),grid()))
        rows=[r for _,r in entries]
        d.lean(proof(rows))
        leaders=select(rows)
        hashes=list(pool.map(lambda i:verify(data,*entries[i]),leaders))
    idx=min(leaders,key=lambda i:min(rows[i]['sizes']))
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
