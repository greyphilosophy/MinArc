"""Discover periodic routing from the signed residuals of a frozen teacher."""

from itertools import product
from pathlib import Path
import json
import subprocess
from ..suffix.models import r, generate

HERE = Path(__file__).resolve().parent
BASE = json.loads((HERE.parent / "suffix/rebuild.json").read_text())["winner"]


def choose(rows):
    return min(range(len(rows)), key=lambda i: rows[i]["total"])


def minimize(word):
    """Merge phases iff their entire cyclic future agrees."""
    if not word:
        raise ValueError("empty cycle")
    return next(
        word[:i] for i in range(1, len(word) + 1) if word[:i] * (len(word) // i) == word
    )


def plans(learned=()):
    cycles = {
        minimize(tuple(w))
        for w in [(0,) * 8, (0, 1) * 4, (0, 0, 1, 1) * 2, (0,) * 4 + (1,) * 4, *learned]
    }
    for cycle, mask, shift, mode, rate in product(
        sorted(cycles), (0, 7, 127), (10, 12, 14), range(3), (128, 1024, 8192)
    ):
        if not mask and mode == 1:
            continue
        word = sum(bit << i for i, bit in enumerate(cycle))
        yield mask, word, len(cycle), shift, mode, rate


def infer(path):
    # Fit two phase partitions using only a training prefix.
    sums = [[0] * 8 for _ in range(2)]
    with path.open("rb") as f:
        import struct

        for i, (p, _, y) in enumerate(struct.iter_unpack("<HBB", f.read(4 * 131072))):
            residual = 65536 * y - (2 * p + 1)
            sums[0][i % 8] += residual
            sums[1][i % 8] += residual if p < 16384 else -residual
    return [tuple(int((v > 0) != (row[0] > 0)) for v in row) for row in sums]


def run_filter(w, menu, n, output=subprocess.PIPE):
    spec = "".join(" ".join(map(str, row)) + "\n" for row in menu)
    args = [w / "filter", w / "forecast", str(n)]
    if output != subprocess.PIPE:
        args.append("emit")
    return subprocess.run(args, input=spec.encode(), stdout=output, check=True).stdout


def screen(w):
    t = r.clock()
    r.check(r.sha256((w / "forecast").read_bytes()).hexdigest() == BASE["forecast"])
    subprocess.run(
        ["g++", "-O3", "-ffp-contract=off", HERE / "screen.cpp", "-o", w / "filter"],
        check=True,
    )
    learned = infer(w / "forecast")
    menu = list(plans(learned))
    rounds = []
    for n, keep in [(524288, 24), (r.N, 3)]:
        scores = map(float, run_filter(w, menu, n).split())
        ranked = sorted(zip(scores, menu, strict=True), reverse=True)
        rounds.append(dict(n=n, ranked=ranked))
        menu = [p for _, p in ranked[:keep]]
        print(n, ranked[:3], flush=True)
    report = dict(learned=learned, rounds=rounds, cost=r.elapsed(t))
    (w / "screen.json").write_text(json.dumps(report) + "\n")
    return menu


def model(plan):
    src, trie = generate(BASE["name"])
    if plan is None:
        return src, trie
    mask, word, period, shift, mode, rate = plan
    banks = 1 + bool(word)
    capacity = (mask + 1) * (16384 >> shift) * banks
    # Compile the minimized phase generator into the reader. Its phase
    # depends on the decision index, including implied object bits.
    fields = f"""Correction<{capacity}> residual{{}};
    unsigned phase=0;
    """
    forecast = f"""unsigned lane=({word}u >> phase)&1;
        phase=(phase+1)&{period-1};
        return residual.forecast(v>32767?32767:v,{mask},lane,{banks},{shift},{mode});"""
    learn = f"residual.learn(y,1.f/{rate},{mode},{mask});"
    for old, new in [
        ("using U=unsigned;", fields + "using U=unsigned;"),
        ("return v>32767?32767:v;", forecast),
        ("void learn(U y){", "void learn(U y){" + learn),
    ]:
        r.check(src.count(old) == 1)
        src = src.replace(old, new)
    return (HERE / "correction.h").read_text() + src, trie


def build(w, incumbent, menu, *, routes=None, custom=None):
    from ..tempering import audit
    from ..tempering.global_fit import configure
    from ..tempering.build import link
    import resource

    t = r.clock()
    blob = incumbent.read_bytes()
    r.check(r.sha256(blob).hexdigest() == BASE["sha"])
    packet = r.handoff(blob)[-(BASE["geo"] + BASE["main"] + 22826) :]
    header = configure(
        w, audit.read("descent")["winner"], audit.read("pool")["params"], 64
    )
    (w / "composition.h").write_text(header)
    (w / "side").write_bytes(packet[-22826:-18253])
    subprocess.run(
        ["g++", "-O3", "-I", w, r.X / "precision/trace.cpp", "-o", w / "trace"],
        check=True,
    )
    rows = []
    report = dict(setup=r.elapsed(t), rows=rows)
    for plan in ([None, *menu] if routes is None and custom is None else menu):
        start = r.clock()
        forecast = w / "forecast"
        if custom is not None:
            src = custom(w, plan)
        elif routes is not None:
            from .routing import probe

            src = probe(w, routes, plan["word"], plan["kind"], r.N)
        else:
            src, trie = model(plan)
            (w / "backoff.h").write_text(trie)
        if custom is None and routes is None and plan is not None:
            forecast = w / "corrected"
            with forecast.open("wb") as out:
                run_filter(w, [plan], r.N, out)
        with forecast.open("rb") as f:
            stats = json.loads(
                subprocess.check_output([w / "trace", "0", "8"], cwd=w, stdin=f)
            )
        stream = r.elapsed(start)
        for layout in (True, False):
            tick = r.clock()
            elf, row = link(w, packet, layout, src, old_main=BASE["main"])
            if plan is None and layout:
                r.check(elf == blob)
            rows.append(dict(row, plan=plan, link=r.elapsed(tick)))
            if layout:
                rows[-1].update(stream=stream, groups=stats)
            if choose(rows) == len(rows) - 1:
                (w / "winner.run").write_bytes(elf)
            print(plan, layout, row["total"], flush=True)
        report.update(cost=r.elapsed(t), peak_kib=resource.getrusage(-1).ru_maxrss)
        (w / "prices.json").write_text(json.dumps(report, indent=2) + "\n")
    return rows[choose(rows)]
