"""Check the full candidate menu, measured program receipts and projection prices."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shortest_x86.projections.bench import H, plans, sha, require, generate


def audit(report):
    screen = (H / "screen.txt").read_bytes()
    require(
        sha(screen)
        == "d16f2ee32a835994dcd51c8728fe999196eb66648d9770ce9fbca4d8636c3196",
        "screen",
    )
    choices = plans(screen)
    rows = report["rows"]
    require(
        [row["plan"] for row in rows] == json.loads(json.dumps([[]] + choices)),
        "finalists",
    )
    require(
        rows[0]["inner"]
        == "bb401fc0512fd5e8737e8108a1edce4c87772617a9387cc04a224320c9e2c4bc",
        "control",
    )
    require(len(set(r["trace"] for r in rows)) == 5, "duplicate trace")
    for r in rows:
        require(
            r["total"]
            == 1001 + 85 + r["packed"] + r["main"] + 37781 + 4573 + 18275 - 4,
            "overhead",
        )
        require(r["stage"]["cpu"] > 0, "meter")
    n = min(range(5), key=lambda i: rows[i]["total"])
    require(n == report["winner"], "winner")
    proof = (H / "Hidden.lean").read_text()
    prices = ", ".join(f"price {r['packed']} {r['main']}" for r in rows)
    require(f"def prices := [{prices}]" in proof, "prices")
    require(f"def best := {rows[n]['total']}" in proof, "minimum")
    require(
        report["cached"]["size"] == 3141622
        and report["cached"]["sha"]
        == json.loads((H / "inputs.json").read_text())["seed"]["raw"],
        "replay",
    )
    return rows[n]["total"]


class Check(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((H / "result.json").read_text())

    def test_all(self):
        audit(self.d)

    def test_cost(self):
        self.d["rows"][2]["main"] += 1
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_edge(self):
        self.d["rows"][1]["plan"][0][0] += 1
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_replay(self):
        self.d["cached"]["sha"] = ""
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_complete(self):
        self.d["rows"].pop()
        with self.assertRaises(ValueError):
            audit(self.d)

    def test_screen(self):
        with self.assertRaises(ValueError):
            plans((H / "screen.txt").read_bytes().split(b"\n", 1)[1])

    def test_generated_units(self):
        code = generate("Channels=INPUTS+1;\nfloat z=0;", self.d["rows"][-1]["plan"])
        self.assertIn("Channels=INPUTS+4;", code)
        self.assertIn("features[17]=(z>2?2:z< -2?-2:z)", code)
        self.assertIn(
            "features[0]+(1.0f)*features[16];features[18]=(__builtin_fabsf(z)*features[15])",
            code,
        )
        self.assertIn("features[19]=(z/(1+__builtin_fabsf(z)))", code)
        self.assertTrue(code.endswith("float z=0;"))

    def test_bad_screen(self):
        screen = (H / "screen.txt").read_text()
        for bad in ("14 1 -2 0 1 1", "0 1 -2 0 nan 1", "0 1 -2 0 1 inf"):
            with self.assertRaises(ValueError):
                plans(bad + "\n" + screen.split("\n", 1)[1])

    def test_standalone(self):
        native = json.loads((H / "standalone.json").read_text())
        winner = self.d["rows"][self.d["winner"]]
        self.assertEqual(native["elf"], winner["sha"])
        self.assertEqual(native["size"], audit(self.d))
        self.assertEqual(native["output"], self.d["cached"]["sha"])
        self.assertEqual(native["bytes"], self.d["cached"]["size"])
        self.assertGreater(native["user"], 0)
