"""Synthesize causal disagreement splits for the two online neural experts."""
import argparse
import json
from pathlib import Path
import subprocess

from ..capacity.audit import snapshot
from ..champions.native import verify_pinned
from ..compact_routes.proof import CONTROL
from ..fibonacci.bench import Format, JOINT, build, digest, once, r

HERE = Path(__file__).resolve().parent


def specialize(src):
    router = (JOINT / 'router.h').read_text()
    code = router.split('struct Router {')[0] + (HERE / 'router.h').read_text()
    return once(src, router, code + '}\n')


class Split(Format):
    specialize = staticmethod(specialize)


def neighbors(i):
    if i == 0:
        return [1, 5, 9, 13]
    return [j for j in (i-1, i+1, i-2, i+2) if 0 <= j <= 15]


def descend(score):
    i = 0
    path = [i]
    while True:
        j = min([i, *neighbors(i)], key=score)
        if i == j:
            return path
        path.append(j)
        i = j


def measure(w, seed, upper, routed, calgary, control):
    w.mkdir()
    hashes = {x['name']: x['trace'] for x in snapshot()['full']}
    for name, path in [('upper', upper), ('routed', routed)]:
        r.check(digest(path.read_bytes()) == hashes[name])
    packed, link = build(w, seed, six=True, codec=Split())
    (w/'generated.h').write_text(specialize((JOINT/'router.h').read_text()))
    subprocess.run(['g++', '-O3', '-DSIX_WINDOWS', '-I', w,
                    JOINT.parent/'fibonacci/scan.cpp', '-o', w/'scan'], check=True)
    rows = {}

    def score(i):
        if i not in rows:
            with upper.open('rb') as f:
                raw = subprocess.check_output([w/'scan', routed, str(i)],
                                              cwd=w, stdin=f, text=True)
            cells = [list(map(int, s.split())) for s in raw.splitlines()]
            mask = sum((b < a) << k for k, (a, b) in enumerate(cells))
            stream = (w/'main').read_bytes()
            elf = link(i, mask, stream)
            (w/f'{i}.run').write_bytes(elf)
            rows[i] = dict(index=i, mask=mask, cells=cells, main=len(stream),
                           total=len(elf), sha=digest(elf))
            print(i, len(elf), flush=True)
        return rows[i]['total']

    path = descend(score)
    data = dict(packed=packed, path=path, rows=list(rows.values()))
    (w/'prices.json').write_text(json.dumps(data))
    best = rows[path[-1]]
    verify_pinned(w/f"{best['index']}.run", calgary, w/'native.json',
                  best['total'], best['sha'])
    verify_pinned(control, calgary, w/'base.json', 569173, CONTROL)
    verify_pinned(w/"0.run", calgary, w/"start.json", rows[0]["total"], rows[0]["sha"])
    for key in ("native", "base", "start"):
        data[key] = json.loads((w/f'{key}.json').read_text())
    (w/'results.json').write_text(json.dumps(data, indent=1)+'\n')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest='action', required=True)
    cmd.add_parser('audit')
    bench = cmd.add_parser('bench')
    for name in ('folder', 'seed', 'upper', 'routed', 'calgary', 'control'):
        bench.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if args.action == 'bench':
        data = measure(args.folder, args.seed, args.upper, args.routed,
                       args.calgary, args.control)
    else:
        data = json.loads((HERE/'results.json').read_text())
    print(audit(data))


def check(ok):
    if not ok:
        raise ValueError('invalid neural improvement evidence')


def projection(cells):
    return [(a+c, b+d) for (a,b), (c,d) in zip(cells[:32], cells[32:])]


