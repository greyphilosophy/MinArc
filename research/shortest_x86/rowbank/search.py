"""Compile affine row schedules against the projected plan from #107."""

import json, shutil, sys
from pathlib import Path
from ..derivative import search as prior
from ..derivative.search import shared, setup, once, check, sha256, clock, elapsed

HERE = Path(__file__).resolve().parent
PIN = "b28f2b71e5eac64f3e3f952445975c7f3a698871a1aac0ca5d826852c1fbb998"
BASE = prior.synth(*prior.PLANS[1], 0)
PLANS = [(0, 0, 0)] + [
    (offset, stride, den)
    for offset, stride in [(0, 2), (1, 2), (9, 1)]
    for den in (128, 512)
]


def synth(offset, stride, den):
    check((offset, stride, den) in PLANS)
    if not stride:
        return BASE
    s = once(BASE, "D=Channels;", "D=Channels+16;")
    s = once(s, "correction[8][16],*active,finalP;", "finalP;")
    row = f"rows[{offset}+j*{stride}][Channels+i]"
    loop = "for(int j=0;j<7;j++)for(int i=0;i<16;i++)"
    a = s.index("z=z>8?")
    b = s.index("U v=U(finalP", a)
    activation = s[a : s.index("active=correction", a)].replace("prob=x/", "finalP=x/")
    s = s[:a] + loop + f"z+={row}*hidden[i];" + activation + s[b:]
    s = once(
        s,
        "for(int i=0;i<16;i++)active[i]+=(y-finalP)*0.00390625f*hidden[i];",
        loop + f"{row}+=(y-finalP)*(1.f/{den})*hidden[i];",
    )
    return once(s, "float(y)-prob", "float(y)-finalP")


def benchmark(w, cache, control, cal):
    start = clock()
    w.mkdir()
    packet = setup(w, cache, control, cal)
    report = dict(setup=elapsed(start), screen=[], full=[])
    builds = {}
    path = w / "report.json"
    for i, plan in enumerate(PLANS):
        t = clock()
        model = synth(*plan)
        score = shared.measure(w, cache, model, 262144, builds)[0]
        report["screen"].append(
            dict(
                index=i,
                plan=plan,
                sha=sha256(model.encode()).hexdigest(),
                bits=score,
                cost=elapsed(t),
            )
        )
        print("screen", i, score, flush=True)
        path.write_text(json.dumps(report, indent=2))
    ids = [0] + sorted(range(1, len(PLANS)), key=lambda i: report["screen"][i]["bits"])
    report["order"] = ids
    price(w, cache, packet, report, ids, builds)
    report["total"] = elapsed(start)
    path.write_text(json.dumps(report, indent=2) + "\n")


def price(w, cache, packet, report, ids, builds):
    best = min(
        (r["total"] for c in report["full"] for r in c["images"]), default=571240
    )
    for i in ids:
        t = clock()
        shared.measure(w, cache, synth(*PLANS[i]), shared.N, builds)
        trace = sha256((w / "forecast").read_bytes()).hexdigest()
        if i == 0:
            check(
                trace
                == "afb6c7ab61b23c9c1dcf9a5530fd0f3fd14be9cda2289688670d1c45cee33048"
            )

        case = dict(index=i, trace=trace, training=elapsed(t), images=[])
        for tr in (False, True):
            t = clock()
            elf, row = shared.link(w, packet, tr)
            if i == 0 and tr:
                check(row["sha"] == PIN)
            row["cost"] = elapsed(t)
            case["images"].append(row)
            print("link", i, tr, row["main"], row["total"], flush=True)
            if row["total"] < best:
                best = row["total"]
                report["winner"] = [i, tr]
                (w / "winner.run").write_bytes(elf)
                (w / "winner.run").chmod(0o700)
                shutil.copy(w / "forecast", w / "best-forecast")
        report["full"].append(case)
        (w / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    benchmark(*(Path(s).resolve() for s in sys.argv[1:]))
