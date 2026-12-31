"""Reuse the existing hidden correction bank for learned phase partitions."""

import json
import subprocess
from .search import BASE, HERE, generate, minimize, r


def source(word, kind):
    src, trie = generate(BASE["name"])
    if kind == "base":
        return src, trie
    cycle = minimize(word)
    bits = sum(x << i for i, x in enumerate(cycle))
    lane = f"(({bits}u>>((position++)&{len(cycle)-1}))&1u)"
    index = {
        "split": f"((fails&3)*2+{lane})",
        "fold": f"((fails&7)^({lane}<<2))",
        "joint": f"((hist&3)*4+(fails&1)*2+{lane})",
        "wide": f"((fails&7)*2+{lane})",
        "history": f"((hist&7)*2+{lane})",
    }[kind]
    r.check(src.count("correction[fails&7]") == 1 and src.count("U fails=0") == 1)
    src = src.replace("U fails=0", "U position=0; U fails=0")
    if kind in ("joint", "wide", "history"):
        r.check(src.count("correction[8][16]") == 1)
        src = src.replace("correction[8][16]", "correction[16][16]")
    return src.replace("correction[fails&7]", "correction[" + index + "]"), trie


def probe(w, signals, word, kind, n):
    src, trie = source(word, kind)
    (w / "backoff.h").write_text(trie)
    (w / "adaptive_expert.h").write_text(src)
    subprocess.run(
        [
            "g++",
            "-O3",
            "-ffp-contract=off",
            "-I",
            w,
            HERE.parent / "suffix/probe.cpp",
            "-o",
            w / "probe",
        ],
        check=True,
    )
    if n == r.N:
        with (w / "forecast").open("wb") as f:
            subprocess.run([w / "probe", signals, str(n)], stdout=f, check=True)
        return src
    return float(subprocess.check_output([w / "probe", signals, str(n)]).split()[0])


def rank(w, signals, learned):
    t = r.clock()
    rows = []
    for word, kind in [([], "base")] + [
        (word, k)
        for word in learned
        for k in ("split", "fold", "joint", "wide", "history")
    ]:
        loss = probe(w, signals, word, kind, 524288)
        rows.append(dict(word=word, kind=kind, bits=loss))
        print(kind, loss, flush=True)
        (w / "routing.json").write_text(
            json.dumps(dict(rows=rows, cost=r.elapsed(t)), indent=2) + "\n"
        )
    return sorted(rows[1:], key=lambda x: x["bits"])[:2]