def validate(data):
    rows = {}
    packed = data['packed']
    check(type(packed) is int and packed > 0)
    for row in data['rows']:
        i = row['index']
        check(type(i) is int and 0 <= i <= 15 and i not in rows)
        rows[i] = row
        cells = row['cells']
        check(len(cells) == 64 and all(len(c) == 2 and all(
            type(x) is int and x >= 0 for x in c) for c in cells))
        check(list(map(sum, zip(*cells))) == [66235176952677, 66251196722451])
        check(type(row['mask']) is int and
              row['mask'] == sum((b < a) << k for k, (a,b) in enumerate(cells)))
        check(type(row['main']) is int and 0 < row['main'] < 2**20)
        check(sum(map(min, cells)) <= row['main'] * 2**27)
        check(type(row['total']) is int and
              row['total'] == 61369 + packed + 12 + row['main'])
        check(len(bytes.fromhex(row['sha'])) == 32)
    check(0 in rows and rows[0]['cells'][32:] == [[0,0]]*32)
    seen = {}

    def score(i):
        check(i in rows)
        seen[i] = True
        check(projection(rows[i]['cells']) == projection(rows[0]['cells']))
        return rows[i]['total']

    path = descend(score)
    check(path == data['path'] and list(seen) == list(rows))
    return rows[path[-1]]


def certify(data, best):
    import tempfile
    from os import environ
    # Compile imports in a private directory so concurrent audits do not
    # depend on stale oleans or write build products to the source tree.
    root = HERE.parents[2]
    cells = [tuple(c) for c in best['cells']]
    bits = ','.join(str(bool(best['mask'] >> i & 1)).lower() for i in range(64))
    rows = data['rows']
    start = rows[0]['total']
    total = best['total']
    prices = [row['main'] for row in rows]
    evidence = f"""
import proofs.NeuralImprove
open MinArc.NeuralImprove
set_option maxRecDepth 4096
set_option maxHeartbeats 2000000
def cells : List Cell := {cells}
example : cells.map pick = [{bits}] := by decide
example : bill cells (cells.map pick) = {sum(map(min,cells))} := by decide
def prices : List Nat := ({prices} : List Nat).map (· + {data['packed']} + 12 + 61369)
example : prices[{rows.index(best)}]? = some {total} ∧
    prices.all (fun p => decide ({total} ≤ p)) ∧
    {start} - {total} = {start-total} ∧
    min 569173 {total} = {min(total,569173)} := by decide
"""
    # Default zero makes a missing probe cheaper, never a reason to prune.
    evidence += "def cost : Nat → Nat\n"
    for row in rows:
        evidence += f"  | {row['index']} => {row['total']}\n"
    evidence += "  | _ => 0\n"
    for i,j in zip(data['path'], data['path'][1:]):
        evidence += f"example : step cost {i} = {j} ∧ cost {j} < cost {i} := by decide\n"
    i = best['index']
    evidence += f"example : ∀ j ∈ neighbors {i}, cost {i} ≤ cost j := stopped cost {i} (by decide)\n"
    for a,b in zip(cells[:32], cells[32:]):
        if (a[0]-a[1])*(b[0]-b[1]) < 0:
            evidence += f"example : conflict {a} {b} := by unfold conflict; decide\n"
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp/'proofs').mkdir()
        for name in ['Witness', 'Regret', 'Improve', 'NeuralImprove', 'Measured']:
            path = Path('proofs', name+'.lean')
            (tmp/path).write_text(evidence if name == 'Measured' else (root/path).read_text())
            subprocess.run(['lean', '-j2', '-DwarningAsError=true', '-o',
                            path.with_suffix('.olean'), path], cwd=tmp,
                           env=dict(environ, LEAN_PATH=td), check=True)


def audit(data):
    from ..suffix.audit import verify_native
    best = validate(data)
    start = data['rows'][0]
    verify_native(start, data['start'])
    verify_native(best, data['native'])
    verify_native(dict(sha=CONTROL), data['base'])
    certify(data, best)
    c = best['cells']
    return dict(path=data['path'], conflicts=sum((a-b)*(u-v) < 0
                for (a,b),(u,v) in zip(c[:32],c[32:])),
                saved=start['total']-best['total'], router=best['total'],
                selected=min(569173, best['total']))
