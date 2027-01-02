"""Joint active and available expert search with causal bank selection."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from . import phases as ph


def grid():
    return [[k+8*(b-1),k,b,30] for k in (16,32,48,64) for b in (1,2,4,8)]


def build(data,plan):
    available,k,b,w = plan
    if available != k+8*(b-1):
        raise ValueError('wrong available capacity')
    blob,r = ph.dual.build_plan(data,str(plan),(1,k,w),verify=True,rate64=1,
        differ=12,guide=(8,1),phase=(64,3.75,32768),banks=b)
    return blob,dict(plan=plan,stream=r['stream'],sizes=[r['builds'][key] for key in ph.d.OPTIONS],
                     ram=r['ram'],switch=r['switch'],sha256=r['sha256'],
                     encode=r['encode'],decode=r['decode'])


def search(data, jobs=1):
    if not 4 <= len(data) <= 1<<26:
        raise ValueError('invalid input length')
    with ThreadPoolExecutor(jobs) as pool:
        entries = list(pool.map(lambda p: build(data,p),grid()))
    rows = [r for _,r in entries]
    idx = min(range(len(rows)),key=lambda i:min(rows[i]['sizes']))
    report = dict(input_sha256=ph.dual.sfx.sha(data),n=len(data),
                  rows=rows,selected=idx,verified=[r['sha256'] for r in rows])
    certify(report)
    return entries[idx][0],report


def proof(report):
    rows = report['rows']
    if ([r['plan'] for r in rows] != grid() or
            report['verified'] != [r['sha256'] for r in rows]):
        raise ValueError('missing or reordered sparse plans')
    for r in rows:
        available,k,b,w = r['plan']
        if (r['ram'] < available*33025*w*4+report['n'] or
                not 0 <= r['switch'] <= report['n'] or r['decode'] is None):
            raise ValueError('bad sparse measurement')
    source = Path(__file__).with_name('Sparse.lean').read_text().removeprefix('import Std')
    return source + ph.d.certificate(rows,report['selected'],adaptive=True) + '''
theorem sparseCoverage : Measured.plans = MinArc.Sparse.grid := by decide
'''


def certify(report):
    ph.d.lean(proof(report))

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    blob, report = search(args.source.read_bytes(),args.jobs)
    if args.output:
        ph.dual.standalone.write(args.output,blob)
    print(json.dumps(report))
