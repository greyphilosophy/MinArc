import unittest
from range_floor import packet_floor, count_packet


class RangeTests(unittest.TestCase):
    def test_block(self):
        self.assertLessEqual(2*4096**2840,4097**2840)
        self.assertEqual(packet_floor(25132976),1107)
        self.assertEqual(packet_floor(0),4)
        with self.assertRaises(ValueError):
            packet_floor(-1)

    def test_edges(self):
        for width in (2,3,4095,4096,4097,8193,2**32):
            for p in range(1,4096):
                cut=(width-1)//4096*(4096-p)+1
                self.assertLessEqual(4097*max(cut,width-cut),4096*width)

    def test_replay(self):
        for byte in (0,255,123):
            data=bytes([byte])*100
            self.assertGreaterEqual(count_packet(data,b'\x00\x08'*800),100)
        for trace in (b'',bytes(16),b'\x00\x10'*8):
            with self.assertRaises(ValueError):
                count_packet(b'x',trace)
