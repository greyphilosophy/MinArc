"""Factorial expert differentiation experiment for the x86 reader."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

from . import discovery as d
from . import dual


def grid():
    return [[mask,32,27,r] for mask in range(16) for r in (6,5,7,8)]


def build(data, plan):
    mask,k,w,r = plan
    blob, info = dual.build_plan(data,str(plan),(1,k,w),rate64=r,differ=mask,verify=False)
    return blob,dict(plan=plan,stream=info['stream'],ram=info['ram'],
                     sizes=[info['builds'][key] for key in d.OPTIONS],sha256=info['sha256'])


def best(rows):
    if [r['plan'] for r in rows] != grid():
        raise ValueError('missing or reordered plans')
    return [min(range(i,i+4),key=lambda j:min(rows[j]['sizes'])) for i in range(0,64,4)]


def local_minima(rows):
    """No strict improvement by toggling one mechanism or stepping the center."""
    best(rows)  # enforce the complete rectangular grid
    price = {(m,r):min(row['sizes']) for row in rows for m,_,_,r in [row['plan']]}
    result = []
    for (m,r),size in sorted(price.items()):
        neighbors = [(m^b,r) for b in (1,2,4,8)] + [(m,r-1),(m,r+1)]
        if all(price[p] >= size for p in neighbors if p in price):
            result.append([m,r,size])
    return result


def proof(rows):
    idx = min(best(rows),key=lambda i:min(rows[i]['sizes']))
    return (Path(__file__).with_name('Diversity.lean').read_text().removeprefix('import Std')
            + d.certificate(rows,idx,adaptive=True) + '''
namespace Measured
theorem factorial : plans = MinArc.Diversity.grid := by decide
end Measured
''')


def verify(data, blob, row):
    if len(blob)!=min(row['sizes']) or dual.sfx.sha(blob)!=row['sha256']:
        raise ValueError('ELF mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp)/'reader'
        dual.standalone.write(image,blob)
        dual.replay(image,data)
    return row['sha256']


def search(data,jobs=1):
    if not 0<len(data)<=1<<26:
        raise ValueError('invalid input length')
    with ThreadPoolExecutor(jobs) as pool:
        entries = list(pool.map(lambda p:build(data,p),grid()))
        rows = [r for _,r in entries]
        d.lean(proof(rows))
        winners = best(rows)
        hashes = list(pool.map(lambda i:verify(data,*entries[i]),winners))
    idx = min(winners,key=lambda i:min(rows[i]['sizes']))
    return entries[idx][0],dict(input_sha256=dual.sfx.sha(data),rows=rows,
                                selected=idx,verified=hashes,local_minima=local_minima(rows))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args = parser.parse_args()
    blob, report = search(args.source.read_bytes(),args.jobs)
    if args.output:
        dual.standalone.write(args.output,blob)
    print(json.dumps(report,indent=2))
