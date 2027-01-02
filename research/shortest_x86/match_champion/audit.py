"""Link all grid entries and standalone receipts to the finite Lean proof."""
import json
from .bench import BASE, HIDDEN, HERE, PLANS


def require(value):
    if not value:
        raise ValueError('inconsistent match evidence')


def select(rows):
    return min(rows, key=lambda row: row['total'])


def check(rows):
    require([row['index'] for row in rows] == list(range(-1,18)))
    base = rows[0]
    require(base['sha'] == BASE and base['total'] == 569139 and base['plan'] is None)
    guided = select(rows[1:17])
    expected = PLANS + [HIDDEN, tuple(guided['plan'])]
    require([tuple(row['plan']) for row in rows[1:]] == expected)
    for row in rows:
        require(all(type(row[key]) is int and row[key] > 0
                    for key in ('main','packed','total','bss')))
        require(row['main'] + row['packed'] + 61369 == row['total'])
        require(row['coded'] == [15875936, 2138496])
        require(len(bytes.fromhex(row['sha'])) == 32)
        if row['plan']:
            _, _, bits, ways = row['plan']
            require(row['bss'] >= base['bss'] + 2252812 + 4*(1 << bits)*ways)
    return select(rows)


def certificate(rows):
    winner = check(rows)
    def pair(row):
        return f"({row['main']}, {row['packed']})"
    def plan(row):
        return '⟨' + ', '.join(map(str,row['plan'])) + '⟩'
    entries = ',\n  '.join(f'({plan(r)}, {pair(r)})' for r in rows[1:])
    head = select(rows[1:17])
    head_idx = rows.index(head) - 1
    totals = [r['total'] for r in rows]
    return f"""import Passage
namespace MinArc.Passage

def measured : List (Plan × Nat × Nat) := [
  {entries}]
def prices := ({pair(rows[0])} :: measured.map Prod.snd).map fun p => charge p.1 p.2

theorem coverage : (measured.take 16).map Prod.fst = plans ∧ measured.length = 18 := by decide
theorem guided : (measured.map Prod.fst)[17]? = (measured.map Prod.fst)[{head_idx}]? ∧
    {head_idx} < 16 ∧ prices[{head_idx+1}]? = some {head['total']} ∧
    ((prices.drop 1).take 16).all (fun x => decide ({min(totals[1:17])} ≤ x)) = true ∧
    {min(totals[1:17])} ∈ (prices.drop 1).take 16 := by decide
theorem winner : prices[{rows.index(winner)}]? = some {winner['total']} ∧
    prices.all (fun x => decide ({winner['total']} ≤ x)) = true := by decide
theorem minimum (x : Nat) (h : x ∈ prices) : {winner['total']} ≤ x :=
  of_decide_eq_true (List.all_eq_true.mp winner.2 x h)
end MinArc.Passage
"""


def audit():
    rows = json.loads((HERE/'grid.json').read_text())
    best = check(rows)
    require(certificate(rows) == (HERE/'Prices.lean').read_text())
    for file, row in [('native.json', best), ('challenger.json', select(rows[1:]))]:
        receipt = json.loads((HERE/file).read_text())
        require(receipt['sha'] == row['sha'] and receipt['status'] == 0)
        require(receipt['native'] and receipt['exact'] and receipt['size'] == 3141622)
        require(receipt['output'] == '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
    return best


if __name__ == '__main__':
    print(audit())
