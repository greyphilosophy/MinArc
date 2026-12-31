import random
import unittest
from distant import discover, progressions, transform, choose


class DistantTest(unittest.TestCase):
    def test_hidden(self):
        r = random.Random(41)
        data = bytearray(r.randbytes(12000))
        for k, i in enumerate((73, 910, 2092)):
            j = i + 6101 + k*7
            data[j:j+384] = data[i:i+384]
            data[j+123] ^= 5
        source = bytes(data)
        rows = discover(source)
        self.assertIn((6101, 7), [(a, d) for a, d, _ in progressions(rows)])
        self.assertEqual(transform(transform(source, rows), rows, True), source)

    def test_overlap(self):
        data = random.Random(11).randbytes(400)
        rows = [(3, 190, 42), (204, 110, 61)]
        self.assertEqual(transform(transform(data, rows), rows, True), data)

    def test_noise_and_constants(self):
        for data in (b'', b'a'*5000, random.Random(8).randbytes(32768)):
            self.assertFalse(discover(data))

    def test_cost(self):
        old = dict(bytes=500)
        for price in (499, 500, 501):
            new = dict(bytes=price)
            self.assertIs(choose([old, new]), new if price < 500 else old)

    def test_negative_step(self):
        rows = [(0, 150, 600), (200, 150, 590), (400, 150, 580)]
        self.assertEqual(list(progressions(rows)), [(600, -10, rows)])
        rows[-1] = (400, 150, 581)
        self.assertFalse(list(progressions(rows)))

    def test_native_reader(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from distant import reader
        from predict import build
        data = random.Random(99).randbytes(1200)
        rows = [(0, 140, 600), (200, 140, 590), (400, 140, 580)]
        source = transform(data, rows)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            header = ('#define enrich(h,i,a) ((void)0)\n#ifndef ENCODE\n'
                      'static void restore(void) {' + reader((600, -10, rows)) +
                      '}\n#endif\n')
            (root/'residual.h').write_text(header)
            _, row = build(root, data, source, 0, False, definitions=['-DRESIDUAL', '-I.'])
            self.assertEqual(row['bytes'], row['packet'] + row['overhead'])
