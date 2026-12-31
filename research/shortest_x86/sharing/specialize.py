"""Search post-forecast shifts with fixed plan 23, layout and mask digits."""
import json
from pathlib import Path
import subprocess
import sys

from .run import HERE, N, check, clock, decoder, elapsed, generate, image, link, measure, setup, sha256
from .verify import audit

FIXED = 1080 + 37781 + 4573 + 18249
CODED = N - 8064


def specialize(src, d):
    if not d:
        return src
    check(-4096 <= d <= 4096)
    # Infer a one-comparison guard from the contiguous admissible domain.
    domain = [p for p in range(32768) if 4096 <= p < 32768 - 4096]
    lo, span = domain[0], len(domain)
    check(domain == list(range(lo, lo + span)))
    key = "U3 b=post.forecast(pr)*2+1"
    check(src.count(key) == 1)
    code = (f"U3 v0=post.forecast(pr);if(v0-{lo}u<{span}u)v0+=({d});"
            "U3 b=v0*2+1")
    return src.replace(key, code)


def run(w, cache, control, corpus):
    start = clock()
    w.mkdir()
    packet, target = setup(w, cache, control, corpus)
    report = json.loads((HERE / "report.json").read_text())
    best, case = audit(report)
    check(not best["transpose"])
    model = generate(*report["rows"][case["index"]]["plan"][1:])
    builds = {}
    pilot = measure(w, cache, model, 262144, builds)[0]
    measure(w, cache, model, N, builds)
    trace = w / "forecast"
    check(len(builds) == 1 and sha256(trace.read_bytes()).hexdigest() == case["trace"])
    result = dict(pilot=pilot, setup=elapsed(start), rows=[])
    t = clock()
    subprocess.run(["g++", "-O3", "-I", w, HERE/"sweep.cpp", "-o", w/"sweep"], check=True)
    with trace.open("rb") as f:
        lines = subprocess.check_output([w/"sweep", str(best["total"]-FIXED)],
                                        cwd=w, stdin=f, text=True).splitlines()
    slope, count, proposal = map(int, lines[0].split())
    check(count > 0 and proposal*(slope+count*proposal) ==
          min(d*(slope+count*d) for d in range(-4096,4097)))
    check((w/"stream0").read_bytes() == (w/"main").read_bytes())
    result.update(sweep=elapsed(t), slope=slope, count=count, proposal=proposal)
    winner = None
    for line in lines[1:]:
        t = clock()
        d, events, size = map(int, line.split())
        row = dict(delta=d, events=events, floor=FIXED+size)
        if events < CODED:
            check(row["floor"] > best["total"])
        else:
            main = (w/f"stream{d}").read_bytes()
            check(len(main) == size and events == CODED)
            (w/"main").write_bytes(main)
            blob, meta = link(w, packet, False, lambda src: specialize(src, d))
            check(meta["total"] == row["floor"] + meta["packed"])
            if not d:
                check(meta["sha"] == best["sha"])
            row.update(meta)
            if winner is None or len(blob) < winner["total"]:
                winner = row
                (w/"winner.run").write_bytes(blob)
                (w/"winner.run").chmod(0o700)
        row.update(cost=elapsed(t))
        result["rows"].append(row)
        print(row, flush=True)
    check([r["delta"] for r in result["rows"]] ==
          list(dict.fromkeys([0, proposal, -1, 1, -4096, 4096])))
    t = clock()
    payload = packet[:42581] + (w/f"stream{winner['delta']}").read_bytes() + packet[-22826:]
    src = specialize(decoder(w, winner["main"], False), winner["delta"])
    check(sha256(image(w, src, payload)).hexdigest() == winner["inner"])
    image(w, src, payload, True)
    out = subprocess.check_output([w/"image"], cwd=w)
    check(out == target)
    result.update(winner=winner["sha"], output=sha256(out).hexdigest(),
                  length=len(out), verify=elapsed(t), total=elapsed(start))
    (w/"results.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    run(*(Path(p).resolve() for p in sys.argv[1:]))
