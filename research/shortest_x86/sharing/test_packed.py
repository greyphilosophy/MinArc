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

    def test_retention(self):
        from .cheap import prefer
        self.assertEqual(prefer(b'old', b'xx'), b'xx')
        self.assertEqual(prefer(b'old', b'new'), b'old')
        self.assertEqual(prefer(b'old', b'long'), b'old')

    def test_interrupted_costs(self):
        from .packed_audit import WIN, validate_native
        records = read('interruptions')
        self.assertAlmostEqual(sum(r['user'] + r['system'] for r in records), 1047.235089)
        for r in records:
            self.assertEqual((r['image'],r['exit'],r['size']), (WIN,-9,0))
            with self.assertRaises(ValueError):
                validate_native(r)

    def test_native_tampering(self):
        from .packed_audit import validate_native
        with self.assertRaises(ValueError):
            validate_native({'image': 'not the winner'})

    def test_standalone_receipt(self):
        from .packed_audit import WIN, OUTPUT, manifest, validate_native
        row = dict(image=WIN, bytes=571232, exit=0, stderr=0, exact=True,
                   output=OUTPUT, size=3141622, files=manifest(), user=1, system=0, wall=1)
        validate_native(row)
        for key, bad in dict(exit=-9, exact=False, output='bad', files={}, stderr=1,
                             user=0, wall=0, size=0, bytes=0).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_native({**row, key: bad})

    def test_protect_previous_receipt(self):
        import tempfile
        from pathlib import Path
        from .packed_audit import native
        with tempfile.TemporaryDirectory() as d:
            saved = Path(d)/'receipt.json'
            saved.write_text('previous')
            with self.assertRaises(FileExistsError):
                native(Path(d)/'missing', Path(d), saved)
            self.assertEqual(saved.read_text(), 'previous')
