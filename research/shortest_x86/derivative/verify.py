"""Replay the measured search and bind its winner to the actual ELF."""

from ..sharing.verify import verify as replay
from .search import PLANS, PIN, HERE, check, synth, sha256
from .grouping import pack


def model_for(report, case):
    return synth(*PLANS[case["index"]], report["groups"]["word"])


def verify(w, corpus, native=False):
    return replay(w, corpus, native, audit=audit, here=HERE, model_for=model_for)


def audit(report):
    groups = report["groups"]
    check(pack(groups["grad"]) == groups["word"] == 50283)
    return audit_grid(report, PLANS, model_for, PIN, 571239, 0)


def audit_grid(report, plans, model_for, pin, size, layout):
    rows = report["screen"]
    for i, (row, plan) in enumerate(zip(rows, plans, strict=True)):
        check(row["index"] == i and row["plan"] == list(plan))
        check(0 < row["bits"] < 1e8)
        check(row["sha"] == sha256(model_for(report, row).encode()).hexdigest())
    order = [0] + sorted(range(1, len(rows)), key=lambda i: rows[i]["bits"])
    check(order == report["order"] == [c["index"] for c in report["full"]])
    control = report["full"][0]["images"][layout]
    check(control["sha"] == pin and control["total"] == size)
    costs = []
    for case in report["full"]:
        check([r["transpose"] for r in case["images"]] == [False, True])
        check(case["images"][0]["main"] == case["images"][1]["main"])
        check(len(case["trace"]) == 64)
        for row in case["images"]:
            check(
                row["total"]
                == 1080 + 37781 + 4573 + 18249 + row["packed"] + row["main"]
            )
            check(row["main"] > 0 and row["packed"] > 0 and len(row["sha"]) == 64)
            costs.append((row["total"], [case["index"], row["transpose"]], row, case))
    best = min(costs, key=lambda entry: entry[0])
    check(best[1] == report["winner"])
    return best[2], best[3]


def certificate(report):
    return ledger(report, audit, 571239)


def ledger(report, audit, control):
    best, _ = audit(report)
    pairs = [(r["main"], r["packed"]) for c in report["full"] for r in c["images"]]
    return f"""import Learning
open DerivativeMixer

def measured : List (Nat × Nat) := {pairs}
def price (p : Nat × Nat) := 1080 + 37781 + 4573 + 18249 + p.1 + p.2

theorem minimum : measured.length = {len(pairs)} ∧
    choose (measured.map price) {control} = {best['total']} ∧
    {best['total']} ∈ measured.map price := by decide +kernel
"""
