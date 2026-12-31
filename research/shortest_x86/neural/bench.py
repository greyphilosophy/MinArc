from ..precision.search import (
    prepare,
    run,
    image,
    edit,
    outer,
    target,
    sha,
    require,
    clock,
    elapsed,
    parse_masks,
    handoff,
    X,
)
from ..context_rank import search as rank
from pathlib import Path
import json, re, sys, subprocess

H = Path(__file__).resolve().parent
R = X.parent / "regime"


def setup(w, cache, events, cal):
    require(
        sha(events.read_bytes())
        == "b08b0d967cb7df31f71ab0140ab5755e7aecd02bda3d1c8ed01ec3a9e7db9e1b",
        "events",
    )
    src = prepare(w)
    a = w / "adaptive_expert.h"
    model = (
        a.read_text()
        .replace(
            "// Reuse the error history",
            "if(fnu>=10)e*=2.f;if(order==0)e*=2.f;\n// Reuse the error history",
        )
        .replace("float step=e;", "float step=e;step*=((15387>>j)&1)?0.5f:1.5f;")
        .replace(
            "rows[j][k]+=step*features[k];",
            "{float a=step;a*=((103617>>k)&1)?0.5f:1.5f;rows[j][k]+=a*features[k];}",
        )
    )
    a.write_text(model)
    emitter = (
        (R / "switching/emit.cpp")
        .read_text()
        .replace("../../dynamics_interval.h", str(X.parent / "dynamics_interval.h"))
        .replace('#include "three.h"', 'int fnu,order;\n#include "adaptive_expert.h"')
        .replace(
            "unsigned p=e.forecast(v);",
            "fnu=v[6]>>8;order=v[6]&255;unsigned p=e.forecast(v);",
        )
    )
    (w / "emit.cpp").write_text(emitter)
    run(w, "g++", "-O3", "-ffp-contract=off", "emit.cpp", "-o", "teacher")
    with (w / "forecast").open("wb") as f:
        subprocess.run(
            ["./teacher", cache / "signals", cache / "levels"],
            cwd=w,
            stdout=f,
            check=True,
        )
    raw, _ = target(cal)
    widths = bytes(
        map(int, re.search(r"widths\[\]=\{([^}]+)", src).group(1).split(","))
    )
    run(w, "g++", "-O3", X / "precision/side.cpp", "-o", "wrap")
    run(w, "./wrap", "8", "0", input=raw + widths + events.read_bytes())
    require((w / "side").stat().st_size == 4573, "side")
    (w / "template").write_text(src)
    (w / "raw").write_bytes(raw)


def package(w, base, digits, code=""):
    main = (w / "main").read_bytes()
    side = (w / "side").read_bytes()
    src = edit((w / "template").read_text(), 0, 0, len(main), len(side))
    if code:
        src = (
            src.replace("class Der{", code + "\nclass Der{")
            .replace("post.forecast(pr)*2", "neuron.predict(post.forecast(pr))*2")
            .replace("post.learn(y);pru();", "neuron.learn(y);post.learn(y);pru();")
        )
    packet = base[24680 : 24680 + 42581] + main + side + base[-18275:]
    inner = image(w, src, packet)
    packed, n, d = outer(w, inner, packet[4800:], parse_masks(digits))
    elf, plan = rank.repack(packed)
    require(handoff(elf) == inner, "inner handoff")
    require(len(elf) == 1004 + 85 + n + len(main) + 4573 + 37781 + 18275 - 4, "price")
    row = dict(total=len(elf), sha=sha(elf), inner=sha(inner), main=len(main), packed=n)
    print(row, flush=True)
    return row, elf, src, packet


def control(w, base, digits):
    run(w, "g++", "-O3", "-I", w, X / "precision/trace.cpp", "-o", "trace")
    run(w, "./trace", "0", "8", input=(w / "forecast").read_bytes())
    row, elf, src, packet = package(w, base, digits)
    require(
        row["inner"]
        == json.loads((R / "distill/links.json").read_text())["build-twice"]["inner"]
        and len(elf) == 571341,
        "control handoff",
    )
    return row, elf, src, packet


def replay(w, src, packet):
    t = clock()
    image(w, src, packet, True)
    out = run(w, "./image")
    require(out == (w / "raw").read_bytes() and sha(out) == rank.TARGET, "Calgary")
    return dict(sha=sha(out), size=len(out), timing=elapsed(t))


