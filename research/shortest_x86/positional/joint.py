"""Cross shared projections with bank correction, mask radices and state layouts."""

import json, sys, shutil, hashlib
from pathlib import Path
from .align import variants, compact, handoff
from .search import search, masks
from ..architecture.graph import compile_graph
from ..precision.search import (
    clock,
    elapsed,
    run,
    image,
    outer,
    require,
    sha,
    target,
    X,
)
from ..relational.picture import encode

H = Path(__file__).resolve().parent


def model(src, name):
    if name != "control":
        i = src.index("{float z=features[")
        j = src.index("float z=0;", i)
        block = json.loads((H / "units.json").read_text())[name]
        src = (src[:i] + block + src[j:]).replace(
            "Channels=INPUTS+2;", "Channels=INPUTS+4;"
        )
    return compile_graph(src, (2, 0, 1))


def bench(root, seed, cache, cal, workers=0, simd=False):
    t = clock()
    root.mkdir()
    raw, _ = target(cal)
    for line in (H / "sources.sha256").read_text().splitlines():
        h, n = line.split()
        if n != "scan.cpp":
            require(sha((seed / n).read_bytes()) == h, n)
    for n, h in json.loads((H / "cache.json").read_text()).items():
        with (cache / n).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == h, n)
    base = (seed / "packed.run").read_bytes()
    words = masks(base)
    _, plan, rows = search(base)
    require(
        len(rows) == 2304
        and tuple(plan[:4]) == (256, 1, 185, False)
        and sum(plan[-2:]) == 107,
        "mask",
    )
    if (cache / "picture2").exists():
        (root / "pic").mkdir()
        shutil.copy(cache / "picture2", root / "pic/stream")
    else:
        encode(root / "pic", (cal / "pic").read_bytes(), (2, 20, 1))
    pic = (root / "pic/stream").read_bytes()
    require(
        sha(pic) == "f107bf07e4e043a9c4c5294750236be8952ecf9f201897346314e4b30b7ce377",
        "picture",
    )
    run(root, "g++", "-O3", "-I", seed, X / "precision/trace.cpp", "-o", "trace")
    ledger = dict(
        plan=plan, admitted=sum(r[-1] <= 107 for r in rows), setup=elapsed(t), rows=[]
    )
    if workers:
        from .parallel import prepare

        ledger["precompute"] = []
    packet = (seed / "packet").read_bytes()
    names = ["control", "loop1", "fanout", "scale", "loop0", "loop2"]
    for index, name in enumerate(names):
        if workers and index % workers == 0:
            batch = root / f"batch-{index}"
            ledger["precompute"].append(
                prepare(
                    batch, seed, cache, workers, names[index : index + workers], simd
                )
            )
        start = clock()
        d = root / name
        d.mkdir()
        for n in ["fork.h", "image.ld", "learned.inc"]:
            shutil.copy(seed / n, d / n)
        (d / "adaptive_expert.h").write_text(
            model((seed / "adaptive_expert.h").read_text(), name)
        )
        if workers:
            source = batch / name / "tape"
            tape = source.read_bytes()
            source.unlink()
        else:
            run(
                d,
                "g++",
                "-O3",
                "-ffp-contract=off",
                "-I",
                d,
                X / "architecture/forecast.cpp",
                "-o",
                "forecast",
            )
            tape = run(d, "./forecast", cache / "signals", cache / "levels", "18022496")
        (d / "side").write_bytes(packet[-22848:-18275])
        run(d, root / "trace", "0", "8", input=tape)
        main = (d / "main").read_bytes()
        if name == "control":
            require(
                sha(tape)
                == json.loads((X / "classes/branches.json").read_text())[10]["trace"],
                "trace",
            )
        src = (
            (seed / "reader")
            .read_text()
            .replace("packet+538972", f"packet+{42581+len(main)}")
            .replace("#define PATCH_UNIT 3", "#define PATCH_UNIT 2")
        )
        require(f"packet+{42581+len(main)}" in src, "cursor")
        payload = packet[:42581] + main + packet[-22848:-18275] + pic
        stage = elapsed(start)
        for layout, code, table, _ in variants(src, (seed / "c").read_text()):
            if layout not in ("control", "columns"):
                continue
            stamp = clock()
            (d / "c").write_text(table)
            inner = image(d, code, payload)
            elf, packed, digits = outer(d, inner, payload[4800:], words)
            out = compact(elf, words, digits)
            require(
                handoff(out) == inner
                and len(out) == 1080 + packed + len(payload) - 4804,
                "price",
            )
            row = dict(
                name=name,
                layout=layout,
                main=len(main),
                packed=packed,
                total=len(out),
                sha=sha(out),
                trace=sha(tape),
                forecast=stage if layout == "control" else None,
                link=elapsed(stamp),
            )
            print(name, layout, len(main), packed, len(out), flush=True)
            if not ledger["rows"] or len(out) < min(r["total"] for r in ledger["rows"]):
                (root / "best.run").write_bytes(out)
                (root / "forecast").write_bytes(tape)
                (root / "table").write_text(table)
                winner = d, code, payload
            ledger["rows"].append(row)
            (root / "partial.json").write_text(json.dumps(ledger, indent=2))
    ledger["search"] = elapsed(t)
    d, code, payload = winner
    stamp = clock()
    (d / "c").write_text((root / "table").read_text())
    (d / "forecast").unlink(missing_ok=True)
    shutil.move(root / "forecast", d / "forecast")
    image(d, code, payload, True)
    decoded = run(d, "./image")
    require(decoded == raw, "Calgary")
    ledger.update(
        output=sha(decoded), size=len(decoded), cached=elapsed(stamp), total=elapsed(t)
    )
    (root / "joint.json").write_text(json.dumps(ledger, indent=2) + "\n")


if __name__ == "__main__":
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
