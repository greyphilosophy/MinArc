import random
import tempfile
import unittest
from pathlib import Path

from invent import build, definitions, generate, region, synthesize
from test_sequence import fork


class InventTests(unittest.TestCase):
    def test_xor(self):
        rng = random.Random(80)
        stream = bytearray(rng.randbytes(37))
        for i in range(37, 8192):
            stream.append(stream[i-1] ^ stream[i-37] ^ (rng.randrange(256) if i%53 == 0 else 0))
        levels = synthesize(bytes(stream), 37)
        self.assertEqual(levels[0]['leaders'][0][1], '(data[i-1]^data[i-37])')

    def test_bounds(self):
        for w in (0, 1, 256):
            with self.assertRaises(ValueError):
                synthesize(bytes(1024), w)
        self.assertEqual(synthesize(bytes(1024), 7), [])

    def test_native(self):
        part = random.Random(81).randbytes(1024)
        data = fork() + part
        screen = [dict(start=len(data)-len(part), size=len(part), width=23, failed=True)]
        code, log = generate(data, screen, 3)
        self.assertEqual(len(log[0]['levels']), 3)
        self.assertIn('h[16]=255u', code)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'residual.h').write_text(code)
            flags = definitions((1, 3), *region(data)) + ['-DRESIDUAL', '-I.']
            build(folder, data, data, 9, False, definitions=flags)


if __name__ == '__main__':
    unittest.main()
