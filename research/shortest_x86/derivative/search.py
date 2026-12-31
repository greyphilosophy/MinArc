"""Joint causal correction search on the signed-off plan 23 checkpoint."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from ..sharing import run as shared
from .grouping import discover
from ..architecture.graph import once
from ..positional.bench import clock, elapsed
from ..positional.search import check, sha256

HERE = Path(__file__).resolve().parent
X = HERE.parent
PIN = "0fd507cecf2ec2902b5c21814238b046a96fe334e8a1005fc216c463cfdded6c"
ORDER = shared.cluster(json.loads((X / "sharing/gradient.json").read_text()))
BASE = shared.generate(ORDER, 1, "recent", False, 256)
PROJECT = """float projected[]={features[0]+(1.0f)*features[16],features[16]+(0.5f)*features[0],features[0]+(-1.0f)*features[7]};
for(int i=0;i<3;i++){float z=projected[i];features[17+i]=(__builtin_fabsf(z)*features[15])*.25f;}
"""
# Numbering is stable for the measured ledger.
PLANS = [
    ("recent", False, False, "none"),
    ("recent", True, False, "none"),
    ("recent", False, True, "none"),
    ("recent", True, True, "none"),
    ("recent", False, False, "lag"),
    ("recent", False, False, "mean"),
    ("recent", True, False, "mean"),
    ("pair", False, False, "none"),
    ("pair", True, False, "none"),
    ("pair", False, True, "lag"),
    ("seven", False, False, "none"),
    ("seven", True, False, "none"),
    ("seven", False, True, "none"),
    ("seven", True, True, "mean"),
    ("group", False, False, "none"),
    ("group", True, False, "none"),
    ("group", True, True, "lag"),
    ("group", True, False, "mean"),
]


def synth(route, project, derivative, residual, word):
    check((route, project, derivative, residual) in PLANS)
    s = BASE
    if project:
        s = s.replace("Channels=INPUTS+2;", "Channels=INPUTS+4;")
        line = next(l for l in s.splitlines() if "features[17]=" in l)
        s = once(s, line, PROJECT.rstrip())
    if residual != "none":
        # Feed the last signed surprise or a running signed mean to the
        # constant-bias channel. Both are known before the next forecast.
        s = once(s, "U fails=0", "float past; U fails=0")
        s = once(s, "features[14]=1;", "features[14]=1+past;")
        rule = "past=y-finalP;" if residual == "lag" else "past+=(y-finalP-past)*.125f;"
        s = once(s, "fails=2*fails", rule + "fails=2*fails")
    if route == "group":
        check(0 <= word < 65536)
        key = f"({word}u>>(2*(fails&7)))&3"
        if not derivative:
            s = once(s, "correction[8][16]", "correction[4][16]")
            return once(s, "active=correction[fails&7]", f"active=correction[{key}]")
    if route == "recent" and not derivative:
        return s
    keys = {
        "group": [f"({word}u>>(2*(fails&7)))&3"],
        "recent": ["fails&7"],
        "pair": ["0", "1+(fails&7)"],
        "seven": [
            "0",
            "file",
            "prefix",
            "hist&255",
            "fails&63",
            "order&255",
            "lg*8+(31-__builtin_clz(prefix))",
        ],
    }[route]
    banks = len(keys)
    stride = 256 if banks == 7 else 9
    s = once(
        s,
        "correction[8][16],*active,finalP;",
        f"correction[{banks*stride}][16],*bank[{banks}],slope[16],finalP;",
    )
    # Preserve the pre-update partial of the unclipped second-stage logit.
    # Bank rows occupy disjoint ranges. The first two-bank key is constant.
    assign = "U keys[]={" + ",".join(keys) + "};"
    assign += f"for(int b=0;b<{banks};b++)bank[b]=correction[b*{stride}+keys[b]];"
    assign += (
        f"for(int i=0;i<16;i++){{float a=0;for(int b=0;b<{banks};b++)a+=bank[b][i];"
    )
    assign += ("slope[i]=1+a;" if derivative else "") + "z+=a*hidden[i];}"
    s = once(
        s,
        "active=correction[fails&7];for(int i=0;i<16;i++)z+=active[i]*hidden[i];",
        assign,
    )
    rate = {1: "0.00390625f", 2: "0.001953125f", 7: "0.0009765625f"}[banks]
    s = once(
        s,
        "for(int i=0;i<16;i++)active[i]+=(y-finalP)*0.00390625f*hidden[i];",
        f"for(int b=0;b<{banks};b++)for(int i=0;i<16;i++)bank[b][i]+=(y-finalP)*{rate}*hidden[i];",
    )
    if derivative:
        s = once(s, "float(y)-prob", "float(y)-finalP")
        s = once(s, "float step=e;", "float step=e*slope[j];")
    return s


def setup(w, cache, control, cal):
    sys.path.insert(0, str(X / "classes"))
    from branch_search import CACHE, ir

    for name, expected in CACHE.items():
        with (cache / name).open("rb") as f:
            check(hashlib.file_digest(f, "sha256").hexdigest() == expected)
    check(sha256(ir.corpus(cal)).hexdigest() == ir.TARGET)
    blob = control.read_bytes()
    check(sha256(blob).hexdigest() == PIN)
    inner = shared.handoff(blob)
    packet = inner[-(42581 + 496323 + 4573 + 18253) :]
    shared.reader_inputs(w)
    (w / "side").write_bytes(packet[-22826:-18253])
    subprocess.run(
        ["g++", "-O3", "-I", w, X / "precision/trace.cpp", "-o", w / "trace"],
        check=True,
    )
    return packet


def benchmark(w, cache, control, cal):
    start = clock()
    w.mkdir()
    packet = setup(w, cache, control, cal)
    report = dict(setup=elapsed(start), screen=[], full=[])
    report["groups"] = discover(w, cache, BASE)
    path = w / "report.json"
    for i, plan in enumerate(PLANS):
        t = clock()
        model = synth(*plan, report["groups"]["word"])
        score = shared.measure(w, cache, model, 262144)[0]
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
    price(w, cache, packet, report, ids)
    report["total"] = elapsed(start)
    path.write_text(json.dumps(report, indent=2) + "\n")


def price(w, cache, packet, report, ids):
    best = min(
        (r["total"] for c in report["full"] for r in c["images"]), default=571240
    )
    for i in ids:
        t = clock()
        shared.measure(w, cache, synth(*PLANS[i], report["groups"]["word"]), shared.N)
        trace = sha256((w / "forecast").read_bytes()).hexdigest()
        if i == 0:
            check(
                trace
                == "020066765964a210a07a667b350a0733a27eac9a107efb09a465c1b79752c0d6"
            )
            check((w / "main").read_bytes() == packet[42581:-22826])
        case = dict(index=i, trace=trace, training=elapsed(t), images=[])
        for tr in (False, True):
            t = clock()
            elf, row = shared.link(w, packet, tr)
            if i == 0 and not tr:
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
