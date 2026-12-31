"""Quantize and route a causal residual on the frozen suffix forecast."""

import json
import subprocess
from itertools import product
from pathlib import Path
from ..recurrence.search import BASE, build, generate, r
from ..recurrence.audit import certificate
from ..recurrence.runner import native
from .region import screen

HERE = Path(__file__).resolve().parent


def run(w, incumbent, trace):
    start = r.clock()
    w.mkdir()
    r.check(r.sha256(trace.read_bytes()).hexdigest() == BASE["forecast"])
    subprocess.run(["g++", "-O3", HERE / "screen.cpp", "-o", w / "screen"], check=True)

    def probe(plans, count, output=None):
        data = "".join(
            " ".join(map(str, (*p, int(output is not None), count))) + "\n"
            for p in plans
        )
        result = subprocess.run(
            [w / "screen", trace],
            input=data.encode(),
            check=True,
            stdout=output or subprocess.PIPE,
        )
        if output is None:
            return [
                dict(plan=p, gain=float(a), changed=int(b))
                for p, (a, b) in zip(
                    plans,
                    (line.split() for line in result.stdout.splitlines()),
                    strict=True,
                )
            ]

    menu = list(
        product((1, 8, 64), (0, 6, 10), (1, 4, 16), (0,), (8192, 16384, 65536), (0, 1))
    )
    prefix = screen(menu, probe, 524288)
    ranked = sorted(prefix, key=lambda x: -x["gain"])
    finalists = [
        next(
            x["plan"]
            for x in ranked
            if x["changed"] and x["plan"][5] == h and x["plan"][2] == g
        )
        for h, g in product(range(2), (1, 4, 16))
    ]
    full = probe(finalists, r.N)
    (w / "screen.json").write_text(
        json.dumps(dict(prefix=prefix, full=full, cost=r.elapsed(start)), indent=2)
    )
    print(full, flush=True)

    def compile_plan(path, plan):
        src, trie = generate(BASE["name"])
        (path / "backoff.h").write_text(trie)
        forecast = path / "forecast"
        if plan is None:
            forecast.write_bytes(trace.read_bytes())
            return src
        n, b, g, s, rate, h = plan
        with forecast.open("wb") as out:
            probe([plan], r.N, out)
        digest = r.sha256(forecast.read_bytes()).hexdigest()
        with (path / "decisions.jsonl").open("a") as log:
            print(json.dumps(dict(plan=plan, sha=digest)), file=log)
        if s:
            r.check(digest == (path / "reference").read_text())
        else:
            (path / "reference").write_text(digest)
        for old, new in [
            ("using U=unsigned;", f"Quant<{n}> quant{{}}; using U=unsigned;"),
            (
                "return v>32767?32767:v;",
                f"return quant.predict(v>32767?32767:v,{b},{g},{s});",
            ),
            ("void learn(U y){", f"void learn(U y){{quant.update(y,{h},{rate});"),
        ]:
            r.check(src.count(old) == 1)
            src = src.replace(old, new)
        return (HERE / "filter.h").read_text() + src

    menu = [None]
    for p in finalists:
        menu.append(p)
        if p[2] > 1:
            menu.append((*p[:3], 1, *p[4:]))
    winner = build(w, incumbent, menu, custom=compile_plan)
    rows = json.loads((w / "prices.json").read_text())["rows"]
    (w / "Prices.lean").write_text(
        certificate(rows).replace("RecurrencePrices", "QuantPrices")
    )
    (w / "search.json").write_text(json.dumps(r.elapsed(start)))
    return winner


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 5:
        sys.exit("usage: python3 -m optimization.x86 quant NEW_DIR INCUMBENT FORECAST CALGARY")
    paths = [Path(p).resolve() for p in sys.argv[1:]]
    winner = run(*paths[:3])
    (paths[0] / "native.json").write_text(
        json.dumps(native(paths[0] / "winner.run", winner, paths[3]))
    )
