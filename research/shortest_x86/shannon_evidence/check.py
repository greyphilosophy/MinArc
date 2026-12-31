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
    asym = read("asymmetric.json")
    prices = read("asymmetric_prices.json")["rows"]
    diff = read("asymmetric_probe.json")
    names = [
        "calibration",
        "decomposition",
        "partitions",
        "direction",
        "precision",
        "joint",
    ]
    check(list(asym["plans"]) == names and list(asym["validation"]) == names)
    check(len(asym["oracles"]) == 3 and data["forecast"] in asym["oracles"])
    for audit in asym["oracles"].values():
        bits = audit["bits"]
        check(
            0
            <= bits["directional"]
            <= bits["unfolded"]
            <= bits["folded"]
            <= bits["folded_grid"]
        )
        check(
            bits["unfolded"]
            <= bits["unfolded_grid"]
            <= bits["folded_grid"]
            <= bits["base"]
        )
        check(audit["asymmetry_bytes"] == (bits["folded"] - bits["unfolded"]) / 8)
        check([s["prior"] for s in audit["validation"]] == [16, 256, 4096])
    for rules in asym["plans"].values():
        seen = []
        for a, b, d, m, step in rules:
            check(
                0 <= a < b <= 32768
                and m in (0, 1, 2)
                and step > 0
                and 32768 % step == 0
            )
            check(a // step * step + d >= 0 and (b - 1) // step * step + d < 32768)
            check(
                all(
                    b <= c or e <= a or (m != 2 and f != 2 and m != f)
                    for c, e, f in seen
                )
            )
            seen.append((a, b, m))
    check(diff["n"] == 524288)
    check([x["name"] for x in diff["rows"]] == names + ["multiply", "subtract"])
    check(diff["rows"][0]["sha"] == diff["rows"][-1]["sha"] == diff["rows"][-2]["sha"])
    menu = [None, "multiply", "subtract", *names]
    check(len(prices) == 2 * len(menu))
    for i, row in enumerate(prices):
        check(row["plan"] == menu[i // 2] and row["columns"] == (i % 2 == 0))
        check(
            row["geo"] == 42267 and row["total"] == 61369 + row["main"] + row["packed"]
        )
        check(row["main"] == prices[i - i % 2]["main"])
        if i < 2:
            check(row["sha"] == rows[i]["sha"])
        if i % 2 == 0:
            check(sum(g["coded"] for g in row["groups"]) == data["coded"])
    check(prices[0] == asym["winner"] == min(prices, key=lambda r: r["total"]))
    check([r["plan"] for r in prices if r["total"] == 570198] == [None, "calibration"])
    replay = read("asymmetric_native.json")
    attempt = read("asymmetric_control_attempt.json")
    check(
        attempt["sha"] == native["sha"]
        and attempt["status"] == -9
        and not attempt["exact"]
    )
    check(replay["sha"] == prices[6]["sha"] and prices[6]["plan"] == "calibration")
    check(replay["native"] and replay["status"] == 0 and replay["exact"])
    check(replay["size"] == native["size"] == 3141622)
    check(replay["output"] == native["output"])
    union = rows + shared + stride + prices
    unique = {row["sha"]: row for row in union}
    for row in union:
        check(unique[row["sha"]]["total"] == row["total"])
    rows = list(unique.values())
    pairs = [(r["main"], r["packed"]) for r in rows]
    return f"""import Init

namespace ShannonPrices

def rows : List (Nat × Nat) := {pairs}

def cost (p : Nat × Nat) := p.1 + p.2 + 61369

theorem measured : rows.length = {len(rows)} ∧ 570198 ∈ rows.map cost ∧
    rows.all (fun p => decide (570198 ≤ cost p)) = true := by decide

theorem ties : (rows.filter fun p => cost p == 570198) =
    [(495559,13270), (495551,13278)] := by decide

theorem minimum (p : Nat × Nat) (h : p ∈ rows) : 570198 ≤ cost p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p h)

end ShannonPrices
"""


if __name__ == "__main__":
    check((ROOT / "Prices.lean").read_text() == certificate())
