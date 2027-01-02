"""Check measurements and bind the attained layout to the native receipt."""
from itertools import product
import json
from pathlib import Path
import re

from .model import SCORES

HERE = Path(__file__).resolve().parent
CONTROL = '3d4033534b28c58674a55b42152df40c1282e5bbdc8d573438f690c0b6d38849'
WINNER = '40397ae720310a6c0e2e50b35f2f95bd1108db97817aefc7c6d08d72346e70ae'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(name):
    return json.loads((HERE/name).read_text())


def validate(rows, receipt):
    keys = list(product(SCORES, (False, True), (True, False), (0, 87)))
    forecasts = {}
    for r, key in zip(rows, keys, strict=True):
        require((r['mode'], r['compact'], r['columns'], r['key']) == key and
                type(r['compact']) is bool and type(r['columns']) is bool and
                type(r['key']) is int, 'layout order')
        require(all(type(r[k]) is int and r[k] > 0 for k in ('main','packed','total'))
                and r['total'] == r['main'] + r['packed'] + 61369, 'cost')
        require(all(re.fullmatch('[a-f0-9]{64}', r[k]) for k in ('forecast','sha')), 'digest')
        pair = r['forecast'], r['main']
        require(forecasts.setdefault(r['mode'], pair) == pair, 'forecast drift')
    require(forecasts['age'] == forecasts['signed'], 'age mismatch')
    require(rows[1]['sha'] == CONTROL and rows[36]['sha'] == WINNER, 'image mismatch')
    require(receipt['native'] is True and receipt['exact'] is True and
            receipt['status'] == 0 and receipt['size'] == 3141622 and
            receipt['sha'] == WINNER and receipt['output'] == OUTPUT, 'replay')


def certificate(rows):
    lines = []
    for r in rows:
        c, t = str(r['compact']).lower(), str(r['columns']).lower()
        lines.append(f"((.{r['mode']},{c},{t},{r['key']}),{r['main']},{r['packed']})")
    return TEMPLATE.replace('-- rows', ',\n  '.join(lines))


TEMPLATE = """import Std
namespace MinArc.AgePrices
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000

inductive Mode where
  | base | recent | reuse | age | signed | learn | bonus | adapt | credit
  deriving DecidableEq
abbrev Key := Mode × Bool × Bool × Nat
def modes := [Mode.base, .recent, .reuse, .age, .signed, .learn, .bonus, .adapt, .credit]
def menu : List Key := modes.flatMap fun m =>
  [false,true].flatMap fun compact =>
    [true,false].flatMap fun cols => [0,87].map fun k => (m,compact,cols,k)
def rows : List (Key × Nat × Nat) := [
  -- rows]
def prices := rows.map fun r => r.2.1 + r.2.2 + (42267-4800) + 4573 + 18249 + 1080

theorem coverage : rows.map Prod.fst = menu ∧ menu.length = 72 ∧
    modes.Nodup := by decide

theorem winners : (rows.zip prices).filter (fun x => decide (x.2 ≤ 569079)) =
    [(((.signed,true,true,0),492908,14802),569079),
     (((.signed,true,true,87),492908,14802),569079)] := by decide

theorem attained : prices[36]? = some 569079 ∧
    prices.all (fun n => decide (569079 ≤ n)) = true := by decide

theorem minimum (n : Nat) (h : n ∈ prices) : 569079 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp attained.2 n h)

-- The four builds at each offset vary orientation and prefix key.
def best (i : Nat) := ((prices.drop i).take 4).foldl min 1000000
theorem attribution : best 0 = 569117 ∧ best 4 = 569084 ∧ best 36 = 569079 ∧
    best 4 + 33 = best 0 ∧ best 36 + 5 = best 4 ∧
    492908 + 23 = 492931 ∧ 14784 + 18 = 14802 := by decide
end MinArc.AgePrices
"""


def audit():
    rows = read('layouts.json')
    validate(rows, read('native.json'))
    require(certificate(rows) == (HERE/'Prices.lean').read_text(), 'stale certificate')


if __name__ == '__main__':
    audit()
