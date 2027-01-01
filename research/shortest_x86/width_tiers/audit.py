"""Audit complete matched grids, frozen forecasts, costs and native receipts."""
import json
from pathlib import Path
from ..suffix import audit as suffix
from ..suffix.runner import cpu
from ..tempering.build import r
from ..word_retention import audit as prior
from .model import MENU, generate

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


def candidates(grid):
    r.check(grid['w32_base']['forecast']==prior.read('posterior'))
    return check_grid(grid,MENU,generate,{'w32_base':'posterior'})


def check_grid(grid,menu,render,aliases):
    r.check(list(grid)==list(menu))
    rows = []
    for name,cell in grid.items():
        report, repack = cell['forecast'], cell['repack']
        r.check(cpu(report['cost'])>0 and cpu(repack['cost'])>0)
        r.check(repack['sources']==[r.sha256(s.encode()).hexdigest() for s in render(name)])
        a,b = report['rows']
        for field in ('main','groups','forecast','name'):
            r.check(a[field]==b[field])
        r.check(a['name']==aliases.get(name,name))
        r.check(len(repack['rows'])==4)
        for idx,row in enumerate(repack['rows']):
            raw = (a,b)[idx//2]
            r.check(raw['columns'] is row['columns'] is (idx<2))
            r.check(row['key']==(0,87)[idx%2])
            if row['key']==0:
                r.check(all(row[k]==raw[k] for k in ('sha','packed','total')))
            merged = dict(raw,**row)
            suffix.price(merged)
            rows.append(dict(row,name=name,main=raw['main']))
    r.check(len({x['sha'] for x in rows})==len(rows))
    r.check(len({cell['forecast']['rows'][0]['forecast'] for cell in grid.values()})==len(menu))
    return rows


def certificate(rows):
    values = ',\n  '.join(f"({x['main']}, {x['packed']})" for x in rows)
    best = min(x['total'] for x in rows)
    pairs = ', '.join(f"({min(x['total'] for x in rows[k:k+4])}, {min(x['total'] for x in rows[k+4:k+8])})"
                      for k in range(0,len(rows),8))
    return f"""import WidthTiers
namespace WidthTiers
def measured : List (Nat × Nat) := [
  {values}]
def prices := measured.map fun x => price x.1 x.2
theorem attained : prices.length = 32 ∧ {best} ∈ prices ∧
    prices.all (fun n => decide ({best} ≤ n)) = true := by decide
theorem minimum (x : Nat × Nat) (hx : x ∈ measured) : {best} ≤ price x.1 x.2 := by
  have e : price x.1 x.2 ∈ prices := List.mem_map.mpr ⟨x,hx,rfl⟩
  exact of_decide_eq_true (List.all_eq_true.mp attained.2.2 _ e)
-- Row order is width, tier flag, orientation, key. Re-evaluate both
-- four-layout minima for every width before comparing the matched pairs.
def pairs : List (Nat × Nat) := [{pairs}]
def cheapest (n : Nat) := ((prices.drop n).take 4).foldl Nat.min 1000000
theorem tierPenalty :
    pairs = (List.range 4).map (fun n => (cheapest (8*n), cheapest (8*n+4))) ∧
    pairs.all (fun p => decide (p.1 + 103 ≤ p.2)) = true := by decide
end WidthTiers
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
    costs = {n:cpu(g['repack']['cost'])+(0 if n=='w32_base' else cpu(g['forecast']['cost']))
             for n,g in grid.items()}
    costs['native'] = cpu(read('native')['cost'])
    return costs
