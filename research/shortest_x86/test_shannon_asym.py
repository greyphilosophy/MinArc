import itertools
import unittest

import numpy as np

from .shannon_asym import (
    N,
    P,
    fit,
    fold,
    grid_loss,
    histograms,
    interval,
    nearest,
    oracle,
    rule,
    table,
)


class Asymmetric(unittest.TestCase):
    def test_mirror_and_distinct(self):
        h = np.zeros((2, 2, N, 2), dtype=int)
        h[0, 0, 17, 0] = 64
        h[1, 0, N - 18, 1] = 64
        self.assertAlmostEqual(oracle(h)["asymmetry_bytes"], 0)
        h[1, 0, N - 18] = [64, 0]
        self.assertAlmostEqual(oracle(h)["asymmetry_bytes"], 16)
        self.assertEqual(fold(h.sum(axis=(0, 1)))[17].tolist(), [64, 64])

    def test_grid(self):
        h = np.array([[0, 1], [1, 0], [5, 2], [2, 2], [0, 0]])
        choice = nearest(h, fit(h))
        for row, q in zip(h, choice):
            costs = grid_loss(row[None, :], P)
            self.assertEqual(costs[q], costs.min())

    def test_max_subarray(self):
        for v in itertools.product((-2, 0, 3), repeat=5):
            gain, a, b = interval(v)
            self.assertTrue(0 <= a < b <= len(v))
            self.assertEqual(gain, sum(v[a:b]))
            self.assertEqual(
                gain, max(sum(v[i:j]) for i in range(5) for j in range(i + 1, 6))
            )

    def test_state_crosses_block_and_inferred_bit(self):
        t = np.zeros(65538, dtype=[("p", "<u2"), ("y", "u1")])
        t["p"][-3:] = [1, 100, 50]
        h, rise = histograms(t, np.array([False, True, False]))
        self.assertEqual(rise[-3:].tolist(), [0, 0, 1])
        self.assertEqual(h[1, 1, 50, 0], 1)
        self.assertEqual(h[:, :, 100, :].sum(), 0)
        self.assertEqual(h.sum(), len(t) - 1)

    def test_intervals(self):
        q = table([rule(7, 10, -2, 0), rule(8, 11, 1, 1)])
        self.assertEqual(q[:, 8].tolist(), [6, 9])
        self.assertEqual(q[:, 10].tolist(), [10, 11])
        with self.assertRaises(ValueError):
            table([rule(7, 10, -2), rule(9, 11, 1, 1)])
        with self.assertRaises(ValueError):
            table([rule(0, 1, -1)])

    def test_precision(self):
        q = table([rule(0, N // 2, 1, step=4), rule(N // 2, N, 7, step=8)])
        self.assertEqual(
            q[0, [0, 3, 4, N // 2, N - 1]].tolist(), [1, 1, 5, N // 2 + 7, N - 1]
        )
