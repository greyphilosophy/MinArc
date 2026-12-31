"""Check the complete linked comparison and bind its sizes to Lean."""

import json
import math
from pathlib import Path

from .plans import MENU, select

HERE = Path(__file__).resolve().parent


def require(ok):
    if not ok:
        raise ValueError("inconsistent online-asym evidence")


def read(name):
    return json.loads((HERE / "evidence" / (name + ".json")).read_text())


def cert(rows):
    pairs = ",\n    ".join(f"({x['main']}, {x['packed']})" for x in rows)
    separate = [
        i for i, x in enumerate(rows) if x["plan"] is not None and MENU[x["plan"]][3]
    ]
    return f"""-- Generated from the linked image ledger by audit.py
import Init
namespace OnlinePrices

def images : List (Nat × Nat) :=
  [ {pairs} ]

def size (x : Nat × Nat) := x.1 + x.2 + 61369

def independent := ({separate} : List Nat).map (fun i => images[i]!)

theorem minimum : 570198 ∈ images.map size ∧
    (images.map size).all (fun n => 570198 ≤ n) = true := by decide

theorem separateMinimum : 570293 ∈ independent.map size ∧
    (independent.map size).all (fun n => 570293 ≤ n) = true := by decide

end OnlinePrices
"""


def audit():
    s = read("screen")
    p = read("prices")
    report = read("report")
    base = json.loads((HERE.parent / "suffix/rebuild.json").read_text())["winner"]
    require(
        (s["events"], s["coded"], s["forecast"])
        == (18022496, 18014432, base["forecast"])
    )
    require(len(s["rows"]) == len(MENU) == 240)
    for x, plan in zip(s["rows"], MENU):
        bank, shift, _, sep, _ = plan
        require(x["plan"] == list(plan) and math.isfinite(x["saved_bits"]))
        require(
            x["state_bytes"]
            == 20 + 4 * (16384 >> shift) * (1 + sep) * [1, 2, 8, 8, 8][bank]
        )
    ids = select(s["rows"])
    require(ids == s["selected"] and ids == [c["plan"] for c in report["checks"]])
    require(report["prefix_events"] == 524288)
    rows = p["rows"]
    require(len(rows) == 22 and rows[0]["sha"] == base["sha"])
    require(report["winner"] == min(rows, key=lambda x: x["total"]) == rows[0])
    for idx, plan in enumerate([None, *ids]):
        a, b = rows[2 * idx : 2 * idx + 2]
        require(a["main"] == b["main"])
        for x, layout in [(a, True), (b, False)]:
            require(x["columns"] is layout and x["plan"] == plan and x["geo"] == 42267)
            require(x["main"] + x["packed"] + 61369 == x["total"])
        require(sum(g["coded"] for g in a["groups"]) == s["coded"])
        ideal = sum(g["ideal_bytes"] for g in a["groups"])
        if plan is None:
            reference = ideal
        else:
            require(
                abs(reference - ideal - s["rows"][plan]["saved_bits"] / 8) < 0.00003
            )
    require(cert(rows) == (HERE / "Prices.lean").read_text())
    learned = min((x for x in rows if x["plan"] in ids[::2]), key=lambda x: x["total"])
    require(learned["sha"] == read("rebuild")["sha"])
    for name, target in [("control", rows[0]), ("native", learned)]:
        if name == "control":
            receipt = json.loads(
                (HERE.parent / "recurrence/evidence/native.json").read_text()
            )
            require(receipt["files"] == 14 and receipt["stderr_bytes"] == 0)
        else:
            receipt = read(name)
            require(receipt["native"])
        require(receipt["exact"] and receipt["status"] == 0)
        require(receipt["sha"] == target["sha"] and receipt["size"] == 3141622)
        require(
            receipt["output"]
            == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"
        )
