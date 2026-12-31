import unittest
from .policy import *


class Policy(unittest.TestCase):
    def test_retention(self):
        self.assertEqual(choose([9, 10, 9]), 0)
        self.assertEqual(choose([9, 8]), 1)
        self.assertEqual(choose([9, 10]), 0)

    def test_revival(self):
        mem = {}
        for _ in range(40):
            order, slots = schedule(mem, "a")
            self.assertEqual(len(set(slots)), 2)
            learn(mem, "a", {i: 100 + i for i in order})
        self.assertEqual(len(mem["a"]), len(PLANS))
        self.assertEqual(schedule(mem, "b"), schedule({}, "b"))

    def test_joint(self):
        mem = {}
        ix = PLANS.index((1, 2))
        learn(mem, "a", {0: 10, 1: 12, 2: 13, ix: 6})
        self.assertEqual(mem["a"][str(ix)], [1, 4, 6])
        self.assertIn(ix, schedule(mem, "a", 0)[0])

    def test_certificate(self):
        self.assertTrue(certificate(20, 5, [8])["applies"])
        self.assertFalse(certificate(19, 5, [8])["applies"])
        self.assertFalse(certificate(18, 5, [8])["applies"])

    def test_audit(self):
        from .audit import verify

        self.assertGreater(verify()["general"], 0)

    def test_native_pair_crosses_boundary(self):
        import zlib, struct
        from .bench import s, replay

        # Include an unequal pair and a short tail with a lag beyond its end.
        raw = bytes(range(256)) * 128 + b"abc"

        def diff(data, lag):
            return data[:lag] + bytes((x - y) % 256 for x, y in zip(data[lag:], data))

        stream = diff(diff(raw[:-3], 1), 4) + diff(raw[-3:], 1)
        packet = struct.pack("<I4B", 2, 1, 4, 1, 16) + zlib.compress(stream, 9, -15)
        replay(s.image(packet, "applicable"), raw)

    def test_floor(self):
        from .bench import search

        for data in (b"", b"abc", b"ab" * 5000):
            _, row = search(data, {})
            self.assertTrue(row["excluded_by_floor"])
            self.assertEqual(row["selected"], "legacy")
