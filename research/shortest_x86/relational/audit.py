"""Check receipts and regenerate the finite Lean price table without executing an ELF."""

from pathlib import Path
import json, sys
from picture import OPTIONS, ROOT

HERE = Path(__file__).resolve().parent


def require(ok, why):
    if not ok:
        raise ValueError(why)


def audit(report, native=None):
    rows = report["rows"]
    require(
        report["layout"]
        == [[1800, 25874, 8, 450, "big"], [256, 245639, 12, 96, 27, 67]],
        "layout",
    )
    expected = {f"b{i}_{m}" for i in range(len(OPTIONS)) for m in range(3)}
    require(
        len(rows) == len(expected) and {r["name"] for r in rows} == expected, "coverage"
    )
    require(len(report["sizes"]) == len(OPTIONS), "raster coverage")
    control = next(r for r in rows if r["name"] == "b0_0")
    require(
        control["sha"]
        == "183b88a7b83dac121c5ac428f3bfc51044ad1bc84d8435438b134a32bc5bd65a"
        and control["total"] == 571520,
        "control",
    )
    for r in rows:
        i, m = map(int, r["name"][1:].split("_"))
        require(
            r["pic"] == report["sizes"][i] and r["extra_bits"] == [0, 17960, 14368][m],
            "streams",
        )
        require(
            r["trace"]
            == "dbffca3eb80be72e0670a22bf9fa3cb844f4c0a0dd1e7756440de382120e10ae",
            "trace",
        )
        require(r["main"] == [496533, 496528, 496529][m], "main")
        require(
            998 + 104 + 37781 + 4628 + r["main"] + r["pic"] + r["packed"] == r["total"],
            "price",
        )
    best = min(rows, key=lambda r: r["total"])
    require(best["name"] == report["selected"], "selection")
    if native is not None:
        require(
            native["mode"] == "native"
            and native["exact"] is True
            and native["bytes"] == 3141622,
            "replay",
        )
        require(
            native["elf"] == best["sha"] and native["size"] == best["total"], "winner"
        )
        require(
            native["output"]
            == native["reference"]
            == "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124",
            "output",
        )
        offset = 0
        for f, line in zip(
            native["files"],
            (ROOT / "rate_synthesis/calgary.sha256").read_text().splitlines(),
            strict=True,
        ):
            sha, name = line.split()
            require(
                (f["offset"], f["name"], f["sha256"]) == (offset, name, sha), "member"
            )
            offset += f["size"]
        require(offset == 3141622, "length")
    return best


def ledger(report):
    b = audit(report)
    entries = [
        f"  ({r['name'][1]}, {r['name'][3]}, cost {r['main']} {r['pic']} {r['packed']})"
        for r in sorted(report["rows"], key=lambda r: r["name"])
    ]
    return (
        """import Relations
open Relational

def grid : List (Nat × Nat × Nat) := [
"""
        + ",\n".join(entries)
        + f"""]

theorem coverage : grid.map (fun r => (r.1, r.2.1)) =
    (List.range 8).flatMap (fun i => (List.range 3).map (fun j => (i,j))) := by decide

theorem minimum : ({b['name'][1]}, {b['name'][3]}, {b['total']}) ∈ grid ∧
    grid.all (fun r => decide ({b['total']} ≤ r.2.2)) = true := by decide
"""
    )


if __name__ == "__main__":
    report = json.loads((HERE / "report.json").read_text())
    best = audit(report, json.loads((HERE / "native.json").read_text()))
    require(ledger(report) == (HERE / "Ledger.lean").read_text(), "stale proof")
    print(best["name"], best["total"], best["sha"])
