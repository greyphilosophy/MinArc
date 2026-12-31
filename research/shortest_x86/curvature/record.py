"""Bind the arithmetic ledger to ELF, handoff, trace and replay receipts."""

from measure import ROOT, RS, P, digest, json
from prepare import BASE, INNER, need
from solve import plans, expert
import numpy as np
import re

TARGET = "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124"
ORDER = ["control", "transfer", "diagonal", "joint", "causal", "shared", "high"]
FIXED = 998 + 104 + 37781 + 4628 + 18275


def load(p):
    return P(p).read_text()


def select(rows):
    # Stable order retains the incumbent on ties.
    return min(rows, key=lambda r: r["total"])


def compare_derivatives():
    a = np.loadtxt("adjoint.txt")
    p = np.loadtxt("project.txt")
    need(a.shape == (32, 17) and p.shape == (4, 5), "matrix dimensions")
    s = load(RS / "out/tiematrix2/expert.h")
    masks = list(map(int, re.search(r"groups\[\]=\{([0-9,]+)\}", s)[1].split(",")))
    m = (np.array(masks) >> np.arange(16)[:, None]) & 1
    need(m.sum() == 59, "palette")
    g = np.array(
        [
            (a[:16] * (1 - m)).sum(),
            (a[:16] * m).sum(),
            a[16:].sum(),
            (a[16:] * (1 - 2 * m)).sum(),
        ]
    )
    error = float(max(abs(g - p[:, 0])))
    need(error < 1e-5, "tangent / adjoint disagreement")
    need(
        np.rint(p[:2, :3] * 1000).tolist()
        == [[1230288, 10028008, 865132], [-490732, 865132, 1396245]],
        "Lean coefficients",
    )
    return error


def collect():
    entries = []
    for name in ORDER:
        d = P(name)
        row = json.loads(load(d / "row.json"))
        elf = (d / "winner").read_bytes()
        inner = (d / "inner").read_bytes()
        tail = inner[row["front"] + 4800 :]
        need(len(elf) == row["total"] and digest(d / "winner") == row["sha"], "elf")
        need(digest(d / "inner") == row["inner"] and row["name"] == name, "inner")
        need(elf[1102:] == (d / "packed").read_bytes() + tail, "packet")
        need(elf[998:1102] == P("base").read_bytes()[998:1102], "mask")
        need(len(tail) == 37781 + row["main"] + 4628 + 18275, "tail")
        need(tail[37781:-22903] == (d / "mapstream").read_bytes(), "stream")
        need(
            tail[:37781] == P("base").read_bytes()[14229:52010]
            and tail[-22903:] == P("base").read_bytes()[-22903:],
            "unchanged streams",
        )
        need(row["packed"] == (d / "packed").stat().st_size, "packed")
        need(
            (d / "output").read_bytes()
            == b"".join(
                (P("corpus") / line.split()[1]).read_bytes()
                for line in load(RS / "calgary.sha256").splitlines()
            ),
            "reconstruction",
        )
        row["handoff"] = json.loads(load(d / "handoff.json"))["handoff"]["inner_sha256"]
        row["exact"] = json.loads(load(d / "exact.json"))
        row["expert"] = digest(d / "expert.h")
        entries.append(row)
    report = dict(
        rows=entries,
        winner=select(entries)["name"],
        adjoint_gap=compare_derivatives(),
        plans=json.loads(load("plans.json")),
    )
    verify(report)
    return report


def verify(r):
    rows = r["rows"]
    need([v["name"] for v in rows] == ORDER, "portfolio")
    need(rows[0]["sha"] == BASE and rows[0]["inner"] == INNER, "control")
    need(
        rows[0]["trace"]
        == "27c5abe94d560253e68dff5ee5fb05c9417c68e643a57085fc272de797ff4da1",
        "baseline trace",
    )
    for v in rows:
        need(v["total"] == v["main"] + v["packed"] + FIXED, "pricing")
        need(v["handoff"] == v["inner"], "handoff")
        need(
            v["exact"]
            == dict(trace=v["trace"], elf=v["sha"], size=3141622, output=TARGET),
            "trace",
        )
    need(r["winner"] == select(rows)["name"], "winner")
    need(abs(r["adjoint_gap"] - compare_derivatives()) < 1e-7, "derivatives")
    for generated, recorded, row in zip(plans(), r["plans"], rows[2:], strict=True):
        import hashlib

        need(generated["name"] == recorded["name"] == row["name"], "plan")
        need(generated["rates"] == recorded["rates"], "rate")
        need(np.allclose(generated["step"], recorded["step"]), "solve")
        need(
            abs(generated["predicted_bytes"] - recorded["predicted_bytes"]) < 1e-6,
            "prediction",
        )
        need(
            hashlib.sha256(expert(generated["rates"]).encode()).hexdigest()
            == row["expert"],
            "expert",
        )
    need(r["plans"][1]["rates"] == [19, 78, 19, 78], "joint optimum")
    need(rows[1]["expert"] == digest(RS / "out/tiematrix2/expert.h"), "transfer")
    need(rows[0]["expert"] == digest(ROOT / "seed/adaptive_expert.h"), "control")


def verify_native(r, n):
    winner = select(r["rows"])
    need(
        n["mode"] == "native"
        and n["elf"] == winner["sha"]
        and n["size"] == winner["total"],
        "native",
    )
    need(
        n["output"] == n["reference"] == TARGET
        and n["bytes"] == 3141622
        and n["exact"] is True,
        "exact",
    )
    need(n["replay"]["returncode"] == 0, "exit")
    need(
        [(f["sha256"], f["name"]) for f in n["files"]]
        == [tuple(x.split()) for x in load(RS / "calgary.sha256").splitlines()],
        "manifest",
    )
    offset = 0
    for f in n["files"]:
        need(offset == f["offset"], "file offset")
        offset += f["size"]
    need(offset == n["bytes"], "file total")


def certificate(r):
    def term(v):
        return '⟨"{}", {}, {}⟩'.format(v["name"], v["main"], v["packed"])

    win = select(r["rows"])
    terms = ",\n  ".join(map(term, r["rows"]))
    return f"""import Curvature
open Curvature
def rows : List Row := [
  {terms}]
def best : Row := {term(win)}
theorem smallest : Minimum rows best := by apply checked; decide
theorem size : total best = {win['total']} := by decide
theorem improvement : total best + {r['rows'][0]['total']-win['total']} =
    total {term(r['rows'][0])} := by decide
#print axioms smallest
#print axioms joint_optimal
"""


if __name__ == "__main__":
    import os

    os.chdir(ROOT / "evidence")
    r = json.loads(load("evidence.json"))
    verify(r)
    verify_native(r, json.loads(load("native.json")))
    need(certificate(r) == load(ROOT / "Ledger.lean"), "ledger")
    print("Checked archived measurements, derivatives, plans and native receipt.")
