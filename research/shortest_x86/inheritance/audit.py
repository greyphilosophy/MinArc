"""Check all priced layouts against both legacy models and the Lean table."""
import json
from pathlib import Path
from ..orbits.joint import read as orbit
from ..suffix.audit import verify_native
from ..suffix.runner import cpu
from ..tempering.build import r
from ..width_tiers import depth, runner
from ..width_tiers.audit import check_grid
from .diagnostics import ORDER
from .model import MENU, render

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def choose(rows):
    return min(rows, key=lambda x: (x['total'], x['name'] not in ('keep','single_keep')))


def validate(grid, loss):
    rows = check_grid(grid, MENU, render, {})
    for name, old in [('keep',depth.grid()['d32_fixed']), ('single_keep',orbit('second.json')['single'])]:
        r.check(grid[name]['repack']['rows'] == old['repack']['rows'])
    r.check(list(loss['loss']) == list(MENU) and cpu(loss['cost']) > 0)
    for name, values in loss['loss'].items():
        r.check(list(values) == ORDER and all(v > 0 for v in values.values()))
        control = 'single_keep' if name.startswith('single_') else 'keep'
        r.check(values['book1'] == loss['loss'][control]['book1'])
        groups = grid[name]['forecast']['rows'][0]['groups']
        for files, g in zip((ORDER[:10], ORDER[10:]), groups, strict=True):
            # Group totals use a different summation order and five decimal places.
            r.check(abs(sum(values[f] for f in files)-g['ideal_bytes']) < 0.00005)
    return rows


def certificate(rows):
    def entry(x):
        name = x['name']
        single = str(name.startswith('single_')).lower()
        policy = name.removeprefix('single_')
        orient = str(x['columns']).lower()
        return f"(({single},.{policy},{orient},{x['key']}),{x['main']},{x['packed']})"
    table = ',\n  '.join(map(entry, rows))
    best = choose(rows)
    return f"""import Inheritance
namespace Inheritance

def charges : List ((Bool × Policy × Bool × Nat) × Nat × Nat) := [
  {table}]

def totals := charges.map fun x => price x.2.1 x.2.2

theorem coverage : charges.map Prod.fst = keys ∧ keys.Nodup ∧ keys.length = 32 := by decide

theorem attained : totals[{rows.index(best)}]? = some {best['total']} ∧
    totals.all (fun n => decide ({best['total']} ≤ n)) = true := by decide

theorem minimum (n : Nat) (h : n ∈ totals) : {best['total']} ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)

end Inheritance
"""


def verify():
    rows = validate(read('grid'), read('loss'))
    r.check((HERE/'Prices.lean').read_text() == certificate(rows))
    best = choose(rows)
    reports = read('native')
    r.check(list(reports) == list(MENU))
    for name, receipt in reports.items():
        r.check(cpu(receipt["cost"]) > 0 and receipt["peak"] > 0)
        verify_native(choose([x for x in rows if x['name'] == name]), receipt)
    for name, failed in read('interrupted').items():
        r.check(failed['sha'] == reports[name]['sha'] and failed['status'] == -9)
        r.check(failed['exact'] is False and cpu(failed['cost']) > 0)
    return best


def ledger():
    return dict(pricing=sum(cpu(c[k]['cost']) for c in read('grid').values()
                            for k in ('forecast','repack')),
                diagnostics=cpu(read('loss')['cost']),
                interrupted=sum(cpu(rec['cost']) for rec in read('interrupted').values()),
                standalone=sum(cpu(rec['cost']) for rec in read('native').values()))


def run(out, seed, cal, signals, mode):
    if mode != 'bench':
        return runner.rebuild(out, seed, cal, signals, mode, verify(), read('grid'), render)
    from .bench import run as measure
    measure(out, seed, cal, signals)
    grid, loss = (json.loads((out/f).read_text()) for f in ('grid.json','loss.json'))
    rows = validate(grid, loss)
    r.check(certificate(rows) == (HERE/'Prices.lean').read_text())
    best = choose(rows)
    r.check(best == verify())
    data = (out/(best['name']+'-keys')/'winner.run').read_bytes()
    r.check(r.sha256(data).hexdigest() == best['sha'])
    exe = out/'winner.run'
    exe.write_bytes(data)
    exe.chmod(0o700)
    return best
