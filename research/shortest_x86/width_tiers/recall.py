"""Extend the frozen width grid with ungated 64-wide Recall + Clocks."""
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from . import audit, runner
from .model import MENU
from .audit import r

NAME = 'w64_recall_clocks'


def grid():
    return {**audit.read('grid'), NAME: audit.read('recall')}


def candidates(cells):
    r.check(cells['w32_base']['forecast'] == audit.prior.read('posterior'))
    return audit.check_grid(cells, [*MENU, NAME], audit.generate, {'w32_base': 'posterior'})


def certificate(rows):
    values = ',\n  '.join(f"({x['main']}, {x['packed']})" for x in rows)
    best = min(x['total'] for x in rows)
    control, trial = [min(x['total'] for x in rows if x['name'] == name)
                      for name in ('w64_base', NAME)]
    return f"""import WidthTiers
namespace WidthTiers.Recall
-- At width 64 the clock coefficient is (64+i)/128.
theorem clockRange (i : Nat) (h : i < 64) :
    64 ≤ 64+i ∧ 64+i < 128 := by omega

-- Any signed-byte dot product prefix with the 32-bit age penalty
-- stays within signed 32-bit range.
theorem scoreBounds (n age : Nat) (dot : Int)
    (hn : n ≤ 64) (ha : age ≤ 32)
    (lo : -(127 * 128 * (n : Int)) ≤ dot) (hi : dot ≤ 128 * 128 * (n : Int)) :
    -2147483648 ≤ dot - 80 * age ∧ dot - 80 * age ≤ 2147483647 := by omega

-- Eight archived models followed by the ungated 64-wide pair.
def charges : List (Nat × Nat) := [
  {values}]
def totals := charges.map fun p => price p.1 p.2
theorem minimum : totals.length = 36 ∧ {best} ∈ totals ∧
    totals.all (fun n => decide ({best} ≤ n)) = true := by decide
def four (i : Nat) := (totals.drop i).take 4
theorem matched :
    (four 16).min? = some {control} ∧ (four 32).min? = some {trial} ∧
    ({control} : Int) - {trial} = ({control-trial}) := by decide
end WidthTiers.Recall
"""


def verify():
    audit.verify()
    rows = candidates(grid())
    r.check((audit.HERE/'Recall.lean').read_text() == certificate(rows))
    verify_native(min(rows[-4:], key=lambda x: x['total']), audit.read('recall-native'))
    return min(rows, key=lambda x: x['total'])


def ledger():
    cell = audit.read('recall')
    return dict(historical=sum(audit.ledger().values()),
                forecast=cpu(cell['forecast']['cost']), repack=cpu(cell['repack']['cost']),
                replay=cpu(audit.read('recall-native')['cost']))


def run(w, seed, cal, path, mode):
    return runner.rebuild(w, seed, cal, path, mode, verify(), grid())
