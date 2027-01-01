"""Price the four layouts per orbit against the depth-32 fixed incumbent."""
import json
from pathlib import Path
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..tempering.build import r
from ..width_tiers import audit as widths, depth, runner
from .model import MENU, generate

HERE = Path(__file__).resolve().parent
BASE = 'd32_fixed'


def render(name):
    return depth.generate(BASE) if name == BASE else generate(name)


def grid():
    new = json.loads((HERE/'grid.json').read_text())
    r.check(tuple(new) == MENU)
    return {BASE: depth.grid()[BASE], **new}


def candidates(cells):
    return widths.check_grid(cells, (BASE, *MENU), render, {BASE: 'recall'})


def select(rows):
    # A layout family shares the stream. Once the measured minimum
    # packed charge rules out a strict improvement, keep the earlier tie.
    best = rows[0]
    for i in range(0, len(rows), 4):
        family = rows[i:i+4]
        floor = min(x['packed'] for x in family)
        if family[0]['main'] + 61369 + floor < best['total']:
            best = min(family, key=lambda x: x['total'])
    return best


def certificate(rows):
    best = select(rows)
    charges = ',\n  '.join(f"({x['main']}, {x['packed']})" for x in rows)
    return f"""import Std
namespace OrbitPrices
-- Fixed recall, feature, partition, residual, weights, joint.
-- Each block is columns then rows, keys 0 then 87.
def charges : List (Nat × Nat) := [
  {charges}]
def totals := charges.map fun p =>
  p.1 + p.2 + (42267-4800) + 4573 + (18253-4) + 1080
theorem attained : totals.length = 6*2*2 ∧
    totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {best['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2.2 n h)
end OrbitPrices
"""


def native():
    return json.loads((HERE/'native.json').read_text())


def verify():
    rows = candidates(grid())
    r.check((HERE/'Prices.lean').read_text() == certificate(rows))
    best = select(rows)
    r.check(best == min(rows, key=lambda x: x['total']))
    verify_native(best, native())
    return best


def ledger():
    costs = {n: cpu(v['forecast']['cost']) + cpu(v['repack']['cost'])
             for n, v in grid().items()}
    return dict(reused=costs.pop(BASE), pricing=costs,
                new_pricing=sum(costs.values()), replay=cpu(native()['cost']))


def run(w, seed, cal, path, mode):
    return runner.rebuild(w, seed, cal, path, mode, verify(), grid(), render)
