"""Rebuild the two layouts of the certified winning plan from the raw cache."""

import json
import shutil
import sys
from pathlib import Path

from .run import HERE, N, check, generate, link, measure, setup, sha256
from .verify import audit, verify


def rebuild(work, cache, control, corpus):
    work.mkdir()
    report = json.loads((HERE / "report.json").read_text())
    best, case = audit(report)
    packet, _ = setup(work, cache, control, corpus)
    model = generate(*report["rows"][case["index"]]["plan"][1:])
    measure(work, cache, model, N)
    forecast = work / "forecast"
    check(sha256(forecast.read_bytes()).hexdigest() == case["trace"])
    for row in case["images"]:
        blob, meta = link(work, packet, row["transpose"])
        check(all(row[key] == value for key, value in meta.items()))
        if row["sha"] == best["sha"]:
            (work / "winner.run").write_bytes(blob)
            (work / "winner.run").chmod(0o700)
    forecast.rename(work / "best-forecast")
    shutil.copy(HERE / "report.json", work / "report.json")
    verify(work, corpus)


if __name__ == "__main__":
    rebuild(*(Path(arg).resolve() for arg in sys.argv[1:]))
