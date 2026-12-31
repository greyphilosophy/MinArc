"""Bounded correction synthesis for the plan-10 Calgary checkpoint."""

import hashlib
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from ..architecture.graph import compile_graph, hidden_sources
from ..classes.transform_classes import handoff
from ..positional.align import compact, variants
from ..positional.bench import clock, elapsed
from ..positional.search import check, sha256
from ..precision.search import image, outer, parse_masks

HERE = Path(__file__).resolve().parent
X = HERE.parent
CONTROL = "369d7d0e55f46a625263dc86ee96acfc5370ddbd4b0822c4dfcf30586a5209c1"
TEMPLATE, EXPERT = hidden_sources(X / "curvature/seed")
BASE = compile_graph(EXPERT, (2, 0, 1))
N = 18022496


def reader_inputs(w):
    """Regenerate the exact positional reader from the in-tree curvature seed."""
    seed = X / "curvature/seed"
    src = TEMPLATE.replace("packet+539338", "packet+538972")
    (w / "reader").write_text(src)
    (w / "fork.h").write_text(
        src[src.index("static inline unsigned word") : src.index("class Der{")]
    )
    for name in ("c", "learned.inc", "image.ld"):
        shutil.copy(seed / name, w / name)
    for line in (X / "positional/sources.sha256").read_text().splitlines():
        expected, name = line.split()
        if name in ("c", "learned.inc", "image.ld", "reader", "fork.h"):
            check(sha256((w / name).read_bytes()).hexdigest() == expected)


def setup(w, cache, control, corpus):
    sys.path.insert(0, str(X / "classes"))
    from branch_search import CACHE, ir

    check(
        sha256(BASE.encode()).hexdigest()
        == "b2e51d056376568dc744c4dfd8fd95c987fd937238526d9371e6929a7fd4d5fb"
    )
    for name, expected in CACHE.items():
        with (cache / name).open("rb") as f:
            check(hashlib.file_digest(f, "sha256").hexdigest() == expected)
    reader_inputs(w)
    blob = control.read_bytes()
    check(sha256(blob).hexdigest() == CONTROL)
    inner = handoff(blob)
    target = ir.corpus(corpus)
    check(sha256(target).hexdigest() == ir.TARGET)
    packet = inner[-(42581 + 496335 + 4573 + 18253) :]
    (w / "side").write_bytes(packet[-22826:-18253])
    subprocess.run(
        ["g++", "-O3", "-I", w, X / "precision/trace.cpp", "-o", w / "trace"],
        check=True,
    )
    return packet, target


def measure(w, cache, model, n, builds=None, *, conditional=False):
    (w / "adaptive_expert.h").write_text(model)
    # One private benchmark directory and fixed translation unit/toolchain
    # per invocation. Never look up executables in previous work directories.
    if builds is None:
        builds = {}
    if model not in builds:
        binary = w / f"measure-{len(builds)}"
        subprocess.run(["g++", "-O3", "-ffp-contract=off", "-I", w,
                        HERE / "measure.cpp", "-o", binary], check=True)
        builds[model] = binary
    cmd = [builds[model], cache / "signals", cache / "levels", str(n)]
    if conditional:
        check(n != N)
        cmd.append("by-misses")
    if n != N:
        scores = list(map(float, subprocess.check_output(cmd).split()))
        return scores[0], [scores[1 + j :: 16] for j in range(16)]
    with (w / "forecast").open("wb") as f:
        subprocess.run(cmd, stdout=f, check=True)
    with (w / "forecast").open("rb") as f:
        subprocess.run(
            [w / "trace", "0", "8"], cwd=w, stdin=f, stdout=subprocess.PIPE, check=True
        )


def decoder(w, length, transpose):
    src = (w / "reader").read_text().replace("PATCH_UNIT 3", "PATCH_UNIT 2")
    src = src.replace("packet+538972", "packet+" + str(42581 + length))
    table = (X / "curvature/seed/c").read_text()
    if transpose:
        _, src, table, _ = next(v for v in variants(src, table) if v[0] == "columns")
    (w / "c").write_text(table)
    return src


def link(w, packet, transpose, adjust=None, limit=None, *, extra_flags=()):
    main = (w / "main").read_bytes()
    payload = packet[:42581] + main + packet[-22826:]
    src = decoder(w, len(main), transpose)
    if adjust is not None:
        src = adjust(src)
    inner = image(w, src, payload, extra_flags=extra_flags)
    digits = min(
        json.loads((X / "shared.json").read_text())["rows"], key=lambda r: r["total"]
    )
    masks = parse_masks(bytes.fromhex(digits["digits"]))
    elf, packed, count = outer(w, inner, payload[4800:], masks, limit)
    final = compact(elf, masks, count)
    check(handoff(final) == inner)
    return final, dict(
        packed=packed,
        main=len(main),
        total=len(final),
        transpose=transpose,
        sha=sha256(final).hexdigest(),
        inner=sha256(inner).hexdigest(),
    )


def cluster(grad):
    """Greedy nearest neighbours in normalized block-gradient space."""

    def unit(row):
        norm = math.sqrt(sum(x * x for x in row)) or 1
        return [x / norm for x in row]

    vectors = list(map(unit, grad))
    remaining = set(range(len(vectors)))
    order = []
    while remaining:
        a, b = min(
            ((i, j) for i in remaining for j in remaining if i < j),
            key=lambda pair: (
                sum((x - y) ** 2 for x, y in zip(vectors[pair[0]], vectors[pair[1]])),
                pair,
            ),
        )
        order.extend((a, b))
        remaining.difference_update((a, b))
    return order


