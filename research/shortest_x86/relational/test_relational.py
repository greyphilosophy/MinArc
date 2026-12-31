import unittest, json, copy
from search import discover, directory
from audit import HERE, audit, ledger


class Tests(unittest.TestCase):
    def test_shifted(self):
        data = b"prefix" + b"".join(
            i.to_bytes(2, "big") + b"ab" + (i // 9).to_bytes(2, "big") + b"yz"
            for i in range(45)
        )
        self.assertEqual(discover(data)[0], (180, 6, 8, 45, "big"))
        self.assertEqual(discover(bytes(1000)), (None, []))

    def test_rank(self):
        data = b"abc" + (b"\0\0\0\x05hello" * 20)
        start = len(data)
        ranks = [*range(17), 18, 17, 19]
        data += b"".join((i * 9).to_bytes(3, "big") + b"xxxxx" for i in ranks)
        ref = (3, start, 8, "big")
        self.assertIn(ref, discover(data)[1])
        self.assertEqual(directory(data, ref), (3, start, 8, 20, 16, 20))

    def test_ledger(self):
        report = json.loads((HERE / "report.json").read_text())
        self.assertEqual(ledger(report), (HERE / "Ledger.lean").read_text())
        for key in ["total", "packed", "main", "extra_bits", "pic"]:
            altered = copy.deepcopy(report)
            altered["rows"][0][key] += 1
            with self.assertRaises(ValueError):
                audit(altered)
        report["rows"].pop()
        with self.assertRaises(ValueError):
            audit(report)

    def test_generated(self):
        from search import specialize
        from picture import SEED

        fit = (256, 245639, 12, 96, 27, 67)
        for name in ["fork_fields.h", "fork_stream.cpp", "decoder.cpp"]:
            original = (SEED / name).read_text()
            self.assertEqual(specialize(original, fit), original)
            self.assertNotEqual(
                specialize(original, (128, 12345, 10, 64, 6, 30)), original
            )
