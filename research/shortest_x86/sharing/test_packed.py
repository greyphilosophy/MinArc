import unittest
from .cheap import filter_stride, model, root
from .packed_audit import GROUPS, audit, read


class Packed(unittest.TestCase):
    def test_prices(self):
        groups = [read(name) for name in GROUPS]
        self.assertAlmostEqual(audit(groups), 885.64588811)
        _, _, src = root()
        for group in groups:
            for row in group['rows']:
                model(src, row['mask'])
        self.assertEqual(model(src, 20480).replace('__attribute__((always_inline)) ', ''), src)
        groups[1]['rows'][2]['packed'] -= 1
        with self.assertRaises(ValueError):
            audit(groups)

    def test_cursor_and_branches(self):
        blob = bytearray(1079)
        blob[232] = 252
        blob[0x351:0x356] = bytes.fromhex('83c704ffc7')
        blob[0x35b:0x35d] = bytes.fromhex('72d5')
        for i, v in [(0x32f,107),(0x33c,23),(0x341,18)]:
            blob[i] = v
        for i in (96,104,234,810,905):
            blob[i] = 20
        out = filter_stride(blob)
        self.assertEqual(len(out), 1076)
        self.assertEqual(out[0x351:0x353], bytes.fromhex('afae'))
        for i, target in [(0x32f,0x398),(0x33c,0x352),(0x341,0x352),(0x359,0x332)]:
            self.assertEqual(i+1+int.from_bytes(out[i:i+1], 'little', signed=True), target)
        blob[232] = 0
        with self.assertRaises(ValueError):
            filter_stride(blob)