KEYS = {
    "global": ("0", 1),
    "miss": ("fails&1", 2),
    "recent": ("fails&7", 8),
    "kind": ("file>=10", 2),
    "depth": ("order&7", 8),
}


def generate(order, width, key, shared, step):
    check(sorted(order) == list(range(16)) and width in (1, 2, 4))
    check(step in (128, 256, 512, 1024))
    if (
        width == 1
        and key == "global"
        and not shared
        and step == 256
        and order == list(range(16))
    ):
        return BASE
    expr, banks = KEYS[key]
    src = BASE
    indices = src.split("U idx[]={")[1].split("};")[0]
    fields = indices.split(",")
    check(len(fields) == 16)
    src = src.replace(indices, ",".join(fields[i] for i in order))
    mask = sum(((15387 >> old) & 1) << new for new, old in enumerate(order))
    src = src.replace("15387>>j", f"{mask}>>j")
    rank = 16 // width
    src = src.replace("correction[1][16]", f"correction[{banks}][{rank}]")
    src = src.replace("active=correction[0]", f"active=correction[{expr}]")
    if width > 1:
        # Fold each contiguous block in place before the second layer.
        fold = "+".join(f"hidden[{width}*i+{j}]" for j in range(width))
        src = src.replace(
            "active=correction[",
            f"for(int i=0;i<{rank};i++)hidden[i]={fold};active=correction[",
        )
        src = src.replace("i<16;i++)active", f"i<{rank};i++)active").replace(
            "i<16;i++)z+=active", f"i<{rank};i++)z+=active"
        )
    if shared:
        src = src.replace("float(y)-prob", "float(y)-finalP")
    return src.replace("0.00390625f", f"{1/step}f")


def proposals(order):
    identity = list(range(16))
    yield "control", identity, 1, "global", False, 256
    for key in KEYS:
        for shared in (False, True):
            if key != "global" or shared:
                yield "route", identity, 1, key, shared, 256
    for width in (2, 4):
        for perm in (identity, order):
            for key in ("global", "miss"):
                yield "factor", perm, width, key, True, 256 * width
    for step in (128, 512, 1024):
        yield "rate", identity, 1, "global", True, step
    yield "permute", order, 1, "global", False, 256
    # Cross the gradient ordering with each nonconstant context.
    for key in ("miss", "recent", "kind", "depth"):
        yield "cross", order, 1, key, False, 256


def screen(w, cache, builds=None):
    loss, grad = measure(w, cache, BASE, 262144, builds)
    (w / "gradient.json").write_text(json.dumps(grad))
    order = cluster(grad)
    rows = []
    for i, plan in enumerate(proposals(order)):
        source = generate(*plan[1:])
        score = measure(w, cache, source, 262144, builds)[0] if i else loss
        rows.append(
            dict(plan=plan, score=score, source=sha256(source.encode()).hexdigest())
        )
        print(i, plan[0], score, flush=True)
    return rows


def select(rows):
    def best(group):
        return min(
            (i for i, r in enumerate(rows) if r["plan"][0] == group),
            key=lambda i: (rows[i]["score"], i),
        )

    # Put family leaders and targeted context checks first. A bad prefix
    # score cannot prune a plan or be used as an archive lower bound.
    early = (
        [0, 1] + [best(g) for g in ("route", "factor", "rate", "permute")] + [2, 7, 13]
    )
    return list(dict.fromkeys(early + list(range(len(rows)))))


def benchmark(w, cache, control, corpus):
    start = clock()
    w.mkdir()
    packet, _ = setup(w, cache, control, corpus)
    report = dict(setup=elapsed(start))
    t = clock()
    builds = {}
    rows = screen(w, cache, builds)
    ids = select(rows)
    report.update(screen=elapsed(t), rows=rows, selected=ids, full=[])
    path = w / "report.json"
    path.write_text(json.dumps(report, indent=2))
    price(w, cache, packet, control, report, ids, builds)
    report["total"] = elapsed(start)
    path.write_text(json.dumps(report, indent=2) + "\n")


def price(w, cache, packet, control, report, ids, builds=None):
    rows = report["rows"]
    path = w / "report.json"
    best = len(control.read_bytes()) + 1
    for i in ids:
        t = clock()
        model = generate(*rows[i]["plan"][1:])
        measure(w, cache, model, N, builds)
        trace = sha256((w / "forecast").read_bytes()).hexdigest()
        if i == 0:
            check(
                trace
                == "42f5db56d716e07915e770b7dc5389a02139f99d38fb380d6b575d23d4431347"
            )
            check((w / "main").read_bytes() == packet[42581:-22826])
        case = dict(index=i, trace=trace, training=elapsed(t), images=[])
        for tr in (False, True):
            t = clock()
            final, meta = link(w, packet, tr)
            if i == 0 and not tr:
                check(
                    meta["inner"] == sha256(handoff(control.read_bytes())).hexdigest()
                )
            meta["timing"] = elapsed(t)
            case["images"].append(meta)
            print(i, meta["total"], flush=True)
            if len(final) < best:
                best = len(final)
                report["winner"] = [i, tr]
                (w / "winner.run").write_bytes(final)
                (w / "winner.run").chmod(0o700)
                shutil.copy(w / "forecast", w / "best-forecast")
        report["full"].append(case)
        path.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    benchmark(*(Path(p).resolve() for p in sys.argv[1:]))
