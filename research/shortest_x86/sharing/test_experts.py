import json
import unittest

from . import experts as ex


class ExpertTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ex.HERE / "experts.json").read_text())

    def test_ledger(self):
        self.assertEqual(ex.certificate(self.data), (ex.HERE / "ExpertLedger.lean").read_text())

    def test_membership(self):
        self.data["rows"][1]["plan"] = "word"
        with self.assertRaises(ValueError):
            ex.audit(self.data)

    def test_price(self):
        self.data["rows"][3]["images"][1]["packed"] += 1
        with self.assertRaises(ValueError):
            ex.audit(self.data)

    def test_wrong_selection(self):
        self.data["winner"] = "0" * 64
        with self.assertRaises(ValueError):
            ex.audit(self.data)

    def test_missing_layout(self):
        self.data["rows"][-1]["images"].pop()
        with self.assertRaises(ValueError):
            ex.audit(self.data)

    def test_capacity_uses_same_rows(self):
        for plan in ("capacity", "joint"):
            src = ex.synthesize(plan)
            self.assertEqual(src.count("j<used;"), 2)
            self.assertEqual(src.count("i<used;"), 2)

    def test_word_storage(self):
        for plan in ("word", "joint"):
            src = ex.synthesize(plan)
            self.assertEqual(src.count("weights[32768]"), 2)
            self.assertIn("24576+((last*257+prefix)&8191)", src)
            self.assertLess(src.index("void learn(U y){for"), src.index("if(partial>=128)"))
