"""Reconcile the finite search, byte accounting, native receipt and Lean input."""

import math
from runner import ROOT, RS, json, need, graphs
from pack import CONTROL
from replay import TARGET, FILES


def total_time(cost):
    totals = [0.0, 0.0, 0.0]
    for triple in cost.values():
        if isinstance(triple, dict):
            triple = total_time(triple)
        need(len(triple) == 3, "clock")
        for i, x in enumerate(triple):
            need(math.isfinite(x) and x >= 0, "time")
            totals[i] += x
    return totals


def audit(r, n):
    screen = r["screen"]
    for i, (plan, row) in enumerate(zip(graphs(), screen, strict=True)):
        need(
            row["id"] == i
            and tuple(row["plan"]) == plan
            and type(row["bits"]) is int
            and row["bits"] > 0,
            "grammar",
        )
    ids = [
        min((a for a in screen if a["plan"][0] == m), key=lambda a: a["bits"])["id"]
        for m in range(5)
    ]
    need(r["selected"] == ids, "shortlist")
    rows = r["prices"]
    need(
        [x["name"] for x in rows]
        == [f"{i}/{u}" for i in range(len(screen)) for u in [3, 2]],
        "grid",
    )
    need(rows[0]["sha"] == CONTROL, "control")
    for j, x in enumerate(rows):
        need(
            x["inner"] == x["observed"] and len(bytes.fromhex(x["inner"])) == 32,
            "handoff",
        )
        need(
            x["pic"] == [18275, 18253][j % 2]
            and x["total"] == 1082 + 37781 + 4573 + x["main"] + x["pic"] + x["packed"],
            "price",
        )
        if j % 2:
            need(all(x[k] == rows[j - 1][k] for k in ["main", "trace"]), "pair")
    best = min(rows, key=lambda x: x["total"])
    need(
        best["name"] == r["winner"]
        and n["elf"] == best["sha"]
        and n["size"] == best["total"],
        "winner",
    )
    need(
        n["replay"]["returncode"] == 0
        and n["mode"] == "native"
        and n["exact"] is True
        and n["reference"] == n["output"] == TARGET,
        "replay",
    )
    off = 0
    for f, name, line in zip(
        n["files"], FILES, (RS / "calgary.sha256").read_text().splitlines(), strict=True
    ):
        need(
            [f["sha256"], f["name"]] == line.split()
            and f["name"] == name
            and f["offset"] == off
            and f["size"] > 0,
            "file",
        )
        off += f["size"]
    need(off == n["bytes"] == 3141622, "length")
    need(
        set(r["cost"]["forecast_and_interval"]) == set(map(str, range(len(screen)))),
        "times",
    )
    wall, u, s = total_time(r["cost"])
    shortlist = min(
        (x for x in rows if int(x["name"].split("/")[0]) in ids),
        key=lambda x: x["total"],
    )
    return dict(
        plan=screen[int(best["name"].split("/")[0])]["plan"],
        shortlist=shortlist["name"],
        regret=shortlist["total"] - best["total"],
        winner=r["winner"],
        size=n["size"],
        exact_bytes=off,
        search_cpu_s=round(u + s, 6),
        stage_wall_s=round(wall, 6),
        replay_cpu_s=n["total"]["cpu_s"],
    )


def ledger(r):
    def table(rows):
        return (
            "[\n  "
            + ",\n  ".join("(" + ", ".join(map(str, row)) + ")" for row in rows)
            + "]"
        )

    screen = r["screen"]
    items = [(x["plan"][0], x["id"], x["bits"]) for x in screen]

    def entry(x):
        return (*x["name"].split("/"), "price {main} {pic} {packed}".format(**x))

    win = next(x for x in r["prices"] if x["name"] == r["winner"])
    return f"""import Architecture
open Architecture
namespace Ledger

theorem enumerated : {table(x['plan'] for x in screen)} = space := by decide

abbrev Row := Nat × Nat × Nat
def scores : List Row := {table(items)}
def selected : List Row := {table(items[i] for i in r['selected'])}
theorem indexed : scores.map (fun x => (x.1,x.2.1)) =
    space.zipIdx.map (fun x => (x.1.1,x.2)) := by decide
theorem screen : selected.map Prod.fst = List.range 5 ∧
    selected.all (fun a => scores.contains a && scores.all (fun b =>
      decide (a.1 ≠ b.1 ∨ a.2.2 ≤ b.2.2))) = true := by decide

def grid : List Row := {table(map(entry,r['prices']))}
theorem coverage : grid.map (fun x => (x.1,x.2.1)) =
    scores.flatMap (fun x => [(x.2.1,3),(x.2.1,2)]) := by decide

theorem bounded : ({win['name'].replace('/',',')},{win['total']}) ∈ grid ∧
    grid.all (fun x => decide ({win['total']} ≤ x.2.2)) = true := by decide
end Ledger
"""


def check_published():
    report = json.loads((ROOT / "report.json").read_text())
    receipt = json.loads((ROOT / "native.json").read_text())
    need(ledger(report) == (ROOT / "Ledger.lean").read_text(), "stale proof input")
    return audit(report, receipt)
