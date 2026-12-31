"""Run the entire screen in a fresh directory. Keep the seed in the portfolio."""

from prepare import prepare
from project import project
from adjoint import adjoint
from solve import plans, trial
from measure import P, sys, json, os, ROOT, run
from check import check
import shutil


def screen(seed, corpus, cache):
    prepare(seed, corpus, cache)
    project()
    adjoint()
    for name in ("control", "transfer"):
        for f in ("raw15", "trace"):
            (P(name) / f).unlink()
    variants = list(plans())
    P("plans.json").write_text(json.dumps(variants, indent=2))
    for p in variants:
        trial(p)
    from record import collect, certificate

    evidence = collect()
    P("evidence.json").write_text(json.dumps(evidence, indent=2))
    P("Ledger.lean").write_text(certificate(evidence))
    shutil.copy(ROOT / "Curvature.lean", ".")
    os.environ["LEAN_PATH"] = str(P.cwd())
    for name in ("Curvature", "Ledger"):
        run(
            name,
            [
                "lean",
                "-j1",
                "-DwarningAsError=true",
                "-o",
                name + ".olean",
                name + ".lean",
            ],
        )
    print("Selected", evidence["winner"], flush=True)
    if "--native" in sys.argv[4:]:
        check(evidence["winner"], True)


if __name__ == "__main__":
    screen(*sys.argv[1:4])
