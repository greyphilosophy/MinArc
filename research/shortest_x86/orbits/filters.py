"""Full-price audit for finite character filters and equivalent routers."""
from . import joint
from .characters import CONTROL, NEW, render
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..tempering.build import r
from ..width_tiers import audit as widths, runner

HERE = joint.HERE
NAMES = (CONTROL, *NEW)
SAME = ((CONTROL, 'direct'), ('chi3', 'xor3'), ('chi4', 'xor4'), ('single', 'rate4'),
        ('bank1','rate1'), ('bank2','rate2'), ('bank3','rate3'), ('bank5','rate5'))


def grid():
    fresh = joint.read('filters.json')
    r.check(tuple(fresh) == NEW)
    return {CONTROL: joint.grid()[CONTROL], **fresh}


def candidates(cells):
    r.check(tuple(cells) == NAMES)
    rows = []
    # Equivalent implementations deliberately have identical forecasts.
    # Check each layout block, then verify the cross-block equalities.
    for name, cell in cells.items():
        rows.extend(widths.check_grid({name: cell}, [name], render, {}))
    r.check(len({x['sha'] for x in rows}) == len(rows))
    forecasts = {n: v['forecast']['rows'][0] for n,v in cells.items()}
    for a,b in SAME:
        for field in ('main', 'forecast', 'groups'):
            r.check(forecasts[a][field] == forecasts[b][field])
    r.check(len({v['forecast'] for v in forecasts.values()}) == len(NAMES)-len(SAME))
    return rows


def certificate(rows):
    def item(x):
        return (f"((.{x['name']},{str(x['columns']).lower()},{x['key']}),"
                f"{x['main']},{x['packed']})")
    data = ',\n  '.join(map(item, rows))
    winner = min(rows, key=lambda x: x['total'])
    return f"""import JointPrices
namespace FilterPrices
inductive Model where
  | a2d3 | direct | chi4 | chi3 | cross4 | recent | xor3 | xor4 | lag2 | lag4 | lag8 | lag16 | single | pair | triple | error
  | rate1 | rate2 | rate3 | rate4 | rate5
  | bank1 | bank2 | bank3 | bank5 | bank6 | bank7
  deriving DecidableEq
def models : List Model := [.a2d3,.direct,.chi4,.chi3,.cross4,.recent,.xor3,.xor4,.lag2,.lag4,.lag8,.lag16,.single,.pair,.triple,.error,
  .rate1,.rate2,.rate3,.rate4,.rate5,.bank1,.bank2,.bank3,.bank5,.bank6,.bank7]
def keys := models.flatMap fun m => [true,false].flatMap fun c =>
  [0,87].map fun k => (m,c,k)
def charges : List ((Model × Bool × Nat) × Nat × Nat) := [
  {data}]
theorem coverage : keys.Nodup ∧ keys.length = 108 ∧
    charges.map Prod.fst = keys := by decide
def totals := charges.map fun row => Orbits.price row.2.1 row.2.2
theorem attained : totals[{rows.index(winner)}]? = some {winner['total']} ∧
    totals.all (fun n => decide ({winner['total']} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ totals) : {winner['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
theorem combined (n : Nat) (h : n ∈ totals ++ OrbitGrid.totals) :
    {winner['total']} ≤ n := by
  rcases List.mem_append.mp h with here | prior
  · exact minimum n here
  · exact Nat.le_trans (by decide : {winner['total']} ≤ 569169) (OrbitGrid.minimum n prior)
end FilterPrices
"""


def verify():
    rows = candidates(grid())
    r.check((HERE/'FilterPrices.lean').read_text() == certificate(rows))
    best = min(rows, key=lambda x: x['total'])
    verify_native(best, joint.read('filter-native.json'))
    recent = min((x for x in rows if x['name'] == 'recent'), key=lambda x: x['total'])
    verify_native(recent, joint.read('recent-native.json'))
    return best


def ledger():
    costs = {n: cpu(v['forecast']['cost']) + cpu(v['repack']['cost'])
             for n,v in grid().items()}
    return dict(pricing=costs, reused=CONTROL, new_pricing=sum(costs[n] for n in NEW),
                replay=cpu(joint.read('filter-native.json')['cost']),
                recent_replay=cpu(joint.read('recent-native.json')['cost']))


def run(w, seed, cal, path, mode):
    return runner.rebuild(w, seed, cal, path, mode, verify(), grid(), render)
