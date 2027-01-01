"""Causal expert grammar for the shared x86-64 Calgary reader."""
import json
import resource
import shutil

from .run import HERE, N, check, clock, elapsed, generate, link, measure, setup, sha256

PLANS = ("control", "ppm", "word", "capacity", "transfer", "joint")


def edit(src, old, new):
    check(src.count(old) == 1)
    return src.replace(old, new)


def synthesize(plan):
    check(plan in PLANS)
    seed = json.loads((HERE / "report.json").read_text())["rows"][23]
    src = generate(*seed["plan"][1:])
    check(sha256(src.encode()).hexdigest() == seed["source"])
    if plan in ("ppm", "joint"):
        # Route by absolute PPM log odds and the last two teacher misses.
        src = edit(src, "active=correction[fails&7]",
                   "active=correction[(fails&3)+4*(__builtin_fabsf(features[16]+base)>4.f)]")
    if plan in ("word", "joint"):
        # A recurrent token hash selects a learned next-prefix distribution.
        # f[7] is the leading-one prefix. Update only after a completed byte.
        src = src.replace("weights[24064]", "weights[32768]")
        src = edit(src, "U fails=0", "U token=0,last=0,partial=0; U fails=0")
        src = edit(src, "U idx[]={", "partial=prefix; U idx[]={")
        src = edit(src, "14592+((hist>>8)&255)",
                   "24576+((last*257+prefix)&8191)")
        src = edit(src, "hist=2*hist+y;", """hist=2*hist+y;
        if(partial>=128){
            U c=(hist&255)|32;
            if(c-97<26)token=33*token+c;
            else if(token){last=token;token=0;}
        }""")
    if plan in ("capacity", "joint"):
        # Skip the recurrent history bank on an easy run. Preserve rate indices.
        src = edit(src, "U fails=0", "int used; U fails=0")
        src = edit(src, "float z=0;", "used=(fails&7)?16:12; float z=0;")
        src = edit(src, "j<LAYERS;j++){\n            auto", "j<used;j++){\n            auto")
        src = edit(src, "j<LAYERS;j++){\n            float step", "j<used;j++){\n            float step")
        src = edit(src, "i<16;i++)z+=", "i<used;i++)z+=")
        src = edit(src, "i<16;i++)active", "i<used;i++)active")
    if plan in ("transfer", "joint"):
        src = edit(src, "4096+prefix*16+(file&15)", "4096+prefix*2+(file>=10)")
    return src


def bench(w, corpus, control, cache):
    start = clock()
    w.mkdir()
    packet, _ = setup(w, cache, control, corpus)
    report = dict(setup=elapsed(start), rows=[])
    for plan in PLANS:
        t = clock()
        src = synthesize(plan)
        loss, _ = measure(w, cache, src, 262144)
        report["rows"].append(dict(plan=plan, bits=loss, screen=elapsed(t),
                                   source=sha256(src.encode()).hexdigest()))
        print(plan, loss, flush=True)
    best = None
    for row in sorted(report["rows"], key=lambda r: r["bits"]):
        t = clock()
        measure(w, cache, synthesize(row["plan"]), N)
        row["trace"] = sha256((w / "forecast").read_bytes()).hexdigest()
        row["full"] = elapsed(t)
        row["images"] = []
        for columns in (False, True):
            t = clock()
            elf, meta = link(w, packet, columns)
            meta["timing"] = elapsed(t)
            row["images"].append(meta)
            print(row["plan"], columns, len(elf), flush=True)
            if best is None or len(elf) < best:
                best = len(elf)
                report["winner"] = meta["sha"]
                (w / "winner.run").write_bytes(elf)
                (w / "winner.run").chmod(0o700)
                shutil.copy(w / "forecast", w / "best-forecast")
        report["elapsed"] = elapsed(start)
        report["peak_child_KiB"] = resource.getrusage(-1).ru_maxrss
        (w / "experts.json").write_text(json.dumps(report, indent=2) + "\n")


def audit(report):
    rows = report["rows"]
    check([row["plan"] for row in rows] == list(PLANS))
    images = []
    for row in sorted(rows, key=lambda r: r["bits"]):
        check(0 < row["bits"] < 1e8)
        check(row["source"] == sha256(synthesize(row["plan"]).encode()).hexdigest())
        check(len(bytes.fromhex(row["trace"])) == 32)
        pair = row["images"]
        check([x["transpose"] for x in pair] == [False, True])
        check(pair[0]["main"] == pair[1]["main"])
        for item in pair:
            check(item["main"] > 0 and item["packed"] > 0)
            check(item["total"] == 61683 + item["main"] + item["packed"])
            for field in ("sha", "inner"):
                check(len(bytes.fromhex(item[field])) == 32)
            images.append(item)
    check(rows[0]["images"][0]["sha"] ==
          "0fd507cecf2ec2902b5c21814238b046a96fe334e8a1005fc216c463cfdded6c")
    best = min(images, key=lambda x: x["total"])
    check(report["winner"] == best["sha"])
    return best


def certificate(report):
    best = audit(report)
    prices = [(i["main"], i["packed"]) for r in report["rows"] for i in r["images"]]
    return f"""import Experts
open CausalExperts

def prices : List (Nat × Nat) := {prices}

theorem measured_minimum : prices.length = 12 ∧
    {best['total']} ∈ prices.map cost ∧
    prices.all (fun p => decide ({best['total']} ≤ cost p)) = true := by decide +kernel
"""


def replay(w, corpus, native):
    """Run only a pinned winner. Record unsuccessful native attempts too."""
    import subprocess
    import sys
    import tempfile

    from .run import X, decoder, handoff, image, reader_inputs

    started = clock()
    sys.path.insert(0, str(X / "classes"))
    from verify_native import corpus as reference

    target = reference(corpus)
    report = json.loads((HERE / "experts.json").read_text())
    best = audit(report)
    blob = (w / "winner.run").read_bytes()
    check(len(blob) == best["total"] and sha256(blob).hexdigest() == best["sha"])
    with tempfile.TemporaryDirectory() as td:
        from pathlib import Path
        root = Path(td)
        if native:
            path = root / "winner.run"
            path.write_bytes(blob)
            path.chmod(0o700)
        else:
            row = next(r for r in report["rows"] if best in r["images"])
            inner = handoff(blob)
            check(sha256(inner).hexdigest() == best["inner"])
            reader_inputs(root)
            shutil.copy(w / "best-forecast", root / "forecast")
            check(sha256((root / "forecast").read_bytes()).hexdigest() == row["trace"])
            (root / "adaptive_expert.h").write_text(synthesize(row["plan"]))
            src = decoder(root, best["main"], best["transpose"])
            packet = inner[-(42581 + best["main"] + 22826):]
            check(image(root, src, packet) == inner)
            image(root, src, packet, True)
            path = root / "image"
        proc = subprocess.run([path], cwd=root, env={}, stdin=subprocess.DEVNULL,
                              capture_output=True)
    receipt = dict(native=native, sha=best["sha"], status=proc.returncode,
                   size=len(proc.stdout), output=sha256(proc.stdout).hexdigest(),
                   exact=proc.returncode == 0 and not proc.stderr and proc.stdout == target,
                   cost=elapsed(started), peak_KiB=resource.getrusage(-1).ru_maxrss)
    path = w / ("experts-native.json" if native else "experts-cached.json")
    path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(receipt, flush=True)
    check(receipt["exact"])
