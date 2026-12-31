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
