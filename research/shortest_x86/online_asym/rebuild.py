"""Independently rebuild the best separate reader and check its pinned digest."""

import json
import subprocess
import sys
from pathlib import Path

from ..champions.native import verify_pinned
from .search import HERE, MENU, build, coded_counts, r, reader, typename


def rebuild(w, control, cache, corpus):
    start = r.clock()
    rows = json.loads((HERE / "evidence/prices.json").read_text())["rows"]
    target = min(
        (x for x in rows if x["plan"] is not None and MENU[x["plan"]][3]),
        key=lambda x: x["total"],
    )
    i = target["plan"]
    w.mkdir()
    _, _, _, skip = coded_counts(cache, include_skip=True)
    (w / "skip").write_bytes(bytes(r.N - len(skip)) + skip.tobytes())
    (w / "menu.inc").write_text(f"evaluate<{typename(MENU[i])}>({i},selected);\n")
    subprocess.run(
        ["g++", "-O3", "-std=c++17", "-I", w, HERE / "screen.cpp", "-o", w / "scan"],
        check=True,
    )

    def emit(folder, key):
        src, trie = reader(MENU[key])
        (folder / "backoff.h").write_text(trie)
        with (folder / "forecast").open("wb") as out:
            subprocess.run(
                [w / "scan", cache, w / "skip", str(key)], stdout=out, check=True
            )
        return src

    winner = build(w, control, [i], custom=emit)
    r.check(winner["sha"] == target["sha"])
    (w / "rebuild.json").write_text(
        json.dumps({"sha": winner["sha"], "cost": r.elapsed(start)}, indent=2) + "\n"
    )
    verify_pinned(
        w / "winner.run", corpus, w / "native.json", target["total"], target["sha"]
    )


if __name__ == "__main__":
    rebuild(*(Path(arg).resolve() for arg in sys.argv[1:]))
