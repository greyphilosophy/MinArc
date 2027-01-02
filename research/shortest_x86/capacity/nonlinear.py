"""Propose recurrent widths from certified monotone threshold representations."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from . import phases as ph


def relation(data, scale):
    counts = [Counter() for _ in range(256)]
    for x,y in zip(b'\0'+data,data):
        counts[x][y] += 1
    # Ignore sparsely observed histories in the proxy, never in the coder.
    return [[x,y] for x,row in enumerate(counts) if sum(row.values()) >= 256
            for y,c in sorted(row.items()) if scale*c >= sum(row.values())]


def witness(edges):
    pairs = set(map(tuple,edges))
    def conflict(e,f):
        return (e[0],f[1]) in pairs and (f[0],e[1]) in pairs
    remaining = edges[:]
    chosen = []
    while remaining:
        e = min(remaining,key=lambda e:sum(conflict(e,f) for f in remaining))
        chosen.append(e)
        remaining = [f for f in remaining if not conflict(e,f)]
    return chosen


def bounds(data):
    result = []
    for scale in (8,16):
        edges = relation(data,scale)
        result.append(dict(scale=scale,edges=edges,witness=witness(edges),
                           columns=sorted({y for _,y in edges})))
    return result


def widths(stats):
    return list(dict.fromkeys([27]+[w for r in stats for w in
                                   range(max(1,len(r['witness'])),len(r['columns'])+1)]))


def build(data,w):
    plan = [32,w,15,15]
    blob,r = ph.dual.build_plan(data,str(plan),(1,32,w),verify=False,rate64=1,
        differ=12,guide=(8,1),phase=(64,3.75,32768))
    return blob,dict(plan=plan,stream=r['stream'],sizes=[r['builds'][k] for k in ph.d.OPTIONS],
                     ram=r['ram'],switch=r['switch'],sha256=r['sha256'],encode=r['encode'])


def search(data, jobs=1):
    if not 4 <= len(data) <= 1<<26:
        raise ValueError('invalid input length')
    stats = bounds(data)
    with ThreadPoolExecutor(jobs) as pool:
        entries = list(pool.map(lambda w: build(data,w), widths(stats)))
        rows = [r for _,r in entries]
        idx = min(range(len(rows)),key=lambda i:min(rows[i]['sizes']))
        verified = list(pool.map(lambda e: ph.verify(data,*e), entries))
    report = dict(input_sha256=ph.dual.sfx.sha(data),n=len(data),stats=stats,
                  rows=rows,selected=idx,verified=verified)
    certify(report)
    return entries[idx][0],report


def proof(report):
    stats,rows = report['stats'],report['rows']
    if ([s['scale'] for s in stats] != [8,16] or
            [r['plan'] for r in rows] != [[32,w,15,15] for w in widths(stats)] or
            report['verified'] != [r['sha256'] for r in rows]):
        raise ValueError('incomplete nonlinear run')
    source = Path(__file__).with_name('Synthesis.lean').read_text().removeprefix('import Std')
    source += ph.d.certificate(rows,report['selected'],adaptive=True)
    source += '\nopen MinArc.Nonlinear\nset_option maxHeartbeats 12000000\nset_option maxRecDepth 8192\n'
    for s in stats:
        k = s['scale']
        for e in s['edges']+s['witness']:
            if len(e)!=2 or any(type(i)!=int or not 0<=i<256 for i in e):
                raise ValueError('invalid edge')
        if s["edges"] != sorted(map(list, set(map(tuple, s["edges"])))):
            raise ValueError("unsorted or duplicate edges")
        if s['columns'] != sorted({y for _,y in s['edges']}):
            raise ValueError('incorrect column set')
        masks = [sum(1 << x for x,y in s['edges'] if y == col) for col in s['columns']]
        points = [(x,s['columns'].index(y)) for x,y in s['witness']]
        source += f"""
def points{k} : List Edge := {points}
def cols{k} : List Nat := {masks}
theorem lo{k} (w : Nat) (h o : Gate) (net : Realizes (rel cols{k}) w h o) :
    points{k}.length ≤ w :=
  lower _ _ _ _ h o (sound cols{k} points{k} (by decide +kernel)) net
theorem hi{k} : ∃ h o, Realizes (rel cols{k}) cols{k}.length h o := upper _
"""
    return source + """
def interval (a b : Nat) := (List.range (b+1)).filter fun w => decide (0 < w ∧ a ≤ w)
theorem nonlinearCoverage : Measured.plans =
    (([27] ++ interval points8.length cols8.length ++ interval points16.length cols16.length
    ).eraseDups.map fun w => [32,w,15,15]) := by decide
"""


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
