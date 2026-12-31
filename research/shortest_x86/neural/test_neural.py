"""Replay the screen from cached sufficient statistics and check the price ledger."""

import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shortest_x86.neural.bench import H, fit, require, sha, rank


def audit(d):
    rows = d["rows"]
    require(
        [r["name"] for r in rows] == ["control", "full", "pruned4", "pruned0"], "menu"
    )
    require(
        d["trace"]
        == "c93140997ff5d35bca5f024c4f2d7783ad64289c9b0bf257b2b0b78c1508d58c",
        "forecast",
    )
    require(
        rows[0]["inner"]
        == json.loads((H.parent / "context_rank/inner.json").read_text())["sha"],
        "control",
    )
    require(
        sha((H / "matrix.txt").read_bytes())
        == "f6880ebcc63f0d3aa69070eef2370b4f93a67ac6df12b88cb54855239ca5bfb4",
        "matrix",
    )
    for r, p in zip(rows[1:], fit(H / "matrix.txt")):
        require(
            r["weights"] == p["weights"] and r["contexts"] == p["contexts"],
            "quantization",
        )
        require(abs(r["estimated_bytes"] - p["estimated_bytes"]) < 1e-5, "projection")
    for r in rows:
        require(
            r["total"]
            == 1004 + 85 + r["packed"] + r["main"] + 4573 + 37781 + 18275 - 4,
            "overhead",
        )
    best = min(rows, key=lambda r: r["total"])
    require(best["name"] == d["selected"] and best["total"] == 571341, "winner")
    prices = ", ".join(f"price {r['packed']} {r['main']}" for r in rows)
    require(
        f"def prices := [{prices}]" in (H / "Correction.lean").read_text(), "Lean input"
    )
    for r in (d["cached"], d["validation"]["check"]):
        require(r["sha"] == rank.TARGET and r["size"] == 3141622, "exact output")
    require(d["validation"]["build"]["sha"] == rows[1]["sha"], "full rebuild")


class Evidence(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((H / "result.json").read_text())

    def test_evidence(self):
        audit(self.d)

    def test_candidate(self):
        self.d["rows"].pop()
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_output(self):
        self.d["cached"]["sha"] = ""
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_weight(self):
        self.d["rows"][1]["weights"][0] += 1
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_overhead(self):
        self.d["rows"][1]["packed"] -= 1
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_price_pair(self):
        self.d["rows"][1]["packed"] -= 1
        self.d["rows"][1]["total"] -= 1
        with self.assertRaises(ValueError):
            audit(self.d)
