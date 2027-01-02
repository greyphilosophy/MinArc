"""Opt-in dense recurrence benchmark. Private inputs stay outside the checkout."""

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from ...suffix.screen import signals, compile_model
from ...tier_sharing.direct import digest
from ...word_retention.models import once
from .. import twelve, wide

HERE = Path(__file__).resolve().parent
GRID = {
    f"w{w}_{s}": (w, s) for w in (32, 64, 128, 256) for s in ("fixed", "progressive")
}
N = 18022496
BASE = 62547020749018
UNIT = 1 << 27
FIELDS = (
    "charge",
    "gain",
    "harm",
    "shared",
    "severe",
    "wins",
    "rescued",
    "main",
    "replay",
)


def render(name):
    s, t = twelve.control("single_keep")
    if name == "single_keep":
        return s, t
    width, mode = GRID[name]
    s = once(s, "#define WIDTH 64", f"#define WIDTH {width}")
    block = (
        (HERE / "cell.inc")
        .read_text()
        .replace("DENSE_MODE", "1")
        .replace("GATE_MODE", "1")
        .replace("ADAPT_MODE", str(int(mode == "progressive")))
    )
    a = s.index("    for(int i=0;i<WIDTH;i++){", s.index("if(fnu<10)observeWord(c);"))
    b = s.index("\n}", a)
    s = s[:a] + "    transition(c);" + s[b:]
    return once(s, "void observe(U y){", block + "\nvoid observe(U y){"), t


def emit(root, trace, names):
    signals(trace)
    root.mkdir(mode=0o700)
    for name in names:
        start = time.monotonic()
        w = root / name
        w.mkdir()
        compile_model(w, name, render)
        path = w / "raw.forecast"
        with path.open("xb") as out:
            subprocess.run([w / "probe", trace, str(N)], stdout=out, check=True)
        if path.stat().st_size != 4 * N:
            raise ValueError("incomplete forecast")
        print(name, digest(path), time.monotonic() - start, flush=True)


def measure(root, cache, paths):
    ref = json.loads((twelve.o.HERE / "twelve.json").read_text())
    if twelve.validate(cache) != {x["name"]: x["sha256"] for x in ref}:
        raise ValueError("unexpected cached forecasts")
    old = [cache / (n + ".forecast") for n in twelve.SIZES]
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        w = Path(tmp)
        twelve.o.reader_inputs(w)
        subprocess.run(
            [
                "g++",
                "-O3",
                "-ffp-contract=off",
                "-I",
                w,
                "-I",
                HERE.parents[1],
                HERE / "measure.cpp",
                "-o",
                w / "measure",
            ],
            check=True,
        )
        with old[0].open("rb") as f:
            lines = subprocess.check_output(
                [w / "measure", *old[1:], *paths], cwd=w, stdin=f, text=True
            ).splitlines()
    rows = {}
    for name, line in zip(["oracle12", *GRID, "combined"], lines, strict=True):
        values = list(map(int, line.split()))
        r = dict(zip(FIELDS, values[:9], strict=True))
        if len(values) != 21 or sum(values[9:]) != r["gain"]:
            raise ValueError("invalid file ledger")
        if r["charge"] + r["gain"] != BASE + r["harm"]:
            raise ValueError("invalid gain ledger")
        r["floor"] = (BASE - r["gain"] + UNIT - 1) // UNIT
        rows[name] = r
    if rows["oracle12"]["main"] != 466012:
        raise ValueError("oracle mismatch")
    return rows


def replay(root, cache, sources):
    paths = []
    for n in GRID:
        matches = [
            s / n / "raw.forecast"
            for s in sources
            if (s / n / "raw.forecast").is_file()
        ]
        if len(matches) != 1 or matches[0].stat().st_size != 4 * N:
            raise ValueError(f"need exactly one complete {n} forecast")
        paths.append(matches[0])
    root.mkdir(mode=0o700)
    rows = measure(root, cache, paths)
    for n, path in zip(GRID, paths, strict=True):
        pair = wide.pair(root, path)
        if rows[n]["main"] != pair["raw"]["main"]:
            raise ValueError(f"inconsistent main length for {n}")
        for k in ("raw", "long20"):
            rows[n][k] = pair[k]["forecast"]
        rows[n]["filtered"] = pair["long20"]["main"]
    (root / "replay.json").write_text(json.dumps(rows, indent=2) + "\n")
    return rows


def main():
    if sys.byteorder != "little" or not __debug__:
        raise RuntimeError("use little-endian Python with checks enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    gen = modes.add_parser("emit")
    gen.add_argument("output", type=Path)
    gen.add_argument("signals", type=Path)
    gen.add_argument("names", nargs="+", choices=list(GRID))
    rep = modes.add_parser("replay")
    rep.add_argument("output", type=Path)
    rep.add_argument("cache", type=Path)
    rep.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    if args.action == "emit":
        emit(args.output.resolve(), args.signals.resolve(), args.names)
    else:
        replay(
            args.output.resolve(),
            args.cache.resolve(),
            [s.resolve() for s in args.sources],
        )


if __name__ == "__main__":
    main()
