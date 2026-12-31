import random
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

from . import predictor_groups as g


class Grouping(unittest.TestCase):
    def test_window_and_tail(self):
        rng = random.Random(20)
        blocks = [rng.randbytes(4096) for _ in range(8)]
        raw = b''.join(blocks*4) + b'abc'
        blob, row = g.optimize(raw)
        self.assertLess(len(blob), row['rows'][0]['total'])
        for option in row['rows']:
            self.assertEqual(option['total'], sum(option[k] for k in
                             ('framing', 'reader', 'schedule', 'payload')))

    def test_legacy(self):
        for raw in (b'', b'a'*1024):
            blob, row = g.optimize(raw)
            self.assertEqual(row['selected'], 'fast')
            self.assertEqual(blob, g.s.choose(raw)[0])

    def test_invalid_order(self):
        packet = (1).to_bytes(4, 'little') + bytes(8) + zlib.compress(b'a'*99, 9, -15)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'bad'
            g.s.write(path, g.s.image(packet, 'grouped'))
            self.assertEqual(subprocess.run([path], env={}, capture_output=True).returncode, 1)
