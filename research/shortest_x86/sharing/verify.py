"""Recheck the measured frontier and verify the winning Calgary executable."""

import json
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .run import (
    HERE,
    X,
    check,
    sha256,
    proposals,
    select,
    generate,
    handoff,
    clock,
    elapsed,
    image,
    reader_inputs,
    decoder,
)


def audit(report):
    rows = report["rows"]
    check(len(rows) == 26 and all(0 < row["score"] < 1e8 for row in rows))
    order = rows[-1]["plan"][1]
    for row, plan in zip(rows, proposals(order), strict=True):
        check(row["plan"] == list(plan))
        check(row["source"] == sha256(generate(*plan[1:]).encode()).hexdigest())
    check(
        report["selected"] == select(rows) == [case["index"] for case in report["full"]]
    )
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
            costs.append((row["total"], [case["index"], row["transpose"]], row, case))
    best = min(costs, key=lambda entry: entry[0])
    check(best[1] == report["winner"])
    return best[2], best[3]


def certificate(report):
    best, _ = audit(report)
    pairs = [(r["main"], r["packed"]) for c in report["full"] for r in c["images"]]
    return f"""import Shared
open SharedCorrection

def measured : List (Nat × Nat) := {pairs}
def price (p : Nat × Nat) := 1080 + 37781 + 4573 + 18249 + p.1 + p.2

theorem minimum : measured.length = {len(pairs)} ∧
    best (measured.map price) 571259 = {best['total']} ∧
    {best['total']} ∈ measured.map price := by decide +kernel
"""


def selected_model(report, case):
    return generate(*report["rows"][case["index"]]["plan"][1:])


def verify(w, corpus, native=False, *, audit=audit, here=HERE, model_for=selected_model, compile_flags=None):
    started = clock()
    sys.path.insert(0, str(X / "classes"))
    from verify_native import corpus as reference

    target = reference(corpus)
    report = json.loads((w / "report.json").read_text())
    best, case = audit(report)
    path = w / "winner.run"
    blob = path.read_bytes()
    check(sha256(blob).hexdigest() == best["sha"] and len(blob) == best["total"])
    # Pin replay to the reviewed checkpoint when using saved outputs.
    trusted = json.loads((here / "report.json").read_text())
    check(best["sha"] == audit(trusted)[0]["sha"])
    if native:
        before = resource.getrusage(-1)
        t = time.monotonic()
        proc = subprocess.run(
            [path.resolve()], capture_output=True, env={}, stdin=subprocess.DEVNULL
        )
        usage = resource.getrusage(-1)
        out = proc.stdout
        extra = dict(
            status=proc.returncode,
            stderr=len(proc.stderr),
            wall=time.monotonic() - t,
            user=usage.ru_utime - before.ru_utime,
            system=usage.ru_stime - before.ru_stime,
            peak_KiB=usage.ru_maxrss,
        )
        ok = proc.returncode == 0 and not proc.stderr
    else:
        inner = handoff(blob)
        check(sha256(inner).hexdigest() == best["inner"])
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            reader_inputs(root)
            shutil.copy(w / "best-forecast", root / "forecast")
            check(sha256((root / "forecast").read_bytes()).hexdigest() == case["trace"])
            model = model_for(report, case)
            (root / "adaptive_expert.h").write_text(model)
            src = decoder(root, best["main"], best["transpose"])
            flags = compile_flags(best) if compile_flags else ()
            packet = inner[-(42581 + best["main"] + 4573 + 18253) :]
            check(image(root, src, packet, extra_flags=flags) == inner)
            image(root, src, packet, True, extra_flags=flags)
            out = subprocess.check_output([root / "image"], cwd=root)
        extra = dict(trace=case["trace"], inner=best["inner"])
        ok = True
    receipt = dict(
        image=best["sha"],
        native=native,
        exact=ok and out == target,
        length=len(out),
        output=sha256(out).hexdigest(),
        cost=elapsed(started),
        **extra,
    )
    (w / ("native.json" if native else "cached.json")).write_text(
        json.dumps(receipt, indent=2) + "\n"
    )
    print(receipt, flush=True)
    check(receipt["exact"])
