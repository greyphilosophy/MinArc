import json
import unittest
from .compact import ROOT, audit, certificate, flags


class LayoutTests(unittest.TestCase):
    def test_switches(self):
        self.assertEqual(flags(0), [])
        self.assertEqual(len({tuple(flags(m)) for m in range(16)}), 16)
        for bad in (-1, 16, True):
            with self.assertRaises(ValueError):
                flags(bad)

    def test_ledger(self):
        data = json.loads((ROOT / "report.json").read_text())
        self.assertEqual(certificate(data), (ROOT / "Ledger.lean").read_text())
        best, _ = audit(data)
        self.assertLessEqual(best["packed"], 13290)
        for mode in ("cached", "native"):
            receipt = json.loads((ROOT / (mode + ".json")).read_text())
            self.assertEqual(receipt["image"], best["sha"])
            self.assertEqual(receipt["native"], mode == "native")
            self.assertTrue(receipt["exact"] and receipt["length"] == 3141622)
            self.assertEqual(receipt["output"],
                             "3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124")
            if mode == "native":
                self.assertEqual((receipt["status"], receipt["stderr"]), (0, 0))

    def test_reject(self):
        for key in ("mask", "flags", "main", "packed", "total"):
            data = json.loads((ROOT / "report.json").read_text())
            data["images"][1][key] = 0
            with self.assertRaises(ValueError):
                audit(data)
