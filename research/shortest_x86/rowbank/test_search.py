import json
import unittest
from .search import BASE, HERE, PLANS, synth
from .verify import audit, certificate


class RowTests(unittest.TestCase):
    def test_emit(self):
        self.assertEqual(synth(*PLANS[0]), BASE)
        self.assertEqual(len(set(PLANS)), 7)
        for a, d, k in PLANS[1:]:
            model = synth(a, d, k)
            self.assertEqual(model.count(f"rows[{a}+j*{d}][Channels+i]"), 2)
            self.assertEqual(model.count("z=z>8?"), 1)
            self.assertNotIn("correction[", model)
            self.assertIn("D=Channels+16;", model)
        with self.assertRaises(ValueError):
            synth(10, 1, 128)

    def test_report(self):
        data = json.loads((HERE / "report.json").read_text())
        self.assertEqual(certificate(data), (HERE / "Ledger.lean").read_text())
        row, _ = audit(data)
        cached = json.loads((HERE / "cached.json").read_text())
        self.assertEqual(row["sha"], cached["image"])
        self.assertTrue(cached["exact"] and cached["length"] == 3141622)
        data["full"][-1]["images"][0]["packed"] -= 1
        with self.assertRaises(ValueError):
            audit(data)
