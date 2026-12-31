"""Audit training choices and reconstruct the alarm study from experiment logs."""

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CORPORA = ("Calgary", "Canterbury")
NAMES = ("policy", "refined", "signedrule")


def choose(rows):
    if len(rows) != 288:
        raise ValueError("incomplete refinement")
    signed = [r for r in rows if r[2] == "-1" and int(r[0]) < int(r[1])]
    return [min(group, key=lambda x: float(x[5]))[:5] for group in (rows, signed)]


def check(report):
    baseline = json.loads((HERE / "results.json").read_text())
    rows = [l.split() for l in report["trials"]]
    expected = [baseline["policy"], *choose(rows)]
    for name, rule in zip(NAMES, expected):
        if report[name]["parameters"] != rule:
            raise ValueError("training choice")
        for corpus in CORPORA:
            r = report[name][corpus]
            base = baseline[corpus]
            for key in ("fixed", "reference"):
                if r["bytes"][key] != base[key]["total"]:
                    raise ValueError("changed control")
            if r["reference"] != base["reference"]["alerts"]:
                raise ValueError("reference count")
            a, b, c = r["matches"]
            if not 0 <= a <= b <= c <= min(r["reference"], r["candidate"]):
                raise ValueError("invalid one-to-one overlap")
            if r["wire"] != [base["length"], r["bytes"]["learned"], r["candidate"]]:
                raise ValueError("wire mismatch")
            if r["body"] + 26 != r["bytes"]["learned"]:
                raise ValueError("metadata")
            if r["saved"] != r["bytes"]["reference"] - r["bytes"]["learned"]:
                raise ValueError("savings")


def collect(root):
    def lines(name):
        return (root / name).read_text().splitlines()

    out = {"trials": lines("refinement")}
    out["cpu_seconds"] = {
        k: float(lines(k + ".cost")[0].split()[1])
        for k in ("refinement", "overlap", "refined", "signed")
    }
    for j, (name, log) in enumerate(zip(NAMES, ("compare", "refined", "signed"))):
        out[name] = {"parameters": lines(name)[0].split()}
        wire = lines("wire.log" if j == 0 else name + ".wire")
        for i, corpus in enumerate(CORPORA):
            rows = [s.split() for s in lines(log + ".log")[4 * i + 1 : 4 * i + 4]]
            total = {r[0]: int(r[4]) + 4 for r in rows}
            _, label, ref, n, *matches = lines("overlap.log")[i * 3 + j].split()
            if label != name or ref != rows[1][3] or n != rows[2][3]:
                raise ValueError("alarm log mismatch")
            packet = root / ((name + "-" if j else "") + corpus + ".bin")
            if packet.stat().st_size != total["learned"]:
                raise ValueError("packet length")
            out[name][corpus] = dict(
                bytes=total,
                body=int(rows[2][1]),
                saved=total["reference"] - total["learned"],
                reference=int(ref),
                candidate=int(n),
                matches=list(map(int, matches)),
                wire=list(map(int, wire[2 * i].split())),
                wire_cpu=float(wire[2 * i + 1].split()[1]),
                sha256=hashlib.sha256(packet.read_bytes()).hexdigest(),
            )
    check(out)
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--select":
        rows = [s.split() for s in Path(sys.argv[2]).read_text().splitlines()]
        for name, selected in zip(NAMES[1:], choose(rows)):
            Path(name).write_text(" ".join(selected) + "\n")
    elif len(sys.argv) == 2:
        print(json.dumps(collect(Path(sys.argv[1])), indent=2))
    else:
        check(json.loads((HERE / "transfer.json").read_text()))
