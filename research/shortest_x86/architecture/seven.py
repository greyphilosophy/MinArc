"""Discover seven-bank residuals using the upstream dispatch and row storage."""

import itertools, json, os, shutil, subprocess as sp
from graph import compile_graph, once
from runner import ROOT, SEED, RS, P, need, clock, elapsed, run, sha
from pack import build
import replay


def plans():
    return list(itertools.product([1, 2], [0, 1], [512, 256, 128]))


def emit(src, p):
    stride, feedback, den = p
    need(tuple(p) in plans(), "plan")
    s = compile_graph(src, (4, 0, 1))
    s = once(s, "D=Channels;", "D=Channels+16;")
    s = once(s, "correction[7][256][16],*banks[7],finalP;", "finalP;")
    routes = s[s.index("U routes[]=") : s.index("for(int i=0;i<16;i++)z+=banks")]
    s = once(s, routes, "for(int j=0;j<7;j++){")
    s = s.replace("banks[j][i]", f"rows[j*{stride}][Channels+i]")
    s = once(s, "0.00390625f", f"(1.f/{den})")
    if feedback:
        # One shared activation and error, recomputed after the residual.
        a = s.index("for(int j=0;j<7;j++){")
        b = s.index("z=z>8?", a)
        loop = s[a:b]
        s = (
            s[: s.index("z=z>8?")]
            + loop
            + s[s.index("z=z>8?") : a]
            + s[s.index("U v=U(finalP") :]
        )
        s = s.replace("hidden[16],finalP", "hidden[16]").replace("finalP", "prob")
    return s


def screen(cache, seed):
    t = clock()
    from runner import prefix_scores

    scores = [x["bits"] for x in prefix_scores(cache, seed, plans(), emit)]
    return scores, elapsed(t)


