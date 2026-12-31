import time, resource, subprocess as sp, json, sys, os, hashlib
from pathlib import Path as P

ROOT = P(__file__).resolve().parent
SEED = ROOT / "seed"
RS = ROOT.parent / "rate_synthesis"


def digest(p):
    return hashlib.sha256(P(p).read_bytes()).hexdigest()


def run(label, args, cwd=".", stdin=None, stdout=None):
    t = time.monotonic()
    u = resource.getrusage(-1)
    p = sp.run(args, cwd=cwd, stdin=stdin, stdout=stdout)
    v = resource.getrusage(-1)
    with open("costs.jsonl", "a") as f:
        print(
            json.dumps(
                dict(
                    stage=label,
                    wall=time.monotonic() - t,
                    user=v.ru_utime - u.ru_utime,
                    system=v.ru_stime - u.ru_stime,
                    peak_to_date=v.ru_maxrss,
                    status=p.returncode,
                )
            ),
            file=f,
        )
    p.check_returncode()


def forecast(d):
    d = P(d)
    defs = "INPUTS=16 LAYERS=16 RATE=13 BANKS=7 PPM_DEPTH=12 PPM_ESCAPE=1 PPM_UPDATE=1 CACHED_PPM POLICY=0"
    run(
        str(d) + ".compile",
        [
            "g++",
            "-O3",
            "-march=native",
            "-ffp-contract=off",
            "-I",
            d,
            *["-D" + i for i in defs.split()],
            RS / "forecast.cpp",
            "-o",
            d / "forecast",
        ],
    )
    with open("cache/signals", "rb") as f, open(d / "raw15", "wb") as o:
        run(str(d) + ".forecast", [d / "forecast", "cache/levels"], stdin=f, stdout=o)


if __name__ == "__main__":
    forecast(sys.argv[1])
