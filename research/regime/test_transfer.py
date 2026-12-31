import json
import unittest
from transfer import check, HERE


class Transfer(unittest.TestCase):
    def study(self):
        return json.loads((HERE / "transfer.json").read_text())

    def test_study(self):
        r = self.study()
        check(r)
        self.assertEqual(r["refined"]["parameters"][2], "1")
        self.assertEqual(r["signedrule"]["parameters"][2], "-1")
        for c in ("Calgary", "Canterbury"):
            for name in ("refined", "signedrule"):
                self.assertGreater(r[name][c]["saved"], 0)
        row = r["policy"]["Canterbury"]
        self.assertEqual(row["reference"], row["candidate"])
        self.assertEqual(row["matches"], [6, 15, 18])

    def test_invalid_evidence(self):
        for key, value in [
            ("matches", [6, 15, 77]),
            ("wire", [0, 0, 0]),
            ("body", 0),
            ("saved", 0),
        ]:
            r = self.study()
            r["policy"]["Canterbury"][key] = value
            with self.assertRaises(ValueError):
                check(r)
        r = self.study()
        r["refined"]["parameters"] = r["signedrule"]["parameters"]
        with self.assertRaises(ValueError):
            check(r)
