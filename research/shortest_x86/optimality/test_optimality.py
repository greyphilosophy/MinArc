import json
import unittest

from .report import HERE, KEYS, diagnostic, render
from .run import probe


class TestOptimality(unittest.TestCase):
    def test_ledger(self):
        rows = json.loads((HERE/'ledger.json').read_text())
        for path, data in render(rows).items():
            self.assertEqual((HERE/path).read_text(), data)
        rows['news']['context'][0] += 305
        self.assertIn('control | 0 |', render(rows)['results.md'].split('| news |')[1].splitlines()[0])

    def test_table(self):
        self.assertEqual(diagnostic(bytes([0,0,1,1,0])), [1,1,1,1])

    def test_recovery(self):
        raw = bytes(range(256))*2 + bytes(5000) + b'\xff'*1024
        for mode in KEYS:
            _, _, (elf, stream) = probe(('test', raw, mode))
            self.assertGreater(elf, stream)
