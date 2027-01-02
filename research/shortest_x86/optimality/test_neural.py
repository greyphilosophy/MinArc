import unittest

from .neural import conflicts, rate, screen


class NeuralTest(unittest.TestCase):
    def test_blocks(self):
        self.assertEqual(conflicts(b'\x00\xff', 0, 0), 8)
        self.assertEqual(conflicts(b'\x00\xff', 0, 1), 0)
        self.assertEqual(conflicts(b'\x00\xff', 1, 0), 1)

    def test_rates(self):
        for factor in (32769, 36865, 40961, 49153, 65536):
            u = rate(factor)
            self.assertLessEqual(factor**1024 << u, 65536**1024)
            self.assertGreater(factor**1024 << (u+1), 65536**1024)

    def test_scope_and_ties(self):
        def price(pairs, width, cap, extra=0):
            return screen(6150168, pairs, width, cap, 0, extra, 262216)
        self.assertEqual(price(1065526, 256, 32768)['minimum_bytes'], 266252)
        self.assertEqual(price(1014344, 128, 128)['minimum_bytes'], 466781)
        self.assertEqual(price(1014344, 256, 128)['verdict'], 'unknown')
        self.assertEqual(price(1014344, 256, 128, 8753)['verdict'], 'cannot improve')
        self.assertEqual(price(0, 256, 128)['minimum_bytes'], 0)
        self.assertEqual(price(0, 128, 128)['minimum_bytes'], 318320)

    def test_exact_interval(self):
        # Compare the analytic floor with the inclusive U32 coder on skew,
        # balanced and extreme fixed probabilities, including pending shifts.
        for p in (1, 8191, 32769, 65535):
            for raw in (b'abc'*50, bytes(range(256)), b'\xff\x00'*250):
                lo, hi, shifts = 0, 2**32-1, 0
                for byte in raw:
                    for j in range(7,-1,-1):
                        mid = lo + ((hi-lo)*p >> 16)
                        if byte >> j & 1:
                            hi = mid
                        else:
                            lo = mid+1
                        while True:
                            if hi < 2**31:
                                offset = 0
                            elif lo >= 2**31:
                                offset = 2**31
                            elif lo >= 2**30 and hi < 3*2**30:
                                offset = 2**30
                            else:
                                break
                            lo, hi = 2*(lo-offset), 2*(hi-offset)+1
                            shifts += 1
                row = screen(len(raw)*8, conflicts(raw,0,0), 1, abs(p-32768), 0, 0, 1)
                self.assertLessEqual(row['minimum_bytes'], (shifts+9)//8)
