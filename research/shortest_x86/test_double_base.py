import unittest

import numpy as np

from .double_base import FREE, MENU, fit, gain_ceiling, relaxed_bound, terms
from .recurrence.search import choose


class TestDouble(unittest.TestCase):
    def test_selection(self):
        for price, index in [(9, 1), (10, 0), (11, 0)]:
            self.assertEqual(choose([{"total": 10}, {"total": price}]), index)

    def test_exact_exponents(self):
        for base in (2, 3, 5):
            for n, pair in terms(base, 2).items():
                self.assertEqual(
                    n, sum(2 ** ((x & 15) - 1) * base ** (x >> 4) for x in pair if x)
                )

    def test_nested_deltas(self):
        hist = np.zeros((16384, 2), dtype=int)
        hist[512, 1] = hist[3000, 0] = 10000
        for plan in MENU[1:] + FREE[1:]:
            ds, codes, loss = fit(hist, plan)
            for _ in range(plan[2]):
                codes = np.cumsum(codes) % 256
            self.assertEqual(list(codes), fit(hist, (*plan[:2], 0))[1])
            self.assertEqual(ds[0], 0)
            self.assertLess(loss, 0)
            self.assertGreaterEqual(gain_ceiling(hist, ds), -loss)

    def test_gain_rounding(self):
        from fractions import Fraction

        hist = np.zeros((16384, 2), dtype=int)
        hist[512] = (23, 12)
        hist[847] = (155, 1)
        cap = relaxed_bound(hist)["ceiling_bits"]
        for d in range(-63, 64):
            ratio = Fraction(1)
            for p in (512, 847):
                zero, one = map(int, hist[p])
                ratio *= Fraction(2 * p + 1 + 2 * d, 2 * p + 1) ** one
                ratio *= Fraction(65535 - 2 * p - 2 * d, 65535 - 2 * p) ** zero
            bits = gain_ceiling(hist, [0, d] + [0] * 30)
            self.assertLessEqual(ratio, Fraction(2) ** bits)
            self.assertLessEqual(ratio, Fraction(2) ** cap)

    def test_two_terms(self):
        import json

        hist = np.zeros((16384, 2), dtype=int)
        hist[512] = (64497, 1039)
        ds, codes, _ = fit(hist, (3, 3, 0))
        self.assertEqual(ds[1], 7)
        self.assertEqual(len(codes), 33)
        json.dumps(codes)
        self.assertEqual(len(fit(hist, (3, 2, 0))[1]), 32)
