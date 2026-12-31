"""Group adjacent Lean proposals and charge the joint reader once."""

import json

from .double_base import apply_map, coded_counts
from .recurrence.search import BASE, build, model, r
from .shannon_search import discover, proposals, render


def runs(output, charge=32):
    proposals(output)  # check size, order and grid
    groups = []
    for line in output.splitlines():
        p, q, gain = map(int, line.split())
        if p == q:
            continue
        if groups and groups[-1][1] + 1 == p and groups[-1][2] == q:
            groups[-1][1] = p
            groups[-1][3] += gain
        else:
            groups.append([p, p, q, gain])
    return [g for g in groups if g[0] < g[1] and g[3] >= charge]


def shared(group, form):
    lo, hi, q, _ = group
    changes = [(x, q) for x in range(lo, hi + 1)]
    switch, expected = render(changes)
    if form == "switch":
        return switch, expected
    if form == "range":
        expr = f"unsigned x=p<16384?p:32767-p; if(x-{lo}u<={hi - lo}u)x={q}; return p<16384?x:32767-x;"
    elif form == "direct":
        expr = f"return p-{lo}u<={hi - lo}u ? {q} : p-{32767 - hi}u<={hi - lo}u ? {32767 - q} : p;"
    else:
        raise ValueError(form)
    return "static unsigned adjust(unsigned p){" + expr + "}\n", expected


def run(w, incumbent, cache):
    start = r.clock()
    w.mkdir()
    trace, _, counts = coded_counts(cache)
    data, output = discover(counts)
    groups = runs(output)
    report = dict(
        forecast=BASE["forecast"],
        counts_sha=r.sha256(data).hexdigest(),
        decisions_sha=r.sha256(output).hexdigest(),
        groups=groups,
        discovery=r.elapsed(start),
    )

    def emit(folder, plan):
        src, trie = model(None)
        (folder / "backoff.h").write_text(trie)
        if plan is None:
            (folder / "forecast").write_bytes(cache.read_bytes())
            return src
        index, form = plan
        return apply_map(folder, trace, src, *shared(groups[index], form))

    menu = [None] + [
        (i, f) for i in range(len(groups)) for f in ("range", "direct", "switch")
    ]
    winner = build(w, incumbent, menu, custom=emit)
    r.check(r.sha256((w / "winner.run").read_bytes()).hexdigest() == winner["sha"])
    report.update(winner=winner, cost=r.elapsed(start))
    (w / "shared.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
