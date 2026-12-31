import unittest

from .shannon_search import proposals, render


class Discovery(unittest.TestCase):
    def test_thresholds(self):
        rows = [f"{i} {i} 0" for i in range(16384)]
        rows[2] = "2 1 28"
        rows[3] = "3 1 18"
        choices = proposals("\n".join(rows).encode())
        self.assertEqual(choices[32], [])
        self.assertEqual(choices[24], [(2, 1)])
        self.assertEqual(choices[16], [(2, 1), (3, 1)])
        self.assertEqual(choices[8], choices[16])

    def test_fold(self):
        _, a = render([(0, 1), (13384, 17918)])
        self.assertEqual(a[13384], 17918)
        self.assertEqual(a[32767], 32766)
        self.assertTrue((a + a[::-1] == 32767).all())

    def test_reject_short_output(self):
        with self.assertRaises(ValueError):
            proposals(b"0 1 4\n")


class Shared(unittest.TestCase):
    def test_joint_charge(self):
        from .shannon_shared import runs

        rows = [f"{i} {i} 0" for i in range(16384)]
        rows[2:4] = ["2 1 28", "3 1 18"]
        rows[5:7] = ["5 1 25", "6 2 25"]
        output = "\n".join(rows).encode()
        self.assertEqual(runs(output), [[2, 3, 1, 46]])
        self.assertEqual(runs(output, 46), [[2, 3, 1, 46]])
        self.assertEqual(runs(output, 47), [])

    def test_reader_forms(self):
        from .shannon_shared import shared

        for form in ("direct", "range", "switch"):
            _, lut = shared([2, 3, 1, 46], form)
            self.assertEqual(list(lut[:5]), [0, 1, 1, 1, 4])
            self.assertTrue((lut + lut[::-1] == 32767).all())


class Stride(unittest.TestCase):
    def test_nonadjacent(self):
        import numpy as np
        from .shannon_stride import screen, render

        hist = np.zeros((32, 2), dtype=int)
        hist[:, 0] = 1000
        hist[[3, 11, 19, 27], 1] = 100
        _, [(gain, rule)] = screen(hist, (1,), (8,), (4,), (1,))
        self.assertGreater(gain, 0)
        self.assertEqual(rule, (3, 1, 8, 4, 1))
        _, lut = render(rule)
        self.assertEqual(
            list(np.flatnonzero(lut[:16384] != np.arange(16384))), [3, 11, 19, 27]
        )
        self.assertTrue((lut + lut[::-1] == 32767).all())

    def test_brute_force(self):
        import math
        import numpy as np
        from .shannon_stride import screen, indices

        hist = np.random.default_rng(7).integers(1, 100, size=(29, 2))
        count, ranked = screen(hist, (1, 2), (2, 3), (2, 4), (-2, 1))
        tried = 0
        for width, (score, winner) in zip((1, 2), ranked, strict=True):
            best = -math.inf
            for step in (2, 3):
                for repeats in (2, 4):
                    for d in (-2, 1):
                        for a in range(len(hist)):
                            rule = (a, width, step * width, repeats, d)
                            points = indices(rule)
                            if a + d < 0 or points[-1] + max(0, d) >= len(hist):
                                continue
                            tried += 1
                            gain = sum(
                                hist[p, 1] * math.log2((p + d + 0.5) / (p + 0.5))
                                + hist[p, 0]
                                * math.log2((32767.5 - p - d) / (32767.5 - p))
                                for p in points
                            )
                            best = max(gain, best)
            self.assertAlmostEqual(score, best)
            self.assertEqual(winner[1], width)
        self.assertEqual(count, tried)

    def test_no_candidates(self):
        import numpy as np
        from .shannon_stride import screen

        self.assertEqual(screen(np.zeros((2, 2))), (0, []))

    def test_minimum_rejects_one_strong_band(self):
        import numpy as np
        from .shannon_stride import screen

        hist = np.zeros((8, 2), dtype=int)
        hist[0, 1] = 1000
        hist[[1, 5], 1] = 50
        _, [(weakest, balanced), (_, total)] = screen(
            hist, (1,), (4,), (2,), (1,), balanced=True
        )
        self.assertGreater(weakest, 0)
        self.assertEqual(balanced[0], 1)
        self.assertEqual(total[0], 0)
