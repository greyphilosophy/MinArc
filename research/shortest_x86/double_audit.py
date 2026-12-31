"""Audit emitted sizes separately from ideal likelihood bounds. No cache required."""

import json
from pathlib import Path

ROOT = Path(__file__).with_name("double_evidence")
HERE = ROOT.parent


def check(condition):
    if not condition:
        raise ValueError("invalid double-base receipt")


def read(path):
    return json.loads(path.read_text())


def audit():
    base = read(HERE / "suffix/rebuild.json")["winner"]
    fallback = read(HERE / "vocabulary/cross4096.json")["rows"][0]
    pairs = []
    for name, plans in [
        ("priced", [210, 310, 510, 320, 520, 321, 322]),
        ("free", [330, 530, 331, 332]),
    ]:
        prices = read(ROOT / (name + ".json"))["rows"]
        bounds = read(ROOT / (name + "_bounds.json"))
        check(bounds["forecast"] == base["forecast"] and bounds["coded"] == 18014432)
        check(len(prices) == 2 * (len(plans) + 1))
        check(prices[0]["sha"] == base["sha"])
        check(len(bounds["bounds"]) == len(plans))
        cap = bounds["relaxation"]
        check(
            cap["anchor_bits"] == 22
            and cap["slack_scaled"] == 1002410751004874
            and cap["scale"] == 2**50
            and cap["ceiling_bits"] == 24
        )
        for i, plan in enumerate([None] + plans):
            key = None if plan is None else list(map(int, str(plan)))
            if i:
                point = bounds["bounds"][i - 1]
                check(point["plan"] == key and point["ceiling_bits"] <= 24)
                check(len(point["adjustments"]) == 32 and point["adjustments"][0] == 0)
                check(max(map(abs, point["adjustments"])) <= 63)
                check(len(point["codes"]) == point["table_bytes"])
            a, b = prices[2 * i : 2 * i + 2]
            check(a["main"] == b["main"] and a["columns"] and not b["columns"])
            check(sum(g["coded"] for g in a["groups"]) == 18014432)
            for row in (a, b):
                check(row["plan"] == key and row["geo"] == 42267)
                check(row["total"] == 61369 + row["packed"] + row["main"])
                if i or name == "priced":
                    pairs.append((row["main"], row["packed"]))
    check(fallback["sha"] == read(HERE / "vocabulary/native.json")["sha"])
    check(fallback["total"] == 61369 + fallback["main"] + fallback["packed"])
    pairs.append((fallback["main"], fallback["packed"]))
    return pairs


def certificate():
    pairs = audit()
    return f"""import Init

namespace DoublePrices

def sizes : List (Nat × Nat) := {pairs}

def price (p : Nat × Nat) := p.1 + p.2 + 61369

theorem measured : sizes.length = 25 ∧ 569579 ∈ sizes.map price ∧
    sizes.all (fun p => decide (569579 ≤ price p)) = true := by decide

theorem lower (p : Nat × Nat) (hp : p ∈ sizes) : 569579 ≤ price p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p hp)

theorem localMinimum : 570198 ∈ (sizes.take 24).map price ∧
    (sizes.take 24).all (fun p => decide (570198 ≤ price p)) = true := by decide

end DoublePrices
"""


if __name__ == "__main__":
    check((HERE / "DoublePrices.lean").read_text() == certificate())
