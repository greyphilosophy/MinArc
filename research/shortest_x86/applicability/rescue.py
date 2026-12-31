"""Reserve two evaluations for previously deferred recurrence filters."""

from pathlib import Path
import subprocess
from ..recurrence.calibration import experiment as ex
from ..recurrence.calibration import audit
from ..recurrence.runner import verify


def order(seen=()):
    measured = {row["key"] for row in audit.rows(audit.ROOT)}
    estimates = ex.read(audit.ROOT, "carry")["estimates"]

    # Priority only. Neither uncertainty nor previous measurement removes a plan.
    def priority(i):
        mean, radius = ex.summarize(estimates[i])
        return (i in seen or "f" + str(i) in measured, -mean - radius, i)

    return sorted(range(len(estimates)), key=priority)


def run(w, seed, forecast, prior_stdout, corpus):
    t = ex.r.clock()
    w.mkdir()
    ex.lengths_of(forecast)
    (w / "forecast").symlink_to(forecast.resolve())
    subprocess.run(
        [
            "g++",
            "-O3",
            "-ffp-contract=off",
            ex.HERE.parent / "screen.cpp",
            "-o",
            w / "filter",
        ],
        check=True,
    )
    for name in ["filters", "carry"]:
        (w / (name + ".json")).write_bytes((audit.ROOT / (name + ".json")).read_bytes())
    picks = order()[:2]
    ex.price(w, seed, None, w / "new", "extra", extra=picks)
    rows = ex.read(w, "priced_extra")["rows"]
    control = ex.BASE
    check = verify(prior_stdout.read_bytes(), corpus)
    prior = ex.read(audit.ROOT, "native")
    ex.r.check(
        prior["sha"] == control["sha"]
        and prior["exact"]
        and prior["output"] == check["output"]
    )
    if min(row["total"] for row in rows) < control["total"]:
        from ..recurrence.runner import native

        check = native(
            w / "new" / "winner.run", min(rows, key=lambda x: x["total"]), corpus
        )
    ex.write(w, "rescue", dict(picks=picks, rows=rows, verification=check), t)
