"""Rebuild and execute only the measured winner. All work files are private."""

import json
import resource
import subprocess
import tempfile
from pathlib import Path

from ..champions.universe import verify_output
from ..suffix.screen import PIN, compile_model, signals
from . import routing, differential, audit
from .search import BASE, build, choose, r, screen


def verify(raw, corpus):
    manifest = (r.X.parent / "calgary.sha256").read_text().splitlines()
    files = {
        line.split()[1]: (corpus / line.split()[1]).read_bytes() for line in manifest
    }
    r.check(verify_output(files) == len(raw))
    r.check(b"".join(files.values()) == raw)
    return dict(
        size=len(raw), output=r.sha256(raw).hexdigest(), files=len(files), exact=True
    )


def native(exe, winner, corpus):
    start = r.clock()
    blob = exe.read_bytes()
    r.check(
        len(blob) == winner["total"] and r.sha256(blob).hexdigest() == winner["sha"]
    )
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "winner"
        path.write_bytes(blob)
        path.chmod(0o700)
        proc = subprocess.run(
            [path],
            cwd=td,
            env={},
            stdin=subprocess.DEVNULL,
            check=True,
            capture_output=True,
        )
    r.check(not proc.stderr)
    return dict(
        verify(proc.stdout, corpus),
        sha=winner["sha"],
        status=proc.returncode,
        stderr_bytes=len(proc.stderr),
        cost=r.elapsed(start),
    )


def run(root, incumbent, trace, corpus):
    t = r.clock()
    r.check(r.sha256(incumbent.read_bytes()).hexdigest() == BASE["sha"])
    root.mkdir()
    w, v = root / "filters", root / "routes"
    w.mkdir()
    v.mkdir()
    signals(trace)
    compile_model(w, BASE["name"])
    with (w / "forecast").open("wb") as f:
        subprocess.run([w / "probe", trace, str(r.N)], stdout=f, check=True)
    setup = dict(signals=PIN, forecast=BASE["forecast"], cost=r.elapsed(t))
    (root / "setup.json").write_text(json.dumps(setup) + "\n")
    filters = screen(w)
    first = build(w, incumbent, filters)
    diff = differential.check(w, trace)
    (root / "differential.json").write_text(json.dumps(diff, indent=2) + "\n")
    learned = json.loads((w / "screen.json").read_text())["learned"]
    routes = routing.rank(v, trace, learned)
    second = build(v, incumbent, routes, routes=trace)
    i = choose([first, second])
    winner = [first, second][i]
    exe = root / "winner.run"
    exe.write_bytes(((w, v)[i] / "winner.run").read_bytes())
    exe.chmod(0o700)
    receipt = native(exe, winner, corpus)
    (root / "native.json").write_text(json.dumps(receipt, indent=2) + "\n")
    # Keep the independent measured result even on a differing toolchain.
    rows = [
        row
        for wd in (w, v)
        for row in json.loads((wd / "prices.json").read_text())["rows"]
    ]
    proof = audit.certificate(rows)
    (root / "Prices.lean").write_text(proof)
    r.check(winner == rows[choose(rows)])
    return dict(
        matches_committed_prices=proof == (audit.HERE / "Prices.lean").read_text(),
        winner=winner,
        native=receipt,
        cost=r.elapsed(t),
        peak_child_kib=resource.getrusage(-1).ru_maxrss,
    )
