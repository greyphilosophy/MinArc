import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seven


class SevenTests(unittest.TestCase):
    def setUp(self):
        self.r = json.loads((seven.ROOT / "seven.json").read_text())
        self.n = json.loads((seven.ROOT / "seven_native.json").read_text())

    def test_receipt(self):
        self.assertEqual(seven.published()["exact"], 3141622)
        self.assertEqual(len(set(seven.plans())), 12)
        with self.assertRaises(ValueError):
            seven.emit("", (3, 1, 128))

    def test_coverage(self):
        self.r["rows"].pop()
        with self.assertRaises(ValueError):
            seven.audit(self.r, self.n)

    def test_handoff(self):
        self.r["rows"][0]["expanded"] = "0" * 64
        with self.assertRaises(ValueError):
            seven.audit(self.r, self.n)

    def test_total(self):
        self.r["rows"][0]["packed"] += 1
        with self.assertRaises(ValueError):
            seven.audit(self.r, self.n)

    def test_identity(self):
        self.n["elf"] = "0" * 64
        with self.assertRaises(ValueError):
            seven.audit(self.r, self.n)

    def test_file(self):
        self.n["files"][5]["size"] += 1
        with self.assertRaises(ValueError):
            seven.audit(self.r, self.n)


if __name__ == "__main__":
    unittest.main()
