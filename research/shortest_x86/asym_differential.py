"""Check the generated Expert against the fast map on a pinned causal prefix."""

import json
import resource
import subprocess
import sys
from pathlib import Path

import numpy as np

from .shannon_asym import BASE, emit_model, histograms, r
from .suffix.screen import signals


def verify(work, oracle, cache, inputs):
    start = r.clock()
    work.mkdir()
    signals(inputs)
    n = 524288
    r.check(r.sha256(cache.read_bytes()).hexdigest() == BASE["forecast"])
    trace = np.memmap(
        cache, dtype=[("p", "<u2"), ("file", "u1"), ("y", "u1")], mode="r", shape=(n,)
    )
    _, rising = histograms(trace, np.zeros(0, dtype=bool))
    src = (r.X / "suffix/probe.cpp").read_text()
    r.check(src.count("if(n==18022496)") == 1 and src.count("if(n<18022496)") == 1)
    (work / "compare.cpp").write_text(
        src.replace("if(n==18022496)", "if(true)").replace(
            "if(n<18022496)", "if(false)"
        )
    )
    plans = json.loads(oracle.read_text())["plans"]
    rows = []
    for name in [*plans, "multiply", "subtract"]:
        form = name if name not in plans else "branch"
        plan = plans.get(name, plans["calibration"])
        reader = emit_model(work, trace, rising, plan, form)
        (work / "adaptive_expert.h").write_text(reader)
        subprocess.run(
            [
                "g++",
                "-O3",
                "-ffp-contract=off",
                work / "compare.cpp",
                "-o",
                work / "probe",
            ],
            check=True,
        )
        actual = subprocess.check_output([work / "probe", inputs, str(n)])
        r.check(len(actual) == 4 * n and actual == (work / "forecast").read_bytes())
        rows.append({"name": name, "sha": r.sha256(actual).hexdigest()})
        print(name, flush=True)
    receipt = {
        "n": n,
        "rows": rows,
        "cost": r.elapsed(start),
        "peak_kib": resource.getrusage(-1).ru_maxrss,
    }
    (work / "verified.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    verify(*(Path(x).resolve() for x in sys.argv[1:]))
