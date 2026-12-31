import sys, subprocess as sp, resource, time, hashlib, json, shutil
from pathlib import Path as P
from graph import graphs, compile_graph

ROOT = P(__file__).resolve().parent
X = ROOT.parent
SEED = X / "curvature/seed"
RS = X / "rate_synthesis"
sys.path.insert(0, str(RS))
import link


def clock():
    a, b = [resource.getrusage(i) for i in (0, -1)]
    return [time.monotonic(), a.ru_utime + b.ru_utime, a.ru_stime + b.ru_stime]


def elapsed(t):
    return [round(x - y, 6) for x, y in zip(clock(), t)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def run(d, *args, data=None):
    return sp.check_output(args, cwd=d, input=data, timeout=900)


def prefix_scores(cache, seed, plans, emit):
    src = (seed / "adaptive_expert.h").read_text()
    need(
        sha(src.encode())
        == "756aeab7969be0cdbed21d4017991198b050459b537ba05464eac206cfb376a2",
        "seed",
    )
    # Identical prefix for all graphs, score actual inclusive-interval bits.
    code = (SEED / "interval.h").read_text()
    P("score.cpp").write_text(code + """
int main(){Coder a;unsigned char s[4];while(fread(s,1,4,stdin)==4)
a.add(s[0]+256*s[1],s[3]);printf("%zu",8*a.data.size()+a.pending+a.count);}
""")
    run(".", "g++", "-O3", "score.cpp", "-o", "score")
    rows = []

    def evaluate(d, n):
        return run(d, "./predict", cache / "signals", cache / "levels", str(n))

    for i, plan in enumerate(plans):
        d = P(str(i))
        d.mkdir()
        (d / "adaptive_expert.h").write_text(emit(src, plan))
        run(
            d,
            "g++",
            "-O3",
            "-ffp-contract=off",
            "-I.",
            ROOT / "forecast.cpp",
            "-o",
            "predict",
        )
        tape = evaluate(d, 262144)
        need(len(tape) == 1048576, "short screen")
        rows.append(dict(id=i, plan=plan, bits=int(run(".", "./score", data=tape))))
    return rows


def screen(cache, seed):
    start = clock()
    rows = prefix_scores(cache, seed, graphs(), compile_graph)
    print(rows, flush=True)
    selected = [
        min((r for r in rows if r["plan"][0] == m), key=lambda r: r["bits"])["id"]
        for m in range(5)
    ]
    result = dict(rows=rows, selected=selected, screen=elapsed(start))
    P("screen.json").write_text(json.dumps(result, indent=2))
    return result


def make_picture(corpus):
    sys.path.insert(0, str(X / "relational"))
    import picture

    t = clock()
    picture.encode(P("picture"), (corpus / "pic").read_bytes(), (2, 20, 1))
    path = P("picture/stream")
    need(
        sha(path.read_bytes())
        == "f107bf07e4e043a9c4c5294750236be8952ecf9f201897346314e4b30b7ce377",
        "picture",
    )
    P("picture/time.json").write_text(json.dumps(elapsed(t)))
    return path


def benchmark(work, control, corpus, cache):
    import os
    from prepare import bootstrap
    import replay

    control, corpus, cache = [p.resolve(strict=True) for p in (control, corpus, cache)]
    work.mkdir()
    old = P.cwd()
    try:
        os.chdir(work)
        setup = bootstrap(control, corpus, cache)
        screened = screen(cache, P("seed"))
        photo = make_picture(corpus)
        report = complete(cache, corpus, screened, setup, photo)
        receipt = replay.verify(
            P(report["winner"]) / "winner", corpus, RS / "calgary.sha256"
        )
        P("native.json").write_text(json.dumps(receipt, indent=2) + "\n")
        from audit import audit, ledger

        P("Ledger.lean").write_text(ledger(report))
        return audit(report, receipt)
    finally:
        os.chdir(old)


def complete(cache, corpus, screened, setup, photo):
    """Exhaust the remaining plans after the shortlist to check for screen regret."""
    import replay
    from pack import build, CONTROL

    t = clock()
    seed = P("seed")
    rows = []
    times = {}
    ids = screened["selected"]
    for i in ids + [r["id"] for r in screened["rows"] if r["id"] not in ids]:
        d = P(str(i))
        start = clock()
        with (d / "trace").open("wb") as f:
            sp.run(
                ["./predict", cache / "signals", cache / "levels", "18022496"],
                cwd=d,
                stdout=f,
                check=True,
            )
        shutil.copy(seed / "side", d / "wrap")
        run(
            d,
            "g++",
            "-O3",
            "-DJUMPS",
            "-I",
            SEED,
            SEED / "fork_stream.cpp",
            "-o",
            "encode",
        )
        with (d / "trace").open("rb") as f:
            sp.run(["./encode"], cwd=d, stdin=f, check=True)
        if not i:
            need(
                sha((d / "trace").read_bytes())
                == "5691f24a82653a94aed08f32110d08b763e798400e24ebabadfe36e44d82a18d",
                "forecast",
            )
            need(
                sha((d / "mapstream").read_bytes())
                == "f24af697b960c372dcec3fd1dd6f68c17a81c3af1185fa1db18def77c3256ef5",
                "original main",
            )
        times[str(i)] = elapsed(start)
        for unit, picture in [
            (3, (seed / "packet").read_bytes()[-18275:]),
            (2, photo.read_bytes()),
        ]:
            row = build(seed, d, (d / "mapstream").read_bytes(), picture, unit)
            if not i and unit == 3:
                need(row["sha"] == CONTROL, "control")
            v = replay.verify(
                d / str(unit) / "winner",
                corpus,
                RS / "calgary.sha256",
                d / str(unit) / "inner",
            )
            need(
                v["elf"] == row["sha"] and v["handoff"]["inner_sha256"] == row["inner"],
                "handoff",
            )
            row["observed"] = row["inner"]
            rows.append(row)
        (d / "trace").unlink()
        P("prices.json").write_text(json.dumps(rows, indent=2))
    rows.sort(key=lambda x: (int(x["name"].split("/")[0]), -int(x["name"][-1])))
    packing = [
        round(x - sum(a[j] for a in times.values()), 6)
        for j, x in enumerate(elapsed(t))
    ]
    cost = dict(
        inputs=setup,
        screen=screened["screen"],
        picture=json.loads(P("picture/time.json").read_text()),
        forecast_and_interval=times,
        packing_and_handoffs=packing,
    )
    report = dict(
        screen=screened["rows"],
        selected=ids,
        prices=rows,
        cost=cost,
        winner=min(rows, key=lambda r: r["total"])["name"],
    )
    P("report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
