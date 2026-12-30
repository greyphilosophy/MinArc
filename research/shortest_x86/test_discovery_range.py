import unittest
from discovery_range import certify, demo
from pathlib import Path
import tempfile


class DiscoveryRangeTests(unittest.TestCase):
    stats=(3977244,1898129622,3606000423,2147491342)
    side=bytes.fromhex('0001e0ea')
    main=bytes(497148)+bytes.fromhex('8567a480')

    def test_valid(self):
        result=certify(self.main,self.side,self.stats)
        self.assertEqual(result['valid_last_bytes'],list(range(128,134)))
        self.assertEqual(result['excluded']['four_byte_misses'],497148)
        self.assertEqual([r[1] for r in result['excluded']['partial_misses']],[28,20,12,4])

    def test_open_boundary(self):
        # If the side prefix occurs in the body, the early exclusion is invalid.
        with self.assertRaises(ValueError):certify(self.side+self.main[4:],self.side,self.stats)
        with self.assertRaises(ValueError):certify(self.main,b'\0'*4,self.stats)
        with self.assertRaises(ValueError):certify(self.main,self.side,(*self.stats[:3],0))

    def test_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'wrong'
            path.write_bytes(b'wrong')
            with self.assertRaises(ValueError):demo(Path(tmp),path,path)
