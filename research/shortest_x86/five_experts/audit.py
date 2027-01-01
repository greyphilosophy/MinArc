"""Audit complete matched grids, frozen forecasts, costs and native receipts."""
import json
from pathlib import Path
from ..suffix import audit as suffix
from ..suffix.runner import cpu
from ..tempering.build import r
from ..width_tiers import audit as prior
from .model import MENU, generate

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def candidates(grid):
    r.check(grid['base']==prior.read('grid')['w64_base'])
    return prior.check_grid(grid,MENU,generate,{'base':'w64_base'})


def certificate(rows):
    values = ',\n  '.join(f"({x['main']}, {x['packed']})" for x in rows)
    best = min(x['total'] for x in rows)
    return f"""import FiveExperts
namespace FiveExperts
def measured : List (Nat × Nat) := [
  {values}]
def prices := measured.map fun x => price x.1 x.2
theorem attained : prices.length = 28 ∧ {best} ∈ prices ∧
    prices.all (fun n => decide ({best} ≤ n)) = true := by decide
theorem minimum (x : Nat × Nat) (hx : x ∈ measured) : {best} ≤ price x.1 x.2 := by
  have e : price x.1 x.2 ∈ prices := List.mem_map.mpr ⟨x,hx,rfl⟩
  exact of_decide_eq_true (List.all_eq_true.mp attained.2.2 _ e)
end FiveExperts
"""


def verify():
    grid = read('grid')
    rows = candidates(grid)
    r.check((HERE/'Prices.lean').read_text()==certificate(rows))
    winner = min(rows,key=lambda x:x['total'])
    native = read('native')
    suffix.verify_native(winner,native)
    return winner


def ledger():
    grid = read('grid')
    costs = {n:cpu(g['repack']['cost'])+cpu(g['forecast']['cost'])
             for n,g in grid.items() if n!='base'}
    costs['storage'] = cpu(read('storage')['cost'])
    costs['native'] = cpu(read('native')['cost'])
    return costs
