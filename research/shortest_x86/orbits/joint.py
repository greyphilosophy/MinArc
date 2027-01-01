"""Audit and replay every coefficient, cutoff, orientation and prefix key."""
import json
from . import audit as old
from .search import BASE, GRID, render
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..tempering.build import r
from ..width_tiers import audit as widths, runner

HERE = old.HERE
REUSED = (BASE, 'partition')


def read(filename):
    return json.loads((HERE/filename).read_text())


def grid():
    past = old.grid()
    fresh = read('joint.json')
    r.check(list(fresh) == [name for name in GRID if name not in REUSED])
    return {n: past[n] if n in REUSED else fresh[n] for n in (BASE, *GRID)}


def candidates(cells):
    rows = widths.check_grid(cells, (BASE, *GRID), render, {BASE: 'recall'})
    for x in rows:
        r.check(type(x['total']) is int and type(x['key']) is int)
    return rows


def certificate(rows):
    def item(x):
        model = 'none'
        if x['name'] != BASE:
            a, d = GRID[x['name']]
            model = f'some ({a},{d})'
        return (f"(({model},{str(x['columns']).lower()},{x['key']}),"
                f"{x['main']},{x['packed']})")
    data = ',\n  '.join(map(item, rows))
    winner = min(rows, key=lambda x: x['total'])
    return f"""import OrbitGrid
namespace OrbitGrid
def charges : List ((Option (Int × Nat) × Bool × Nat) × Nat × Nat) := [
  {data}]
theorem exhaustive : charges.map Prod.fst = keys := by decide
def totals := charges.map fun row => Orbits.price row.2.1 row.2.2
theorem attained : totals[{rows.index(winner)}]? = some {winner['total']} ∧
    totals.all (fun n => decide ({winner['total']} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {winner['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
end OrbitGrid
"""


def verify():
    rows = candidates(grid())
    r.check((HERE/'JointPrices.lean').read_text() == certificate(rows))
    best = min(rows, key=lambda x: x['total'])
    verify_native(best, read('joint-native.json'))
    return best


def ledger():
    costs = {n: cpu(v['forecast']['cost']) + cpu(v['repack']['cost'])
             for n, v in grid().items()}
    return dict(pricing=costs, reused=REUSED,
                new_pricing=sum(v for k, v in costs.items() if k not in REUSED),
                replay=cpu(read('joint-native.json')['cost']))


def run(w, seed, cal, path, mode):
    return runner.rebuild(w, seed, cal, path, mode, verify(), grid(), render)