def fit(mat):
    import numpy as np

    a = np.loadtxt(mat)
    g, h = a[:, 0], a[:, 1:]
    require(a.shape == (16, 17) and np.array_equal(h, h.T), "curvature")

    def solve(rhs, indices):
        ix = np.array(indices)
        q = np.zeros(16)
        q[ix] = np.linalg.solve(h[np.ix_(ix, ix)] + np.eye(len(ix)) * 4, rhs[ix])
        return q

    teacher = solve(g, range(16))

    # Project teacher logits onto the retained coordinates in the Fisher metric.
    def plan(q):
        z = np.clip(np.rint(256 * q), -127, 127).astype(int)
        x = z / 256
        return dict(
            weights=z.tolist(),
            estimated_bytes=float((g @ x - 0.5 * x @ h @ x) / (8 * np.log(2))),
        )

    out = [dict(name="full", contexts=12, **plan(teacher))]
    for k in (4, 0):
        candidates = list(range(k)) + list(range(12, 16))
        rhs = h @ teacher
        while len(candidates) > max(k, 1):
            choices = []
            for j in candidates:
                ix = [i for i in candidates if i != j]
                err = teacher - solve(rhs, ix)
                choices.append((err @ h @ err, j))
            candidates.remove(min(choices)[1])
        out.append(
            dict(name="pruned" + str(k), contexts=k, **plan(solve(rhs, candidates)))
        )
    return out


def trial(w, base, digits, plan):
    t = clock()
    z = plan["weights"]
    run(w, "./fit", str(plan["contexts"]), input=" ".join(map(str, z)).encode())
    code = (
        "#define CONTEXTS "
        + str(plan["contexts"])
        + "\nstatic const signed char weights[16]={"
        + ",".join(map(str, z))
        + "};\n"
        + (H / "unit.h").read_text()
        + "\n#undef CONTEXTS\n"
    )
    row, elf, s, p = package(w, base, digits, code)
    row.update(plan, timing=elapsed(t))
    return row, elf, s, p


def bench(w, cache, events, cal, b0, masks):
    t = clock()
    w.mkdir()
    base = b0.read_bytes()
    digits = masks.read_bytes()
    require(
        sha(base) == "a42726c6e7a0d44ad273ce086f817af142b54bf52c767cd6371b883fda6d96ee"
        and sha(digits)
        == "775df14b67c2139b7f394f3d8deea09721b94c9d25fe17adcbf2ffb0a9d625f1",
        "baseline",
    )
    for line in (R / "distill/inputs.txt").read_text().splitlines()[:2]:
        digest, path = line.split()
        require(sha((cache / Path(path).name).read_bytes()) == digest, "cache")
    setup(w, cache, events, cal)
    best = control(w, base, digits)
    best[0].update(name="control", timing=elapsed(t))
    rows = [best[0]]
    start = clock()
    run(w, "g++", "-O3", "-ffp-contract=off", "-I", w, H / "fit.cpp", "-o", "fit")
    (w / "matrix").write_bytes(run(w, "./fit", "fit"))
    plans = fit(w / "matrix")
    fit_time = elapsed(start)
    for plan in plans:
        item = trial(w, base, digits, plan)
        rows.append(item[0])
        if item[0]["total"] < best[0]["total"]:
            best = item
        (w / "rows.json").write_text(json.dumps(rows, indent=2))
    row, elf, s, p = best
    (w / "best.run").write_bytes(elf)
    check = replay(w, s, p)
    report = dict(
        rows=rows,
        fit=fit_time,
        selected=row["name"],
        trace=sha((w / "forecast").read_bytes()),
        cached=check,
        total=elapsed(t),
    )
    # Repeat the unpruned candidate, including a fresh build and complete output
    # comparison. Keep this cost outside the optimizer's own timing.
    start = clock()
    run(w, "g++", "-O3", "-ffp-contract=off", "-I", w, H / "fit.cpp", "-o", "fit")
    again, _, s, p = trial(w, base, digits, plans[0])
    require(again["sha"] == rows[1]["sha"], "neural repeatability")
    report["validation"] = dict(
        build=again, check=replay(w, s, p), total=elapsed(start)
    )
    (w / "result.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
