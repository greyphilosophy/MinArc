"""Run inside a fresh copy of this directory with the external caches staged."""

from pathlib import Path
import sys, json
from meter import run
from optimizer import digest, require, collect, select

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    evidence = json.loads(Path("receipt.json").read_text())
    for name in ("base.cpp", "tape", "wrap"):
        require(digest(Path(name).read_bytes()) == evidence["hashes"][name])
    run([sys.executable, "accuracy.py"])
    for name in ("probe", "scores", "code", "joint", "emit"):
        run(
            ["g++", "-O3", "-std=c++17", "-ffp-contract=off", name + ".cpp", "-o", name]
        )
    run(["./probe"])
    require(digest(Path("omit").read_bytes()) == evidence["hashes"]["omit"])
    with open("scores.txt", "wb") as f:
        run(["./scores"], stdout=f)
    for name in ("screen", "pure", "project"):
        run([sys.executable, name + ".py"])
    require(Path("actions").read_bytes().hex() == evidence["actions"])
    run(["./code"])
    run(["./joint"])
    with open("recheck", "wb") as f:
        run(["./emit", "signals", "levels"], stdout=f)
    require(digest(Path("recheck").read_bytes()) == evidence["hashes"]["tape"])
    run([sys.executable, "builds.py"])
    rows = collect(Path("."))
    require(rows == evidence["rows"])
    print(select(rows))
