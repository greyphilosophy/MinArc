"""Check saved aggregate witnesses without the private Calgary files."""
import json
import math
from pathlib import Path

from .envelope import FIXED, HERE, MENU, TEACHERS, certificate, ceil_bytes, jobs, physical_jobs, r


def validate(report):
    teacher = TEACHERS[report["trace"]]
    records = report["rows"]
    fixed = report["reader"]
    r.check(report["teacher"] == teacher["name"])
    r.check(report["target"] == 569632 and report["packed_floor"] == 0)
    r.check(report["fixed"] == FIXED and fixed["header"] == 10 and fixed["fixed"] == FIXED)
    r.check([(x["grid"], x["width"]) for x in records] == MENU)
    r.check(list(jobs(records, report["target"])) == report["jobs"])
    r.check(fixed["total"] == FIXED + fixed["header"] + fixed["packed"] + teacher["main"])
    r.check(len(fixed["sha"]) == 64 and len(fixed["prefix_sha"]) == 64)
    if "native" in fixed:
        replay = fixed["native"]
        r.check(replay["sha"] == fixed["sha"] and replay["status"] == 0)
        r.check(replay["exact"] and replay["files"] == 14 and replay["size"] == 3141622)
        r.check(replay["output"] == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124")
    if "replay" in report:
        replay = report["replay"]
        r.check(replay["trace_assisted"] and not replay["native"])
        cases = ["control", "dense", "sparse"] if "single" in report else ["control"]
        r.check([x["name"] for x in replay["cases"]] == cases)
        for case in replay["cases"]:
            r.check(case["exact"] and case["files"] == 14 and case["size"] == 3141622)
            r.check(case["output"] == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124")
    overhead = fixed["packed"] + fixed["header"]
    r.check(not list(physical_jobs(records, teacher["total"], FIXED + overhead)))
    for x, size in zip(records, report["audit"]["main"], strict=True):
        r.check(0 <= x["best"] <= x["base"] and ceil_bytes(x["best"]) <= size)
        r.check(0 <= x["largest"] <= 24*(1<<24))
        r.check(x["budget"] == (report["target"] - 1 - FIXED)*134217728 + 1)
        start = 1
        for lo, hi in sorted([b[:2] for b in x["proof"]] + x["unresolved"]):
            r.check(lo == start and lo <= hi)
            start = hi + 1
        for lo, hi, d, t, e in x["proof"]:
            r.check(hi * 2**d <= x["width"])
            r.check(0 <= e <= lo*((15+4*d)*4194304 - t) and t >= 0)
        r.check(start == x["width"]+1)
        expected = [i for lo, hi in x["unresolved"] for i in range(lo,hi+1)]
        r.check([p[0] for p in x["points"]] == expected)
        for k, gain, price, replay in x["points"]:
            count = math.comb(x["width"], k)*15**k
            r.check(price == ((count-1).bit_length()+7)//8)
            r.check(0 <= gain <= min(x["largest"]*k, x["base"]-x["best"]))
            r.check(replay == (ceil_bytes(x["base"]-gain)+price < teacher["main"]))
    required = {(x["grid"], x["width"], k) for x in records
                for k, _, _, flag in x["points"] if flag}
    measured = set()
    proof = certificate(records, FIXED + overhead, teacher["total"])
    for trial in report.get("single", {}).get("trials", []):
        g, n, index, weight, charge, price, actual = trial
        r.check(0 <= index < n and -8 <= weight <= 7 and weight != 0)
        r.check(price == ((15*n-1).bit_length()+7)//8)
        r.check(ceil_bytes(charge)+price < teacher["main"] <= actual+price)
        measured.add((g,n,1))
        proof += (f"example : {teacher['main']} ≤ ({actual}:Nat)+{price} := by decide\n")
    r.check(measured == required)
    if "inline" in report:
        inline = report["inline"]
        r.check([inline["trial"]] == report["single"]["trials"])
        r.check([row["columns"] for row in inline["rows"]] == [True, False])
        for row in inline["rows"]:
            r.check(row["main"] == inline["trial"][-1])
            r.check(row["total"] == row["main"] + FIXED + row["packed"])
            r.check(row["total"] >= teacher["total"])
            proof += (f"example : {teacher['total']} ≤ ({row['main']}:Nat) + "
                      f"{FIXED} + {row['packed']} := by decide\n")
    return proof


if __name__ == "__main__":
    import subprocess
    import sys
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for name in sys.argv[1:]:
            report = json.loads((HERE / name).read_text())
            checker = Path(tmp) / "Saved.lean"
            checker.write_text(validate(report))
            subprocess.run(["lean", "-DwarningAsError=true", checker], check=True)
