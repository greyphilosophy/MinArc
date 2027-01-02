"""Separate recurrent, vocabulary and retrieval dimensions on full Calgary."""
import argparse
from itertools import product
import json
from pathlib import Path

from . import width

HERE = Path(__file__).resolve().parent
CONTROLS = {(64,64,64): '64', (96,64,64): 'r96', (96,96,96): '96'}
SHAPES = dict(CONTROLS)
for r in (64,96):
    for v,t in product((32,64,96), repeat=2):
        if max(v,t) <= r:
            SHAPES.setdefault((r,v,t), f'x{r}-{v}-{t}')
PLANS = {plan:shape for shape,plan in SHAPES.items()}


def build(src, plan):
    return width.split_header(src, *PLANS[plan])


def validate(rows):
    width.validate(rows, list(PLANS))
    reference = json.loads((HERE/'width.json').read_text())
    for control in CONTROLS.values():
        if rows[list(PLANS).index(control)] != next(x for x in reference if x['plan']==control):
            raise ValueError(f'control mismatch: {control}')


def effects(a,b,c,d):
    """Changes from increasing vocabulary alone, retrieval alone, and their interaction."""
    return b-a, c-a, d-b-c+a


def corners(table, r, low, high):
    return [table[r,v,t] for v,t in ((low,low),(high,low),(low,high),(high,high))]


def report(rows):
    validate(rows)
    grid = {PLANS[row['plan']]:row for row in rows}
    best = min(grid, key=lambda key:grid[key]['total'])
    ref = grid[96,64,64]
    lines = ['# Independent Calgary widths','',
             'Widths are ordered as recurrence, vocabulary and retrieval.',
             'All differences use the 96/64/64 reader as the reference. Negative values save bytes.','',
             '| R | V | T | Ideal Δ | Stream | Packed | ELF | ELF Δ | BSS Δ |',
             '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r,v,t in sorted(grid):
        row = grid[r,v,t]
        delta = (sum(row['files'])-sum(ref['files']))/(8*width.SCALE)
        lines.append(f"| {r} | {v} | {t} | {delta:+.2f} | {row['main']} | {row['packed']} | "
                     f"{row['total']} | {row['total']-ref['total']:+} | {row['bss']-ref['bss']:+} |")
    lines += ['', f"Minimum ELF size is {grid[best]['total']:,} bytes at {'/'.join(map(str,best))}.",
              '', '## Matched changes at fixed recurrent width','',
              '| R | Auxiliary widths | Cost | V alone | T alone | Interaction | Both |',
              '|---:|---|---|---:|---:|---:|---:|']
    for r,low,high in ((64,32,64),(96,32,64),(96,64,96)):
        block = corners(grid,r,low,high)
        for field in ('main','packed','total'):
            values = [row[field] for row in block]
            v,t,i = effects(*values)
            lines.append(f'| {r} | {low} → {high} | {field} | {v:+} | {t:+} | {i:+} | {values[3]-values[0]:+} |')
    return '\n'.join(lines)+'\n'


def certificate(rows):
    validate(rows)
    totals = [r['total'] for r in rows]
    lines = ['import Init','import Init.Omega','','namespace MinArc.IndependentWidths','',
             'theorem safePrefix (r v t i : Nat) (hv : v ≤ r) (ht : t ≤ r)',
             '    (use : i < v ∨ i < t) : i < r := by omega','',
             'theorem interaction (a b c d : Int) :',
             '    d - a = (b-a) + (c-a) + (d-b-c+a) := by omega','']
    for row in rows:
        r,v,t = PLANS[row['plan']]
        lines.extend([f'theorem plan_{r}_{v}_{t} :',
                      f"    {v} ≤ {r} ∧ {t} ≤ {r} ∧ {row['main']} + {row['packed']} + 61369 = {row['total']} := by decide",''])
    grid = {PLANS[row['plan']]:row['total'] for row in rows}
    for r,low,high in ((64,32,64),(96,32,64),(96,64,96)):
        a,b,c,d = corners(grid,r,low,high)
        v,t,i = effects(a,b,c,d)
        lines += [f'theorem changes_{r}_{low} :',
                  f'    ({b} : Int) - {a} = ({v}) ∧ ({c} : Int) - {a} = ({t}) ∧',
                  f'    ({d} : Int) - {b} - {c} + {a} = ({i}) ∧',
                  f'    ({d} : Int) - {a} = ({v}) + ({t}) + ({i}) := by decide','']
    lines += ['theorem minimum :',
              f'    {min(totals)} ∈ ({totals} : List Nat) ∧',
              f'    (∀ n ∈ ({totals} : List Nat), {min(totals)} ≤ n) := by decide','',
              'end MinArc.IndependentWidths']
    return '\n'.join(lines)+'\n'


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',nargs=3,type=Path,metavar=('WORK','SEED','SIGNALS'))
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--plans',action='store_true')
    args = parser.parse_args(argv)
    if args.plans or (not args.replay and not (HERE/"axes.json").exists()):
        print(json.dumps(PLANS,indent=2))
        return
    if args.replay:
        root,seed,signals = (x.resolve() for x in args.replay)
        rows = width.benchmark(root,seed,signals,args.jobs,plans=list(PLANS),build=build)
        (root/'axes.md').write_text(report(rows))
        (root/'Axes.lean').write_text(certificate(rows))
    else:
        rows = json.loads((HERE/'axes.json').read_text())
    if not (HERE/"axes.json").exists():
        print(report(rows))
        return
    for name, expected in [('axes.md',report(rows)), ('Axes.lean',certificate(rows))]:
        if (HERE/name).read_text()!=expected:
            raise ValueError(name)
    print(report(rows))
