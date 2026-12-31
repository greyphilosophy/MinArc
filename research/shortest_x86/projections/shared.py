"""Compile shared hidden units and rank complete linked programs."""

from .bench import (
    H,
    X,
    plans,
    generate,
    verify_inputs,
    link,
    run,
    require,
    sha,
    replay,
    clock,
    elapsed,
)
from pathlib import Path
import json, sys, shutil


def menu(data):
    trio = plans(data)[-1]
    scores = {}
    for line in data.splitlines():
        a, b, k, j, g, h = map(float, line.split())
        scores[tuple(map(int, (a, b, k, j)))] = g * g / (h + 4)
    order = sorted(scores, key=scores.get, reverse=True)
    yield "control", [trio[1]]
    yield "scale", trio
    yield "fanout", [(*trio[1][:3], j) for j in range(3)]
    for j in range(3):
        yield "loop" + str(j), [p for p in order if p[3] == j][:3]


def header(template, name, plan):
    src = generate(template, plan)
    if name == "control":
        return src
    start = src.index("{float z=features[")
    end = src.index("float z=0;", start)
    projections = [f"features[{a}]+({k*.5}f)*features[{b}]" for a, b, k, j in plan]
    body = "float hidden[]={" + ",".join(projections) + "};\n"
    gates = [
        "z>2?2:z< -2?-2:z",
        "__builtin_fabsf(z)*features[15]",
        "z/(1+__builtin_fabsf(z))",
    ]
    if name.startswith("loop"):
        expr = gates[plan[0][3]]
    else:
        expr = "i==0?(" + gates[0] + "):i==1?(" + gates[1] + "):(" + gates[2] + ")"
    body += (
        "for(int i=0;i<3;i++){float z=hidden[i];features[17+i]=(" + expr + ")*.25f;}\n"
    )
    return src[:start] + body + src[end:]


def bench(root, cache, seed, b0):
    t = clock()
    root.mkdir()
    verify_inputs(cache, seed, b0)
    old = json.loads((H / "result.json").read_text())
    data = (H / "screen.txt").read_bytes()
    require(
        sha(data) == "d16f2ee32a835994dcd51c8728fe999196eb66648d9770ce9fbca4d8636c3196",
        "screen",
    )
    choices = list(menu(data))
    run(root, "g++", "-O3", "-I", seed, X / "precision/trace.cpp", "-o", "trace")
    report = dict(rows=[], setup=elapsed(t))
    for name, plan in choices:
        start = clock()
        w = root / name
        w.mkdir()
        for n in ("side", "raw", "c", "fork.h", "template", "learned.inc", "image.ld"):
            shutil.copy(seed / n, w / n)
        (w / "adaptive_expert.h").write_text(
            header((seed / "adaptive_expert.h").read_text(), name, plan)
        )
        run(w, "g++", "-ffp-contract=off", "-O3", "-I", w, H / "scan.cpp", "-o", "scan")
        run(w, "./scan", cache / "signals", cache / "levels")
        run(w, root / "trace", "0", "8", input=(w / "forecast").read_bytes())
        row = link(w, seed, b0.read_bytes(), plan)
        if name in ("control", "scale"):
            prior = old["rows"][2 if name == "control" else 4]
            require(row["trace"] == prior["trace"], "trace")
            if name == "control":
                require(row["sha"] == prior["sha"], "control")
        row.update(name=name, stage=elapsed(start))
        report["rows"].append(row)
        print(name, row["total"], flush=True)
        (root / "partial.json").write_text(json.dumps(report, indent=2))
    best = min(report["rows"], key=lambda r: r["total"])
    w = root / best["name"]
    shutil.copy(w / "packed.run", root / "best.run")
    report.update(winner=best["name"], search=elapsed(t))
    report["cached"] = replay(
        w, (w / "reader").read_text(), (w / "packet").read_bytes()
    )
    report["total"] = elapsed(t)
    (root / "shared.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
