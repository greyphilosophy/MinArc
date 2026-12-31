"""Cross-check the measured table and its Lean price certificate."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / name).read_text())


def check(ok):
    if not ok:
        raise ValueError("invalid Shannon discovery evidence")


def certificate():
    data = read("discovery.json")
    rows = read("prices.json")["rows"]
    native = read("../recurrence/evidence/native.json")
    check(data["coded"] == 18014432 and len(rows) == 8)
    check(data["forecast"] == read("../suffix/rebuild.json")["winner"]["forecast"])
    check(data["changes"]["32"] == [])
    previous = set()
    for k, n in [(24, 1), (16, 2), (8, 24)]:
        changes = dict(data["changes"][str(k)])
        check(len(changes) == n and previous <= changes.items())
        previous = set(changes.items())
    check(rows[0] == data["winner"])
    check(native["exact"] and native["status"] == 0 and native["sha"] == rows[0]["sha"])
    for i, row in enumerate(rows):
        check(row["plan"] == [None, 24, 16, 8][i // 2])
        check(row["columns"] == (i % 2 == 0))
        check(row["main"] == rows[i - i % 2]["main"])
        check(
            row["geo"] == 42267 and row["main"] + row["packed"] + 61369 == row["total"]
        )
    joint = read("shared.json")
    shared = read("shared_prices.json")["rows"]
    check(len(shared) == 8 and joint["groups"] == [[2, 3, 1, 46]])
    for key in ("forecast", "counts_sha", "decisions_sha"):
        check(data[key] == joint[key])
    check(joint["winner"] == min(shared, key=lambda r: r["total"]))
    for i, row in enumerate(shared):
        check(row["plan"] == [None, [0, "range"], [0, "direct"], [0, "switch"]][i // 2])
        check(row["columns"] == (i % 2 == 0))
        reference = rows[(4 if i >= 2 else 0) + i % 2]
        check(row["main"] == reference["main"])
        if i < 4 or i >= 6:
            check(row["sha"] == reference["sha"])
        check(
            row["geo"] == 42267 and row["main"] + row["packed"] + 61369 == row["total"]
        )
    scan = read("stride.json")
    stride = read("stride_prices.json")["rows"]
    check(scan["coded"] == data["coded"] and scan["forecast"] == data["forecast"])
    check(scan["tried"] == 36615876 and len(scan["finalists"]) == 6)
    plans = [None]
    for i, proposal in enumerate(scan["finalists"]):
        a, w, step, n, d = proposal["rule"]
        check(w == (1, 2, 4)[i // 2] and step > w and n in (2, 4, 8))
        check(a + min(0, d) >= 0 and a + (n - 1) * step + w + max(0, d) <= 16384)
        check(proposal["objective"] == ("total" if i % 2 else "minimum"))
        check(len(proposal["band_bits"]) == n and proposal["strict_bits"] >= 1)
        if i % 2 == 0:
            check(min(proposal["band_bits"]) >= 1)
        plans.append(proposal["rule"])
    check(len(stride) == 2 * len(plans))
    check(scan["winner"] == min(stride, key=lambda r: r["total"]))
    for i, row in enumerate(stride):
        check(row["plan"] == plans[i // 2] and row["columns"] == (i % 2 == 0))
        check(row["main"] == stride[i - i % 2]["main"])
        check(
            row["geo"] == 42267 and row["main"] + row["packed"] + 61369 == row["total"]
        )
        if i < 2:
            check(row["sha"] == rows[i]["sha"])
    rows = list({row["sha"]: row for row in rows + shared + stride}.values())
    pairs = [(r["main"], r["packed"]) for r in rows]
    return f"""import Init

namespace ShannonPrices

def rows : List (Nat × Nat) := {pairs}

def cost (p : Nat × Nat) := p.1 + p.2 + 61369

theorem measured : rows.length = {len(rows)} ∧ 570198 ∈ rows.map cost ∧
    rows.all (fun p => decide (570198 ≤ cost p)) = true := by decide

theorem minimum (p : Nat × Nat) (h : p ∈ rows) : 570198 ≤ cost p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p h)

end ShannonPrices
"""


if __name__ == "__main__":
    check((ROOT / "Prices.lean").read_text() == certificate())
