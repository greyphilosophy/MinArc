import json
import unittest
from .search import HERE, BASE, PLANS, synth
from .verify import audit, certificate
from .grouping import pack


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "report.json").read_text())

    def test_groups(self):
        word = pack(self.data["groups"]["grad"])
        labels = [word >> (2 * i) & 3 for i in range(8)]
        self.assertEqual(sorted(labels), [0, 0, 1, 1, 2, 2, 3, 3])
        self.assertEqual(synth(*PLANS[0], word), BASE)
        self.assertIn(f"{word}u>>", synth(*PLANS[14], word))

    def test_causal(self):
        model = synth(*PLANS[13], 50283)
        self.assertIn("correction[1792][16]", model)
        self.assertLess(model.index("slope[i]=1+a"), model.index("void learn"))
        self.assertLess(model.index("float step=e*slope[j]"), model.index("past+="))
        self.assertEqual(len(set(PLANS)), 18)

    def test_ledger(self):
        self.assertEqual(certificate(self.data), (HERE / "Ledger.lean").read_text())
        best, _ = audit(self.data)
        for mode in ["cached", "native"]:
            path = HERE / (mode + ".json")
            if mode == "native" and not path.exists():
                continue
            r = json.loads(path.read_text())
            self.assertEqual(r["image"], best["sha"])
            self.assertTrue(r["exact"] and r["length"] == 3141622)
            self.assertEqual(r["native"], mode == "native")

    def test_reject(self):
        for key in ["word", "order", "price", "source", "winner"]:
            data = json.loads((HERE / "report.json").read_text())
            if key == "word":
                data["groups"]["word"] ^= 1
            if key == "order":
                data["full"].pop()
            if key == "price":
                data["full"][1]["images"][0]["total"] -= 1
            if key == "source":
                data["screen"][1]["sha"] = ""
            if key == "winner":
                data["winner"] = [99, True]
            with self.assertRaises(ValueError):
                audit(data)
