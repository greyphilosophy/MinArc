"""Cross fixed and staggered retention with recall depth at width 64."""
from ..five_experts import audit as five
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..tempering.build import r
from . import audit, runner
from ..word_retention.models import once
from ..five_experts.model import generate as expert
from .model import generate as wide

ORIGINAL = {f'd{d}_{clock}': (d, clock) for d in (8, 16, 32, 64, 128, 512)
        for clock in ('fixed', 'clocks')}


EXTRA = {f'd{d}_fixed': (d, 'fixed') for d in (24, 36, 40, 48, 56)}
MENU = ORIGINAL | EXTRA


def generate(name):
    depth, clock = MENU[name]
    if clock == 'fixed':
        source, trie = expert('recall')
        old = 32
    else:
        source, trie = wide('w64_recall_clocks')
        old = 512
    if depth != old:
        source = once(source, f'#define NEIGHBORS {old}', f'#define NEIGHBORS {depth}')
    return source, trie


ARCHIVED = {'d32_fixed': 'recall', 'd512_clocks': 'w64_recall_clocks'}


def grid():
    measured = audit.read('depth')
    r.check(list(measured) == [n for n in ORIGINAL if n not in ARCHIVED])
    measured['d32_fixed'] = five.read('grid')['recall']
    measured['d512_clocks'] = audit.read('recall')
    added = audit.read('depth-extra')
    r.check(list(added) == list(EXTRA))
    return {n: measured[n] for n in ORIGINAL} | added


def candidates(cells):
    return audit.check_grid(cells, MENU, generate, ARCHIVED)


def certificate(rows):
    charges = ',\n  '.join(f"({x['main']}, {x['packed']})" for x in rows)
    best = min(rows, key=lambda x: x['total'])
    minima = [min(x['total'] for x in rows if x['name'] == n) for n in MENU]
    return f"""import WidthTiers
namespace WidthTiers.Depth
-- First the paired grid, then five fixed-only depths. Four layouts per cell.
def depths : List Nat := [8, 16, 32, 64, 128, 512]
def extraDepths : List Nat := [24, 36, 40, 48, 56]
def charges : List (Nat × Nat) := [
  {charges}]
def totals := charges.map fun p => price p.1 p.2
def minima : List Nat := {minima}
theorem coverage : totals.length = (depths.length * 2 + extraDepths.length) * 4 ∧
    minima.map some = (List.range 17).map
      (fun i => ((totals.drop (4*i)).take 4).min?) := by decide
theorem ringIndex (d cursor : Nat) (hd : d ∈ extraDepths) :
    cursor % d < d := by
  have pos : extraDepths.all (fun n => decide (0 < n)) = true := by decide
  exact Nat.mod_lt _ (of_decide_eq_true (List.all_eq_true.mp pos _ hd))
theorem attained : totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide
theorem oneByteMargin :
    minima[4]? = some 569173 ∧ minima[13]? = some 569174 ∧
    (minima.eraseIdx 4).all (fun n => decide (569173 + 1 ≤ n)) = true := by decide
theorem minimum (x : Nat) (hx : x ∈ totals) : {best['total']} ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 _ hx)
-- The ring stores 64 signed bytes and two 32-bit words per entry.
def ringBytes (depth : Nat) := 256 * depth * (64 + 8)
theorem growth (d extra : Nat) :
    ringBytes (d+extra) = ringBytes d + 18432*extra := by
  unfold ringBytes
  omega
end WidthTiers.Depth
"""


def verify():
    rows = candidates(grid())
    r.check((audit.HERE/'Depth.lean').read_text() == certificate(rows))
    winner = min(rows, key=lambda x: x['total'])
    original = min((x for x in rows if x['name'] in ORIGINAL), key=lambda x: x['total'])
    verify_native(original, audit.read('depth-native'))
    failed = audit.read('depth-interrupted')
    r.check(failed['sha'] == winner['sha'] and failed['status'] == -9
            and failed['exact'] is False and cpu(failed['cost']) > 0)
    verify_native(winner, audit.read('depth-replay'))
    return winner


def ledger():
    cells = grid()
    costs = {n: cpu(c['forecast']['cost']) + cpu(c['repack']['cost'])
             for n, c in cells.items()}
    return dict(pricing=costs, reused=list(ORIGINAL),
                new_pricing=sum(costs[n] for n in EXTRA),
                interrupted=cpu(audit.read('depth-interrupted')['cost']),
                replay=cpu(audit.read('depth-replay')['cost']))


def run(w, seed, cal, path, mode):
    return runner.rebuild(w, seed, cal, path, mode, verify(), grid(), generate)
