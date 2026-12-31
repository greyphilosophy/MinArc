"""Rebuild the tied calibration image, authenticate it and replay in isolation."""

import json
import sys
from pathlib import Path

from .champions.native import verify_pinned
from .shannon_asym import build, emit_model, inputs, r


def replay(w, control, cache, corpus):
    start = r.clock()
    w.mkdir()
    root = r.X / "shannon_evidence"
    report = json.loads((root / "asymmetric.json").read_text())
    prices = json.loads((root / "asymmetric_prices.json").read_text())["rows"]
    target = next(x for x in prices if x["plan"] == "calibration" and x["columns"])
    trace, _, rising, _ = inputs(cache, [])

    def emit(folder, key):
        return emit_model(folder, trace, rising, report["plans"][key])

    winner = build(w, control, ["calibration"], custom=emit)
    r.check(winner["sha"] == target["sha"] and winner["total"] == target["total"])
    (w / "build.json").write_text(json.dumps(r.elapsed(start), indent=2) + "\n")
    trace = rising = None  # Release the cached input before native replay.
    verify_pinned(
        w / "winner.run", corpus, w / "native.json", target["total"], target["sha"]
    )


if __name__ == "__main__":
    replay(*(Path(p).resolve() for p in sys.argv[1:]))
