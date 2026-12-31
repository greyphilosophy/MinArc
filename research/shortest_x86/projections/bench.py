from ..neural.bench import X, clock, elapsed, require, sha, run, package, replay
from ..classes.transform_classes import rewrite
from ..counts.verify import handoff
from pathlib import Path
import json, sys, shutil, hashlib, math

H = Path(__file__).resolve().parent


def generate(template, plan):
    s = template.replace("if(order==0)e*=2.f;", "if(order==0)e*=1.90625f;")
    s = s.replace(">>j)&1)?0.5f:1.5f", ">>j)&1)?2.125f:5.875f")
    s = s.replace(">>k)&1)?0.5f:1.5f", ">>k)&1)?0.140625f:0.359375f")
    if plan:
        s = s.replace("Channels=INPUTS+1;", f"Channels=INPUTS+{1+len(plan)};")
        blocks = []
        for i, (a, b, k, j) in enumerate(plan):
            act = [
                "z>2?2:z< -2?-2:z",
                "__builtin_fabsf(z)*features[15]",
                "z/(1+__builtin_fabsf(z))",
            ][j]
            blocks.append(
                f"{{float z=features[{a}]+({k*.5}f)*features[{b}];features[{17+i}]=({act})*.25f;}}"
            )
        s = s.replace("float z=0;", "\n".join(blocks) + "\nfloat z=0;")
    return s


def scan(w, cache, seed, plan):
    (w / "adaptive_expert.h").write_text(
        generate((seed / "adaptive_expert.h").read_text(), plan)
    )
    run(
        w,
        "g++",
        "-ffp-contract=off",
        "-O3",
        "-I",
        w,
        *([] if plan else ["-DSCREEN"]),
        H / "scan.cpp",
        "-o",
        "scan",
    )
    out = run(w, "./scan", cache / "signals", cache / "levels")
    if not plan:
        (w / "screen").write_bytes(out)
    run(w, "./trace", "0", "8", input=(w / "forecast").read_bytes())


def init(w, cache, seed):
    w.mkdir()
    for n in ("side", "raw", "c", "fork.h", "template", "learned.inc", "image.ld"):
        shutil.copy(seed / n, w / n)
    run(w, "g++", "-O3", "-I", w, X / "precision/trace.cpp", "-o", "trace")
    scan(w, cache, seed, [])


def plans(screen):
    inputs = [*range(14), 16]
    menu = {
        (a, b, k, j)
        for a in inputs
        for b in inputs
        if a != b
        for k in range(-2, 3)
        if (k or b == int(a == 0)) and (abs(k) != 2 or b > a)
        for j in range(3)
    }
    require(len(menu) == 1935, "projection count")
    candidates = {}
    for line in screen.splitlines():
        a, b, k, j, g, h = map(float, line.split())
        key = tuple(map(int, (a, b, k, j)))
        require(
            key == (a, b, k, j)
            and key in menu
            and h > 0
            and math.isfinite(h)
            and math.isfinite(g * g),
            "screen",
        )
        menu.remove(key)
        candidates[key] = g * g / (h + 4)
    require(not menu, "incomplete screen")
    top = [
        max((p for p in candidates if p[3] == j), key=candidates.get) for j in range(3)
    ]
    return [[p] for p in top] + [top]


def link(w, seed, base, plan):
    row, b, s, p = package(w, base, (seed / "digits").read_bytes())
    compact = rewrite(b, 7, 0, bias=10)
    require(
        sha(handoff(compact)) == row["inner"] and len(compact) == len(b) - 3, "handoff"
    )
    if not plan:
        require(
            row["inner"]
            == "bb401fc0512fd5e8737e8108a1edce4c87772617a9387cc04a224320c9e2c4bc",
            "control",
        )
    row.update(
        plan=plan,
        total=len(compact),
        sha=sha(compact),
        trace=sha((w / "forecast").read_bytes()),
    )
    (w / "packed.run").write_bytes(compact)
    (w / "reader").write_text(s)
    (w / "packet").write_bytes(p)
    return row


def measure(root, seed, cache, b0):
    base = b0.read_bytes()
    w = root / "zero"
    shutil.copy(w / "screen", root / "screen.txt")
    choices = plans((w / "screen").read_text())
    rows = []
    for i, plan in enumerate([[]] + choices):
        start = clock()
        if i:
            w = root / str(i)
            w.mkdir()
            for n in (
                "side",
                "raw",
                "c",
                "fork.h",
                "template",
                "learned.inc",
                "image.ld",
                "trace",
            ):
                shutil.copy(root / "zero" / n, w / n)
            scan(w, cache, seed, plan)
        row = link(w, seed, base, plan)
        row["stage"] = elapsed(start)
        print(row, flush=True)
        rows.append(row)
        (root / "rows.json").write_text(json.dumps(rows, indent=2) + "\n")
    return rows


def verify_inputs(cache, seed, b0):
    manifest = json.loads((H / "inputs.json").read_text())
    for group, folder in [("seed", seed), ("cache", cache), ("base", None)]:
        for n, digest in manifest[group].items():
            path = folder / n if folder else b0
            with path.open("rb") as f:
                require(hashlib.file_digest(f, "sha256").hexdigest() == digest, n)


def bench(root, cache, seed, b0):
    t = clock()
    verify_inputs(cache, seed, b0)
    root.mkdir()
    init(root / "zero", cache, seed)
    setup = elapsed(t)
    (root / "setup.json").write_text(json.dumps(setup))
    rows = measure(root, seed, cache, b0)
    winner = min(range(len(rows)), key=lambda i: rows[i]["total"])
    w = root / (str(winner) if winner else "zero")
    shutil.copy(w / "packed.run", root / "best.run")
    result = dict(rows=rows, setup=setup, winner=winner, search=elapsed(t))
    (root / "search.json").write_text(json.dumps(result, indent=2))
    result["cached"] = replay(
        w, (w / "reader").read_text(), (w / "packet").read_bytes()
    )
    result["total"] = elapsed(t)
    (root / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
