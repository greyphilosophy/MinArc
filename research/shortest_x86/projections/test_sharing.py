import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shortest_x86.projections.shared import H, menu, header


class Shared(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((H / "shared.json").read_text())
        self.rows = self.d["rows"]

    def test_screen(self):
        self.assertEqual(
            [(r["name"], r["plan"]) for r in self.rows],
            [
                (name, [list(x) for x in p])
                for name, p in menu((H / "screen.txt").read_bytes())
            ],
        )
        for r in self.rows[1:]:
            code = header("Channels=INPUTS+1;float z=0;", r["name"], r["plan"])
            self.assertEqual(code.count("features[17+i]"), 1)
            self.assertIn("Channels=INPUTS+4;", code)

    def test_replay(self):
        prior = json.loads((H / "result.json").read_text())
        self.assertEqual(self.rows[0]["sha"], prior["rows"][2]["sha"])
        self.assertEqual(self.rows[1]["trace"], prior["rows"][4]["trace"])
        self.assertEqual(self.d["cached"]["sha"], prior["cached"]["sha"])
        self.assertEqual(self.d["cached"]["size"], 3141622)

    def test_prices(self):
        for r in self.rows:
            self.assertEqual(
                r["total"],
                1001 + 85 + r["packed"] + r["main"] + 4573 + 37781 + 18275 - 4,
            )
            self.assertGreater(r["stage"]["cpu"], 0)
        winner = min(self.rows, key=lambda r: r["total"])
        self.assertEqual(self.d["winner"], winner["name"])
        proof = (H / "Shared.lean").read_text()
        terms = ", ".join(f"cost {r['packed']} {r['main']}" for r in self.rows)
        self.assertIn(f"def prices := [{terms}]", proof)
        self.assertIn(f"def best := {winner['total']}", proof)

    def test_native(self):
        receipt = json.loads((H / "shared_native.json").read_text())
        best = min(self.rows, key=lambda r: r["total"])
        self.assertEqual(receipt["elf"], best["sha"])
        self.assertEqual(receipt["size"], best["total"])
        self.assertEqual(receipt["output"], self.d["cached"]["sha"])
        self.assertEqual(receipt["bytes"], 3141622)
