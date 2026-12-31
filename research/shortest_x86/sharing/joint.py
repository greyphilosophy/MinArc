"""Cross gradient role ordering and miss routing with seven shared rows."""

import json, sys, itertools
from pathlib import Path
from . import run as r

sys.path.insert(0, str(r.X / "architecture"))
from seven import emit
from graph import once


def plans():
    return [(0, 0, 0), (0, 2, 128)] + list(
        itertools.product([1, 2], [1, 2], [128, 256])
    )


def model(order, p):
    mode, stride, step = p
    if not stride:
        return r.generate(order, 1, "recent", False, 256)
    src = emit(r.EXPERT, (stride, 1, step))
    if mode:
        fields = src.split("U idx[]={")[1].split("};")[0]
        mask = sum(((15387 >> old) & 1) << j for j, old in enumerate(order))
        src = once(src, fields, ",".join(fields.split(",")[i] for i in order))
        src = once(src, "15387>>j", f"{mask}>>j")
    if mode == 2:
        # Use the otherwise unused residual slots of the eight reserved rows.
        # Save the selected pointer after all upstream forecasts and restore
        # it before the upstream weight update.
        src = once(src, "float hidden[16];", "float hidden[16],*saved;")
        src = once(
            src,
            "for(int j=0;j<7;j++){",
            "saved=rows[0];rows[0]=weights[24000+(fails&7)];for(int j=0;j<7;j++){",
        )
        src = once(
            src, "float e=(float(y)-prob)", "rows[0]=saved;float e=(float(y)-prob)"
        )
    return src + "\n#ifdef CACHED_PPM\n#define finalP prob\n#endif\n"


def bench(w, cache, control, corpus):
    w.mkdir()
    start = r.clock()
    packet, _ = r.setup(w, cache, control, corpus)
    _, grad = r.measure(w, cache, r.BASE, 262144)
    order = r.cluster(grad)
    r.check(order == r.cluster(json.loads((r.HERE / "gradient.json").read_text())))
    rows = []
    for p in plans():
        src = model(order, p)
        score, _ = r.measure(w, cache, src, 262144)
        rows.append(
            dict(plan=p, score=score, source=r.sha256(src.encode()).hexdigest())
        )
        print(p, score, flush=True)
    result = dict(order=order, rows=rows, screen=r.elapsed(start), full=[])
    best = 10**9
    for i in sorted(range(len(rows)), key=lambda i: rows[i]["score"]):
        t = r.clock()
        r.measure(w, cache, model(order, plans()[i]), r.N)
        case = dict(
            index=i,
            trace=r.sha256((w / "forecast").read_bytes()).hexdigest(),
            training=r.elapsed(t),
            images=[],
        )
        for tr in (False, True):
            t = r.clock()
            elf, x = r.link(w, packet, tr)
            x["cost"] = r.elapsed(t)
            case["images"].append(x)
            print(i, tr, x["total"], flush=True)
            if len(elf) < best:
                best = len(elf)
                result["winner"] = [i, tr]
                (w / "winner.run").write_bytes(elf)
        result["full"].append(case)
        result["cost"] = r.elapsed(start)
        (w / "joint.json").write_text(json.dumps(result, indent=2) + "\n")
    from replay import verify

    v = verify(w / "winner.run", corpus, r.X / "rate_synthesis/calgary.sha256")
    (w / "joint_native.json").write_text(json.dumps(v, indent=2) + "\n")

    (w / "JointLedger.lean").write_text(ledger(result))
    return audit(result, v)


def ledger(data):
    images = [
        (f["index"], int(x["transpose"]), x)
        for f in sorted(data["full"], key=lambda a: a["index"])
        for x in f["images"]
    ]
    best = min(images, key=lambda a: a[2]["total"])

    def bit(mask, i):
        return (mask >> i) & 1

    mask = sum(bit(15387, j) << i for i, j in enumerate(data["order"]))
    grid = ",\n ".join(
        f"({i},{t},price {x['main']} {x['packed']})" for i, t, x in images
    )
    return f"""import Joint
open Joint
theorem generated : {[tuple(x['plan']) for x in data['rows']]} = space ∧
    {data['order']} = role := by decide

theorem rateBits : (List.range 16).map (fun i => ({mask} / 2^i) % 2) =
    role.map (fun j => (15387 / 2^j) % 2) := by decide

def prices : List (Nat × Nat × Nat) := [
 {grid}]

theorem complete : prices.map (fun x => (x.1,x.2.1)) =
    (List.range space.length).flatMap (fun i => [(i,0),(i,1)]) := by decide

theorem minimum : ({best[0]},{best[1]},{best[2]['total']}) ∈ prices ∧
    prices.all (fun x => decide ({best[2]['total']} ≤ x.2.2)) = true := by decide
"""


def audit(data, n):
    from replay import TARGET, FILES

    order = r.cluster(json.loads((r.HERE / "gradient.json").read_text()))
    r.check(order == data["order"])
    for p, row in zip(plans(), data["rows"], strict=True):
        r.check(
            tuple(row["plan"]) == p
            and row["source"] == r.sha256(model(order, p).encode()).hexdigest()
            and 0 < row["score"] < 262144
        )
    ids = sorted(range(len(plans())), key=lambda i: data["rows"][i]["score"])
    r.check(ids == [f["index"] for f in data["full"]])
    choices = []
    for f in data["full"]:
        i = f["index"]
        a, b = f["images"]
        r.check(a["main"] == b["main"] and not a["transpose"] and b["transpose"])
        for x in (a, b):
            r.check(x["total"] == 1080 + 37781 + 4573 + 18249 + x["main"] + x["packed"])
            choices.append((i, x))
    i, x = min(choices, key=lambda z: z[1]["total"])
    r.check(
        [i, x["transpose"]] == data["winner"]
        and x["sha"] == n["elf"]
        and x["total"] == n["size"]
    )
    r.check(
        n["mode"] == "native"
        and n["exact"] is True
        and n["replay"]["returncode"] == 0
        and n["output"] == n["reference"] == TARGET
    )
    off = 0
    for name, f, line in zip(
        FILES,
        n["files"],
        (r.X / "rate_synthesis/calgary.sha256").read_text().splitlines(),
        strict=True,
    ):
        r.check(
            name == f["name"]
            and [f["sha256"], name] == line.split()
            and f["offset"] == off
        )
        off += f["size"]
    r.check(off == n["bytes"] == 3141622)
    return dict(index=i, size=x["total"], bytes=off, sha=x["sha"])


def published():
    data = json.loads((r.HERE / "joint.json").read_text())
    n = json.loads((r.HERE / "joint_native.json").read_text())
    r.check(ledger(data) == (r.HERE / "JointLedger.lean").read_text())
    return audit(data, n)


if __name__ == "__main__":
    bench(*(Path(p).resolve() for p in sys.argv[1:]))
