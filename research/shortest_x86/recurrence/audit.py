"""Validate the measured price table, selector, coverage and pinned replay."""

import json
import math
from .search import HERE, BASE, choose, plans, r
from ..suffix.screen import PIN


def cpu(report):
    cost = report["cost"]
    keys = (
        ("parent", "child_user", "child_system")
        if "parent" in cost
        else ("user", "system")
    )
    r.check(all(math.isfinite(cost[k]) and cost[k] >= 0 for k in (*keys, "wall")))
    return sum(cost[k] for k in keys)


def certificate(rows):
    pairs = [(x["main"], x["packed"]) for x in rows]
    size = rows[choose(rows)]["total"]
    return f"""import Init

namespace RecurrencePrices

def pairs : List (Nat × Nat) := {pairs}

def price (x : Nat × Nat) := x.1 + x.2 + (42267 - 4800) + 4573 + (18253 - 4) + 1080

theorem measured : pairs.length = {len(rows)} ∧ {size} ∈ pairs.map price ∧
    pairs.all (fun p => decide ({size} ≤ price p)) = true := by decide

theorem lower (p : Nat × Nat) (hp : p ∈ pairs) : {size} ≤ price p :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2 p hp)

end RecurrencePrices
"""


def verify(root=HERE / "evidence"):
    stages = (
        "setup",
        "filters/screen",
        "filters/prices",
        "routes/routing",
        "routes/prices",
        "differential",
        "native",
    )
    data = {key: json.loads((root / (key + ".json")).read_text()) for key in stages}
    setup, screen, first, routing, second, diff, native = data.values()
    r.check(setup["signals"] == PIN and setup["forecast"] == BASE["forecast"])
    words = screen["learned"]
    r.check(len(words) == 2 and all(len(w) == 8 and set(w) <= {0, 1} for w in words))
    menu = list(plans(words))
    for stage, n, keep in zip(screen["rounds"], [524288, r.N], [24, 3], strict=True):
        ranked = stage["ranked"]
        r.check(stage["n"] == n and ranked == sorted(ranked, reverse=True))
        r.check(all(math.isfinite(s) for s, _ in ranked))
        r.check(sorted(tuple(p) for _, p in ranked) == sorted(map(tuple, menu)))
        menu = [p for _, p in ranked[:keep]]
    r.check(diff["n"] == 524288 and [x["plan"] for x in diff["rows"]] == menu)
    r.check(all(len(bytes.fromhex(x["sha"])) == 32 for x in diff["rows"]))
    scores = routing["rows"]
    r.check(
        [(x["word"], x["kind"]) for x in scores]
        == [([], "base")]
        + [
            (word, k)
            for word in words
            for k in ("split", "fold", "joint", "wide", "history")
        ]
    )
    r.check(all(math.isfinite(x["bits"]) for x in scores))
    routes = sorted(scores[1:], key=lambda x: x["bits"])[:2]
    for table, choices in [(first, [None, *menu]), (second, routes)]:
        r.check(
            [(x["plan"], x["columns"]) for x in table["rows"]]
            == [(plan, c) for plan in choices for c in (True, False)]
        )
        for a, b in zip(table["rows"][::2], table["rows"][1::2], strict=True):
            r.check(
                a["main"] == b["main"]
                and sum(g["coded"] for g in a["groups"]) == r.N - 8064
            )
    rows = first["rows"] + second["rows"]
    for x in rows:
        r.check(x["geo"] == 42267 and x["total"] == x["main"] + x["packed"] + 61369)
        r.check(len(bytes.fromhex(x["sha"])) == 32)
    r.check(rows[0]["sha"] == BASE["sha"] and rows[0]["total"] == BASE["total"])
    winner = rows[choose(rows)]
    r.check(
        native["sha"] == winner["sha"]
        and native["status"] == native["stderr_bytes"] == 0
    )
    r.check(
        native["exact"] is True
        and native["files"] == 14
        and native["size"] == 3141622
        and native["output"]
        == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"
    )
    r.check((HERE / "Prices.lean").read_text() == certificate(rows))
    return dict(
        total=winner["total"],
        sha=winner["sha"],
        count=len(rows),
        cpu=sum(cpu(x) for x in data.values())
        + (cpu({"cost": native["comparison"]}) if "comparison" in native else 0),
    )
