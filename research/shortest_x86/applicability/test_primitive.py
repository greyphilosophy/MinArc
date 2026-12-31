import itertools
import struct
import unittest
from . import primitive as p


class Primitive(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(
            [p.floor(i) for i in [0, 1, 2, 255, 256, 257, 4096, 3141622]],
            [0, 2, 3, 3, 4, 5, 10, 24],
        )

    def test_cuts(self):
        for n in range(10):
            for xs in itertools.product(range(2), repeat=n):
                x = bytes(xs)
                self.assertEqual(len(p.solve(x)), p.audit(x))
        for n in (254, 255, 256, 257, 509, 510, 511):
            x = b"a" * n + b"tail"
            self.assertEqual(len(p.solve(x)), p.audit(x))

    def test_every_wrapper(self):
        x = bytes(range(256)) * 2
        packet = bytearray()
        for op, seed in p.seeds(x):
            program = bytes([4, 3]) + op + b"\0" + seed
            packet.extend(struct.pack("<H", len(program)) + program)
        p.replay(p.s.image(bytes(packet), "primitive"), x * 14)

    def test_frames(self):
        for x in (
            b"",
            b"a" * 4096 + b"Z",
            bytes(range(256)) * 17,
            b"abcd" * 900 + b"tail",
        ):
            a, b, row = p.search(x, True)
            self.assertLessEqual(row["framed_lower"], len(b))
            self.assertEqual(len(a), min(row["legacy_size"], len(b)))
            self.assertEqual(p.search(x)[1], b)
