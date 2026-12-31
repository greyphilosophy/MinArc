"""Price the packed prefix separately from the unchanged Calgary tail."""
import json
import shutil
from pathlib import Path
from ..sharing.verify import verify
from .search import HERE, PLANS, setup, shared, synth, check, clock, elapsed, sha256

ROOT = HERE / "compact"
OPTIONS = ("no-expensive-optimizations", "no-move-loop-invariants",
           "no-caller-saves", "no-ipa-modref")
SOURCE = synth(*PLANS[5])
REFERENCE = next(c for c in json.loads((HERE / "report.json").read_text())["full"]
                 if c["index"] == 5)


def prefix(mask):
    check(type(mask) is int and 0 <= mask < 16)
    flags = ",".join(f for i, f in enumerate(OPTIONS) if mask >> i & 1)
    return f'#pragma GCC optimize ("{flags}")\n' if mask else ""


def adjust(row, src):
    return prefix(row["mask"]) + src


def benchmark(w, cache, seed, cal):
    start = clock()
    w.mkdir()
    packet = setup(w, cache, seed, cal)
    report = dict(setup=elapsed(start), images=[])
    t = clock()
    shared.measure(w, cache, SOURCE, shared.N)
    trace = sha256((w / "forecast").read_bytes()).hexdigest()
    check(trace == REFERENCE["trace"])
    shutil.copy(w / "forecast", w / "best-forecast")
    report.update(training=elapsed(t), trace=trace,
                  source=sha256(SOURCE.encode()).hexdigest())
    best = None
    for mask in range(16):
        t = clock()
        elf, row = shared.link(w, packet, True, lambda s: prefix(mask) + s)
        if not mask:
            check(row["sha"] == REFERENCE["images"][1]["sha"])
        row.update(mask=mask, directive=prefix(mask), cost=elapsed(t))
        report["images"].append(row)
        if best is None or row["total"] < best:
            best = row["total"]
            report["winner"] = mask
            (w / "winner.run").write_bytes(elf)
            (w / "winner.run").chmod(0o700)
        print(mask, row["packed"], row["total"], flush=True)
        report["total"] = elapsed(start)
        (w / "report.json").write_text(json.dumps(report, indent=2) + "\n")


def audit(data):
    check(data["source"] == sha256(SOURCE.encode()).hexdigest())
    check(data["trace"] == REFERENCE["trace"])
    rows = data["images"]
    check(rows[0]["sha"] == REFERENCE["images"][1]["sha"])
    for mask, row in zip(range(16), rows, strict=True):
        check(row["mask"] == mask and row["directive"] == prefix(mask))
        check(row["transpose"] is True and row["main"] == 496256)
        check(len(row["sha"]) == len(row["inner"]) == 64)
        check(row["packed"] > 0 and row["total"] == 61683 + 496256 + row["packed"])
    best = min(rows, key=lambda r: r["total"])
    check(best["mask"] == data["winner"])
    return best, data


def certificate(data):
    best, _ = audit(data)
    prices = [r["packed"] for r in data["images"]]
    return f"""import Layout
open Layout
def measured : List Nat := {prices}
theorem measuredMinimum :
    measured.length = 16 ∧ measured[{best['mask']}]? = some {best['packed']} ∧
    price {best['packed']} = {best['total']} ∧
    (∀ p ∈ measured, price {best['packed']} ≤ price p) ∧
    price {best['packed']} + 15 ≤ price 13305 := by native_decide
"""


def main(args):
    if args.mode == "audit":
        data = json.loads((ROOT / "report.json").read_text())
        check(certificate(data) == (ROOT / "Ledger.lean").read_text())
        print(audit(data)[0])
        return
    check(args.directory and args.corpus)
    w, cal = args.directory.resolve(), args.corpus.resolve()
    if args.mode == "bench":
        check(args.cache and args.control)
        return benchmark(w, args.cache.resolve(), args.control.resolve(), cal)
    return verify(w, cal, args.mode == "native", audit=audit, here=ROOT,
                  model_for=lambda *_: SOURCE, adjust=adjust)
