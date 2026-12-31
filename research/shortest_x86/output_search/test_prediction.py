"""Small executable round trips and arithmetic edge cases."""
from pathlib import Path
import random
import tempfile
import unittest

from predict import build, tokens


class PredictionTest(unittest.TestCase):
    def test_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            rng = random.Random(19)
            for i, data in enumerate((b'\xff', b'\0'*2048, bytes(range(256))*4,
                                      rng.randbytes(4097), b'abracadabra'*73,
                                      b'\x80\0\xff'*80, b'Hello WORD '*22, b'\x01')):
                with self.subTest(i=i):
                    image, row = build(work, data, data, i, False)
                    self.assertEqual(row['bytes'], row['packet']+row['overhead'])
                    self.assertEqual(image[:4], b'\x7fELF')
                    self.assertIn((work/'packet').read_bytes(), image)

    def test_grammar(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            sample = random.Random(1).randbytes(40000)
            data = sample + sample[:256] + bytes(range(256))*2 + b'z'*120
            stream = tokens(work, data)
            _, row = build(work, data, stream, 5, True)
            self.assertEqual(row['source'], len(stream))

    def test_split(self):
        for width in (1, 2, 4095, 4096, 4097, 2**24, 2**32-1):
            for p in range(1,4096):
                mid = (width >> 12)*(4096-p)
                self.assertTrue(0 <= mid < width)


if __name__ == '__main__':
    unittest.main()
