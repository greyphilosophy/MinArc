import json
import unittest
import optimizer as opt


class Receipt(unittest.TestCase):
    def setUp(self):
        self.e = json.loads((opt.HERE / "receipt.json").read_text())

    def test_selected(self):
        self.assertEqual(opt.check()["final"], 571332)

    def test_tie(self):
        rows = self.e["rows"]
        for row in rows[1:]:
            row.update({k: rows[0][k] for k in ["packed", "main", "final"]})
        self.assertIs(opt.select(rows), rows[0])

    def test_one_byte(self):
        self.e["rows"][0]["packed"] -= 1
        with self.assertRaises(ValueError):
            opt.validate(self.e)

    def test_bounds(self):
        families = list(opt.families(self.e["rows"]))
        self.assertEqual([f["floor"] for f in families], [571332, 571351, 571484])
        for f in families:
            self.assertTrue(all(f["floor"] <= opt.total(r) for r in f["rows"]))

    def test_reopen(self):
        rows = self.e["rows"]
        rows[5]["packed"] -= 300
        rows[5]["final"] -= 300
        self.assertIs(opt.select(rows), rows[5])

    def test_missing(self):
        self.e["rows"].pop()
        with self.assertRaises(ValueError):
            opt.validate(self.e)

    def test_collision(self):
        self.e["projection"]["witness"][1] = self.e["projection"]["witness"][0]
        with self.assertRaises(ValueError):
            opt.validate(self.e)


if __name__ == "__main__":
    unittest.main()
