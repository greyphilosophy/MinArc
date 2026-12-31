from unittest import TestCase
from unified_payload import exclude


class Payload(TestCase):
    def test_overlap(self):
        tail = bytes.fromhex('59a3101fc8')
        side = bytes.fromhex('0001e0ea')
        result = exclude(tail, side, 35)
        self.assertEqual(result['four_byte_misses'], 1)
        self.assertEqual(result['partial_misses'], [
            [1,27,85491966,3847], [2,19,33022,15], [3,11,254,0], [4,3,6,0]])

    def test_ambiguous(self):
        side = bytes.fromhex('0001e0ea')
        with self.assertRaises(ValueError):
            exclude(side+b'\xff',side,35)
        with self.assertRaises(ValueError):
            exclude(b'\xff'*4+b'\x01',side,35)
