"""Lower-memory Calgary reconstruction check. This explicitly uses a trace."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from ..recurrence.runner import verify
from .envelope import TEACHERS, r
from .fixed_reader import CAPACITY, GEO, SIDE, encode


def replay(work, built, trace, corpus, report, single=None):
    start = r.clock()
    teacher = TEACHERS[report["trace"]]
    r.check(r.sha256(trace.read_bytes()).hexdigest() == teacher["forecast"])
    raw = (built / "control.run").read_bytes()
    expected = report["reader"]["sha"]
    r.check(r.sha256(raw).hexdigest() == expected)
    packet = r.handoff(raw)[-CAPACITY:]
    end = GEO + 10 + teacher["main"]
    r.check(packet[GEO:GEO+10] == encode([0], 1, False, teacher["main"]))
    work.mkdir()
    for name in ("adaptive_expert.h", "backoff.h", "c", "composition.h", "image.ld",
                 "learned.inc", "fork.h"):
        shutil.copyfile(built/name, work/name)
    (work / "forecast").symlink_to(trace.resolve())
    src = (built / "decoder.cpp").read_text()
    for old, new in [("post.forecast(pr)", "corrected(post.forecast(pr))"),
                     ("post.learn(y);pru();", "correctionHistory=2*correctionHistory+y;post.learn(y);pru();")]:
        r.check(src.count(old) == 1)
        src = src.replace(old, new)
    cases = [("control", packet)]
    if single is not None:
        grid, n, index, weight, _, _, length = report["single"]["trials"][0]
        main = single.read_bytes()
        r.check(len(main) == length and r.sha256(main).hexdigest() == report["single"]["sha"])
        weights = [0]*n
        weights[index] = weight
        for dense in (True, False):
            header = encode(weights, grid, dense, length)
            payload = packet[:GEO] + header + main + packet[end:end+SIDE]
            cases.append(("dense" if dense else "sparse",payload.ljust(CAPACITY,b"\0")))
    results = []
    for name, payload in cases:
        tick = r.clock()
        inner = r.image(work, src, payload, fast=True)
        actual = (work / "decoder.cpp").read_text()
        r.check("corrected((trace[ti]" in actual and "if(ti!=72089984" in actual)
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "test"
            exe.write_bytes(inner)
            exe.chmod(0o700)
            proc = subprocess.run([exe], cwd=td, env={}, stdin=subprocess.DEVNULL,
                                  capture_output=True, check=True)
            r.check(not proc.stderr)
        results.append(dict(name=name, **verify(proc.stdout, corpus), cost=r.elapsed(tick)))
    return dict(trace_assisted=True, native=False, cases=results, cost=r.elapsed(start))


if __name__ == "__main__":
    import sys
    work, built, trace, corpus, evidence, *extra = [Path(x).resolve() for x in sys.argv[1:]]
    result = replay(work, built, trace, corpus, json.loads(evidence.read_text()), *extra)
    (work/"replay.json").write_text(json.dumps(result, indent=2))
    print(result)
