import random
import unittest

from .preflight import hankel_profile, projection_curve, rank


class HankelTests(unittest.TestCase):
    def test_boundaries(self):
        for length in range(10):
            for p in hankel_profile(bytes(length)):
                windows = max(0, length-2*p['depth']+1)
                self.assertEqual(p['windows'], windows)
                self.assertEqual(p['rank'], int(windows > 0))
                self.assertEqual(p['greedy_99_dimensions'], p['rank'])

    def test_shared(self):
        self.assertEqual(hankel_profile(b'00110')[0]['shared_dimensions'], 1)
        self.assertEqual(hankel_profile(b'01010')[0]['shared_dimensions'], 0)

    def test_projection(self):
        self.assertEqual(projection_curve([[10,0],[0,1]]), [101,1,0])
        rng = random.Random(216)
        for _ in range(20):
            rows = [[rng.randrange(4) for _ in range(5)] for _ in range(7)]
            curve = projection_curve(rows)
            self.assertEqual(len(curve)-1, rank(rows))
            self.assertTrue(all(a > b for a, b in zip(curve, curve[1:])))

    def test_against_direct_slices(self):
        data = random.Random(216).randbytes(350)
        for p in hankel_profile(data):
            d = p['depth']
            rows = [[0]*(1 << d) for _ in range(1 << d)]
            bits = ''.join(str(x % 2) for x in data)
            for i in range(d, len(data)-d+1):
                rows[int(bits[i-d:i], 2)][int(bits[i:i+d], 2)] += 1
            self.assertEqual(p['rank'], rank(rows))
            self.assertEqual(p['residual_energy_fraction'][0], 1)
