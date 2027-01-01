from ..derivative.verify import audit_grid, ledger, replay
from .search import HERE, PLANS, PIN, synth


def model_for(report, case):
    return synth(*PLANS[case["index"]])


def audit(report):
    return audit_grid(report, PLANS, model_for, PIN, 571230, 1)


def certificate(report):
    proof = ledger(report, audit, 571230)
    best = min(r["total"] for c in report["full"][1:] for r in c["images"])
    return proof + f"""
theorem sevenMinimum :
    let prices := (measured.drop 2).map price
    prices.length = 12 ∧ {best} ∈ prices ∧
    (∀ n ∈ prices, {best} ≤ n) := by decide +kernel
"""


def verify(w, corpus, native=False):
    return replay(w, corpus, native, audit=audit, here=HERE, model_for=model_for)
