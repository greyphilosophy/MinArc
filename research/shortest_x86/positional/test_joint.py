import json, unittest, itertools
from pathlib import Path

H = Path(__file__).resolve().parent


class Joint(unittest.TestCase):
    def test_certificate(self):
        data = json.loads((H / "joint.json").read_text())
        names = ["control", "loop1", "fanout", "scale", "loop0", "loop2"]
        rows = data["rows"]
        self.assertEqual(
            [(r["name"], r["layout"]) for r in rows],
            list(itertools.product(names, ["control", "columns"])),
        )
        self.assertEqual(data["plan"], [256, 1, 185, False, 22, 85])
        self.assertEqual(data["admitted"], 583)
        self.assertEqual(len(set(r["trace"] for r in rows)), 6)
        for a, b in zip(rows[::2], rows[1::2]):
            self.assertEqual((a["main"], a["trace"]), (b["main"], b["trace"]))
            self.assertGreater(a["forecast"]["cpu"], 0)
        for r in rows:
            self.assertEqual(
                r["total"],
                r["main"] + r["packed"] + 973 + 22 + 85 + 4573 + 37781 + 18253 - 4,
            )
            self.assertGreater(r["link"]["cpu"], 0)
        proof = (H / "Joint.lean").read_text()
        prices = ", ".join(f"({r['main']}, {r['packed']})" for r in rows)
        self.assertIn(f"def rows : List (Nat × Nat) := [{prices}]", proof)
        best = min(rows, key=lambda r: r["total"])
        self.assertIn(f"def best := {best['total']}", proof)
        self.assertEqual(data["size"], 3141622)
        self.assertEqual(
            data["output"],
            "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124",
        )