def full(cache, seed, photo, corpus, scores):
    rows = []
    for i in sorted(range(len(scores)), key=scores.__getitem__):
        d = P(str(i))
        start = clock()
        with (d / "trace").open("wb") as out:
            sp.run(
                ["./predict", cache / "signals", cache / "levels", "18022496"],
                cwd=d,
                stdout=out,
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
        forecast = elapsed(start)
        row = build(seed, d, (d / "mapstream").read_bytes(), photo.read_bytes(), 2)
        v = replay.verify(d / "2/winner", corpus, RS / "calgary.sha256", d / "2/inner")
        need(
            v["elf"] == row["sha"] and v["handoff"]["inner_sha256"] == row["inner"],
            "loader",
        )
        row.update(
            plan=plans()[i],
            id=i,
            observed=v["handoff"]["inner_sha256"],
            forecast=forecast,
            stage=elapsed(start),
        )
        rows.append(row)
        P("rows.json").write_text(json.dumps(rows, indent=2))
        (d / "trace").unlink()
    return rows, [round(sum(a), 6) for a in zip(*(r["stage"] for r in rows))]


def shorten(rows, corpus):
    import sys

    sys.path.insert(0, str(ROOT.parent / "classes"))
    from branch_search import positional

    start = clock()
    for r in rows:
        d = P(r["name"])
        base = (d / "winner").read_bytes()
        need(sha(base) == r["sha"], "base")
        elf = positional(base)
        need(len(elf) == len(base) - 6, "loader width")
        (d / "compact").write_bytes(elf)
        v = replay.verify(d / "compact", corpus, RS / "calgary.sha256", d / "inner")
        need(
            v["elf"] == sha(elf) and v["handoff"]["inner_sha256"] == r["inner"],
            "compact handoff",
        )
        r.update(compact=sha(elf), size=len(elf), expanded=v["handoff"]["inner_sha256"])
    return elapsed(start)


def finish(corpus, setup, scores, st, rows, ft, picture):
    timings = dict(
        setup=setup, screen=st, picture=picture, build=ft, compact=shorten(rows, corpus)
    )
    win = min(rows, key=lambda r: r["size"])
    result = dict(rows=rows, scores=scores, cost=timings, winner=win["id"])
    P("seven.json").write_text(json.dumps(result, indent=2) + "\n")
    receipt = replay.verify(P(win["name"]) / "compact", corpus, RS / "calgary.sha256")
    P("seven_native.json").write_text(json.dumps(receipt, indent=2) + "\n")
    P("SevenLedger.lean").write_text(ledger(result))
    return audit(result, receipt)


def benchmark(control, corpus, cache, work):
    from prepare import bootstrap
    from runner import make_picture

    control, corpus, cache = [p.resolve(strict=True) for p in (control, corpus, cache)]
    work.mkdir()
    old = P.cwd()
    try:
        os.chdir(work)
        setup = bootstrap(control, corpus, cache)
        scores, st = screen(cache, P("seed"))
        photo = make_picture(corpus)
        rows, ft = full(cache, P("seed"), photo, corpus, scores)
        return finish(
            corpus,
            setup,
            scores,
            st,
            rows,
            ft,
            json.loads(P("picture/time.json").read_text()),
        )
    finally:
        os.chdir(old)


def ledger(r):
    table = (
        lambda xs: "[\n  "
        + ",\n  ".join("(" + ", ".join(map(str, x)) + ")" for x in xs)
        + "]"
    )
    rows = sorted(r["rows"], key=lambda x: x["id"])
    win = rows[r["winner"]]
    return f"""import Seven
open Seven
namespace SevenLedger
theorem enumeration : {table(x['plan'] for x in rows)} = space := by decide

def scores : List Nat := {r['scores']}
def order : List Nat := {[x['id'] for x in r['rows']]}
theorem screen : order.length = space.length ∧ order.Nodup ∧
    order.all (fun i => decide (i < space.length)) = true ∧
    (order.map (fun i => scores[i]!)).Pairwise (· ≤ ·) := by decide

def grid : List (Nat × Nat × Nat) :=
  {table((x['id'],l,f"price {x['main']} {x['packed']} {l}") for x in rows for l in (1086,1080))}

theorem coverage : grid.map (fun x => (x.1,x.2.1)) =
    (List.range space.length).flatMap (fun i => [(i,1086),(i,1080)]) := by decide

theorem minimum : ({win['id']},1080,{win['size']}) ∈ grid ∧
    grid.all (fun x => decide ({win['size']} ≤ x.2.2)) = true ∧
    {win['size']} < 571259 := by decide
end SevenLedger
"""


def audit(r, n):
    from audit import total_time

    rows, scores = r["rows"], r["scores"]
    need(
        len(scores) == len(plans()) and all(type(x) is int and x > 0 for x in scores),
        "scores",
    )
    need(
        [x["id"] for x in rows] == sorted(range(len(plans())), key=scores.__getitem__),
        "grid",
    )
    for x in rows:
        i = x["id"]
        need(tuple(x["plan"]) == plans()[i] and x["name"] == f"{i}/2", "plan")
        need(x["inner"] == x["observed"] == x["expanded"], "handoffs")
        for k in ("inner", "trace", "compact", "sha"):
            need(len(bytes.fromhex(x[k])) == 32, k)
        need(
            x["pic"] == 18253
            and x["size"]
            == x["total"] - 6
            == 1080 + 37781 + 4573 + 18249 + x["main"] + x["packed"],
            "price",
        )
    w = min(rows, key=lambda x: x["size"])
    need(w["id"] == r["winner"] and w["compact"] == n["elf"], "winner")
    if n["mode"] == "trace":
        need(n["trace"] == w["trace"] and n["output"] == replay.TARGET, "trace")
        offset = n["size"]
        need(offset == 3141622, "length")
        _, a, b = total_time({"trace": n["cost"]})
        cpu = a + b
    else:
        need(
            w["id"] == r["winner"] and w["compact"] == n["elf"] and w["size"] == n["size"],
            "winner",
        )
        need(
            n["mode"] == "native"
            and n["exact"] is True
            and n["replay"]["returncode"] == 0
            and n["output"] == n["reference"] == replay.TARGET,
            "native",
        )
        offset = 0
        manifest = (RS / "calgary.sha256").read_text().splitlines()
        for x, name, line in zip(n["files"], replay.FILES, manifest, strict=True):
            need(
                [x["sha256"], x["name"]] == line.split()
                and name == x["name"]
                and x["offset"] == offset
                and x["size"] > 0,
                "file",
            )
            offset += x["size"]
        need(offset == n["bytes"] == 3141622, "output")
        cpu = n["total"]["cpu_s"]
    wall, u, s = total_time(r["cost"])
    return dict(
        id=w["id"],
        plan=w["plan"],
        size=w["size"],
        saved=571259 - w["size"],
        exact=offset,
        search_cpu_s=round(u + s, 6),
        search_wall_s=round(wall, 6),
        verification=n["mode"], replay_cpu_s=cpu,
    )


def published():
    r = json.loads((ROOT / "seven.json").read_text())
    n = json.loads((ROOT / "seven_trace.json").read_text())
    result = audit(r, n)
    need(ledger(r) == (ROOT / "SevenLedger.lean").read_text(), "ledger")
    return result
