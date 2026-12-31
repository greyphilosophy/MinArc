"""Use Lean to discover final forecast replacements, then price actual ELFs."""

import io
import json
import os
import subprocess
import tempfile

import numpy as np

from .double_base import apply_map, coded_counts
from .recurrence.search import BASE, build, model, r


def discover(counts):
    source = r.X.parents[1] / "proofs"
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, LEAN_PATH=td)
        subprocess.run(
            [
                "lean",
                "-DwarningAsError=true",
                "-o",
                td + "/Shannon.olean",
                source / "Shannon.lean",
            ],
            cwd=source,
            env=env,
            check=True,
        )
        data = io.BytesIO()
        np.savetxt(data, counts, fmt="%d")
        output = subprocess.check_output(
            [
                "lean",
                "-DwarningAsError=true",
                "--run",
                source / "ShannonDiscovery.lean",
            ],
            env=env,
            input=data.getvalue(),
        )
    return data.getvalue(), output


def proposals(output):
    rows = [tuple(map(int, line.split())) for line in output.splitlines()]
    r.check(len(rows) == 16384)
    for i, (p, q, k) in enumerate(rows):
        r.check(i == p and 0 <= q < 32768 and k >= 0)
    return {k: [(p, q) for p, q, g in rows if g >= k] for k in (32, 24, 16, 8)}


def render(changes):
    expected = np.arange(32768)
    body = []
    for p, q in changes:
        expected[p] = q
        expected[32767 - p] = 32767 - q
        body.append(f"case {p}: x={q};break;")
    code = (
        """static unsigned adjust(unsigned p){
    unsigned x=p<16384?p:32767-p;
    switch(x){
    """
        + "\n".join(body)
        + """
    }
    return p<16384?x:32767-x;
}
"""
    )
    return code, expected


def run(w, incumbent, cache):
    start = r.clock()
    w.mkdir()
    trace, _, counts = coded_counts(cache)
    data, output = discover(counts)
    changes = proposals(output)
    report = dict(
        forecast=BASE["forecast"],
        counts_sha=r.sha256(data).hexdigest(),
        decisions_sha=r.sha256(output).hexdigest(),
        coded=int(counts.sum()),
        changes=changes,
        discovery=r.elapsed(start),
    )
    (w / "discovery.json").write_text(json.dumps(report, indent=2) + "\n")

    def emit(folder, plan):
        src, trie = model(None)
        (folder / "backoff.h").write_text(trie)
        if plan is None:
            (folder / "forecast").write_bytes(cache.read_bytes())
            return src
        code, expected = render(changes[plan])
        return apply_map(folder, trace, src, code, expected)

    menu = [None]
    for k, patch in changes.items():
        if patch and all(changes[j] != patch for j in menu[1:]):
            menu.append(k)
    winner = build(w, incumbent, menu, custom=emit)
    report.update(winner=winner, cost=r.elapsed(start))
    r.check(r.sha256((w / "winner.run").read_bytes()).hexdigest() == winner["sha"])
    (w / "discovery.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
