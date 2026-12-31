"""Check every block price, bounded selection and evidence linkage offline."""

import json
from pathlib import Path
from .policy import PLANS, certificate, choose, schedule, learn
from .rescue import order
from ..recurrence.calibration import audit as previous

HERE = Path(__file__).resolve().parent


def check(x):
    if not x:
        raise ValueError("applicability ledger mismatch")


def read(name):
    return json.loads((HERE / (name + ".json")).read_text())


def validate(row, mem, full, budget=2):
    parts = []
    blocks = row["blocks"]
    old = row["baseline"]["output_bytes"]
    floor = row["reader"] + 4 + 2 * ((row["length"] + 32767) // 32768)
    check(bool(blocks) == (row["length"] > 0 and floor < old))
    if blocks:
        check(len(blocks) == (row["length"] + 32767) // 32768)
    for block in blocks:
        key = block["key"]
        expected, slots = schedule(mem, key, budget)
        check(slots == block["explore"])
        if full:
            expected += sorted(set(range(len(PLANS))) - set(expected))
        order = block.get("order", list(range(len(PLANS))))
        costs = dict(zip(order, block["prices"], strict=True))
        check(set(costs) == set(expected) and len(order) == len(expected))
        check(all(type(x) is int and x > 0 for x in costs.values()))
        check(min(expected, key=costs.get) == block["winner"])
        parts.append(min(costs.values()))
        learn(mem, key, costs)
    offers = row["offers"]
    check(offers[0]["total"] == old and offers[0]["name"] == "legacy")
    check(len(offers) == (3 if blocks else 1))
    if blocks:
        check(row["reset"] == certificate(old, row["reader"], parts))
        for offer in offers[1:]:
            c = row[offer["name"]]
            check(
                c["fixed"] == floor
                and c["available"] - floor == old - offer["total"] == c["margin"]
            )
            check(c["applies"] == (c["margin"] > 0))
    best = min(offers, key=lambda o: o["total"])
    check((best["total"], best["name"]) == (row["total"], row["selected"]))


def proof(general, special):
    return (
        """import Init
namespace ApplicablePrices
"""
        + "".join(f"""
def {key} : List Nat := {xs}
theorem {key}Minimum : {min(xs)} ∈ {key} ∧
    {key}.all (fun n => decide ({min(xs)} ≤ n)) = true := by decide
""" for key, xs in [("general", general), ("specialist", special)])
        + "end ApplicablePrices\n"
    )


def verify():
    import copy

    report = read("results")
    cases = report["results"]
    mem = {}
    for line in (HERE.parents[1] / "calgary.sha256").read_text().splitlines():
        sha, name = line.split()
        check(cases[name]["target"] == sha)
        validate(cases[name], mem, True)
    native = previous.read(previous.ROOT, "native")
    general = []
    for name, history in [("cold", {}), ("warm", copy.deepcopy(mem)), ("all", {})]:
        row = cases[name]
        check(row["target"] == native["output"] and row["length"] == 3141622)
        validate(row, history, name == "all")
        general.extend(x["total"] for x in row["offers"])
    for name in ["walk", "noise", "constant"]:
        validate(cases[name], mem, False)
    transfer = read("transfer")
    mem = {}
    for i, row in enumerate(transfer["rows"]):
        validate(row, mem, i == 0, 0)
        check(row["blocks"][0]["winner"] == PLANS.index((1, 1)))
    rescue = read("rescue")
    picks = order()[:2]
    check(picks == rescue["picks"])
    check(
        [(x["key"], x["columns"]) for x in rescue["rows"]]
        == [("f" + str(i), col) for i in picks for col in (True, False)]
    )
    check(
        rescue["verification"]["output"] == native["output"]
        and rescue["verification"]["exact"]
    )
    previous.verify()
    special = [x["total"] for x in previous.rows(previous.ROOT)]
    for x in rescue["rows"]:
        check(x["total"] == 61369 + x["main"] + x["packed"])
        special.append(x["total"])
    check((HERE / "Prices.lean").read_text() == proof(general, special))
    cost = rescue["cost"]
    return dict(
        general=min(general),
        specialist=min(special),
        cpu=report["cost"]["cpu_s"]
        + transfer["cost"]["cpu_s"]
        + sum(cost[k] for k in ["parent", "child_user", "child_system"]),
    )
