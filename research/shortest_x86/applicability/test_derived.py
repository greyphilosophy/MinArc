import unittest
from .derived import *


class Derived(unittest.TestCase):
    def test_bounds(self):
        for n in range(20):
            for cap in range(1, 30):
                for k in range(9):
                    for e in range(n + 1):
                        self.assertEqual(cost(n, k, e) < cap, e <= allow(n, k, cap))

    def test_every_width_and_tail(self):
        import random

        for n in (1, 7, 9, 256, 32768):
            data = random.Random(n).randbytes(n)
            for k in range(9):
                plan = (1, 4)
                x = residual(data, plan)
                body = encode(x, plan, k)
                self.assertEqual(len(body), prices(x)[k])
                if n == 256:
                    replay(s.image(struct.pack("<Q", n) + body, "derived"), data)

    def test_sound_partial(self):
        import random

        for data in [
            bytes(16385),
            random.Random(1).randbytes(20000),
            bytes(range(256)) * 128,
        ]:
            lo, hi = bounds(data)
            full = min(min(prices(residual(data, p))) for p in PLANS)
            self.assertEqual(solve(data)[0], full)
            self.assertLessEqual(lo, full)
            self.assertLessEqual(full, hi)

    def test_decisions(self):
        import random

        for n in (16640, 98304):
            raw = np.frombuffer(random.Random(39).randbytes(n), dtype=np.uint8)
            walk = np.cumsum(raw % 4, dtype=np.uint8).tobytes()
            _, r = search(walk)
            self.assertEqual(r["verdict"], "guaranteed" if n == 16640 else "open")
            self.assertLess(r["total"], r["base"]["output_bytes"])
        _, r = search(b"abc" * 10000)
        self.assertEqual(r["verdict"], "excluded")
        self.assertNotIn("derived", r)
