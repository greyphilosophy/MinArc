"""Generate kernel-checked Lean evidence for a last-document cost ledger."""
from pathlib import Path
import json
import subprocess
import tempfile


def source(report):
    proof = report['proof']
    values, potentials, cuts = proof['values'], proof['potential'], proof['cuts']
    n = len(values)
    if not 1 <= n <= 14 or len(potentials) != n+1:
        raise ValueError("invalid certificate dimension")

    def nat(x):
        if type(x) is not int or x < 0:
            raise ValueError("expected natural")
        return str(x)

    def numbers(xs):
        return '[' + ','.join(map(nat, xs)) + ']'

    def edge(p, i, j, k):
        return f'⟨{nat(p % (n+1))},{numbers(range(i,j))},{nat(j-1)},{nat(k)}⟩'

    keys = [(p,i,j) for p in range(-1,n) for i in range(n)
            for j in range(i+1,n+1) if not i <= p < j]
    rows = report['edges']
    if ([tuple(r[:3]) for r in rows] != keys or
            any(type(x) is not int for r in rows for x in r)):
        raise ValueError('missing, reordered or invalid edges')
    table = ',\n'.join(edge(*r) for r in rows)
    tariffs = ','.join(f'⟨{numbers(s)},{nat(v)}⟩' for s,v in cuts)
    prices = {(p,i,j): k for p,i,j,k in rows}
    path, prev = [], -1
    for region in report['plan']:
        i, j = region[0], region[-1]+1
        if region != list(range(i,j)):
            raise ValueError("not an interval")
        path.append(edge(prev,i,j,prices[prev,i,j]))
        prev = j-1
    size = nat(report['total'] - 2 - 4*n)
    return Path(__file__).with_name('OrderBound.lean').read_text() + f"""
open MinArc.OrderBound
set_option maxRecDepth 16000
set_option maxHeartbeats 20000000
def f (i : Nat) : Nat := {numbers(values)}[i]?.getD 0
def u (i : Nat) : Nat := {numbers(potentials)}[i]?.getD 0
def cuts : List Cut := [{tariffs}]
def table : List Edge := [{table}]
def winner : List Edge := [{','.join(path)}]
theorem localBounds : table.all (good f u cuts) = true := by decide
theorem feasible : route table {n} winner = true ∧
    (docs winner).Perm (List.range {n}) ∧ price winner = {size} := by decide
theorem optimal (es : List Edge) (h : route table {n} es = true)
    (perm : (docs es).Perm (List.range {n})) :
    price winner + {2+4*n} ≤ price es + {2+4*n} := by
  rw [feasible.2.2]
  exact Nat.add_le_add_right (certificate f u cuts table localBounds {n}
    (List.range {n}) {size} (by decide) es h perm) _
#print axioms feasible
#print axioms optimal
"""


def verify(report):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'Verify.lean'
        path.write_text(source(report))
        subprocess.run(['lean','-s','65536',path],check=True,timeout=240,
                       stdout=subprocess.PIPE, text=True)


if __name__ == '__main__':
    verify(json.loads(Path(__file__).with_name('document-order.json').read_text()))
