"""Construct recurrent expert banks from empirical lagged modes."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from . import phases as ph


def measure(data, lag):
    # A zero-filled register exactly matches startup in dual.cpp.
    rows = [Counter() for _ in range(256)]
    for x, y in zip(bytes(lag)+data, data):
        rows[x][y] += 1
    def mode(row):
        return min(row, key=lambda y: (-row[y], y))
    pivot = mode(Counter(data))
    modes = {x: mode(row) for x,row in enumerate(rows) if row}
    table = [int(modes.get(x) == pivot) for x in range(256)]
    groups = [Counter(), Counter()]
    for x,row in enumerate(rows):
        groups[table[x]].update(row)
    def hits(hist):
        return sum(max(row.values(), default=0) for row in hist)
    return dict(lag=lag, rank=len(set(modes.values())), mass=sum(groups[1].values()),
                table=table, fine=hits(rows), paired=hits(groups), pooled=Counter(data)[pivot])


def plans(stats, n):
    yield [0,27,0,0], None
    for width in dict.fromkeys(s["rank"] for s in stats):
        if width != 27:
            yield [0,width,0,width], None
    for s in stats:
        split = max(1, min(31, 32*s['mass']//n))
        for width in dict.fromkeys([27, s['rank']]):
            yield [s['lag'],width,split,s['rank']], (s['lag'],s['table'],split)


def build(data, item):
    p, partition = item
    blob,r = ph.dual.build_plan(data,str(p),(1,32,p[1]),verify=False,rate64=4,
        differ=12,guide=(8,1),phase=(14,2.25,131072),partition=partition)
    return blob,dict(plan=p,stream=r['stream'],sizes=[r['builds'][k] for k in ph.d.OPTIONS],
                     ram=r['ram'],switch=r['switch'],sha256=r['sha256'],encode=r['encode'])


def search(data, jobs=1):
    if not 4 <= len(data) <= 1<<26:
        raise ValueError('invalid input length')
    stats = [measure(data,i) for i in range(1,5)]
    with ThreadPoolExecutor(jobs) as pool:
        entries = list(pool.map(lambda p: build(data,p), plans(stats,len(data))))
        rows = [r for _,r in entries]
        idx = min(range(len(rows)),key=lambda i:min(rows[i]['sizes']))
        verified = list(pool.map(lambda e: ph.verify(data,*e), entries))
    report = dict(input_sha256=ph.dual.sfx.sha(data),n=len(data),stats=stats,
                  rows=rows,selected=idx,verified=verified)
    certify(report)
    return entries[idx][0],report


def certify(report):
    stats, n = report['stats'], report['n']
    rows = report['rows']
    if ([s['lag'] for s in stats] != [1,2,3,4] or
            [p for p,_ in plans(stats,n)] != [r['plan'] for r in rows] or
            report['verified'] != [r['sha256'] for r in rows]):
        raise ValueError('incomplete synthesis')
    for s in stats:
        if not (1 <= s['rank'] <= 256 and 0 <= s['mass'] <= n and
                0 < s['pooled'] <= s['paired'] <= s['fine'] <= n):
            raise ValueError('invalid empirical summary')
    pairs = [(s['rank'],s['mass']) for s in stats]
    source = Path(__file__).with_name('Synthesis.lean').read_text().removeprefix('import Std')
    ph.d.lean(source + ph.d.certificate(rows,report['selected'],adaptive=True) + f'''
theorem synthesisCoverage : Measured.plans = MinArc.Synthesis.grid {n} {pairs} := by decide
''')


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
