"""Cross fixed and staggered retention with recall depth at width 64."""
from ..five_experts import audit as five
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..tempering.build import r
from . import audit, runner
from ..word_retention.models import once
from ..five_experts.model import generate as expert
from .model import generate as wide

MENU = {f'd{d}_{clock}': (d, clock) for d in (8, 16, 32, 64, 128, 512)
        for clock in ('fixed', 'clocks')}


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
    r.check(list(measured) == [n for n in MENU if n not in ARCHIVED])
    measured['d32_fixed'] = five.read('grid')['recall']
    measured['d512_clocks'] = audit.read('recall')
    return {n: measured[n] for n in MENU}


def candidates(cells):
    return audit.check_grid(cells, MENU, generate, ARCHIVED)


def certificate(rows):
    charges = ',\n  '.join(f"({x['main']}, {x['packed']})" for x in rows)
    best = min(rows, key=lambda x: x['total'])
    minima = [min(x['total'] for x in rows if x['name'] == n) for n in MENU]
    return f"""import WidthTiers
namespace WidthTiers.Depth
-- One block per depth, fixed then clocks, four layouts per schedule.
def depths : List Nat := [8, 16, 32, 64, 128, 512]
def charges : List (Nat × Nat) := [
  {charges}]
def totals := charges.map fun p => price p.1 p.2
def minima : List Nat := {minima}
theorem coverage : totals.length = depths.length * 2 * 4 ∧
    minima.map some = (List.range 12).map
      (fun i => ((totals.drop (4*i)).take 4).min?) := by decide
theorem attained : totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide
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
    verify_native(winner, audit.read('depth-native'))
    return winner


def ledger():
    cells = grid()
    costs = {n: cpu(c['forecast']['cost']) + cpu(c['repack']['cost'])
             for n, c in cells.items()}
    return dict(pricing=costs, reused=list(ARCHIVED),
                new_pricing=sum(v for n, v in costs.items() if n not in ARCHIVED),
                replay=cpu(audit.read('depth-native')['cost']))


def run(w, seed, cal, path, mode):
    return runner.rebuild(w, seed, cal, path, mode, verify(), grid(), generate)
