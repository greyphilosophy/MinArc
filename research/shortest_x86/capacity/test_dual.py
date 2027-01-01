import json
from pathlib import Path
import unittest

from .dual import MODES, search


class DualTests(unittest.TestCase):
    def test_ledger(self):
        report = json.loads(Path(__file__).with_name('dual-book1.json').read_text())
        rows = report['results']
        self.assertEqual(tuple(r['name'] for r in rows[:-1]), MODES)
        for r in rows[:-1]:
            self.assertEqual(r['stream'] + r['reader'], r['total'])
            self.assertEqual(min(r['builds'].values()), r['total'])
            self.assertEqual(r['builds'][r['option']], r['total'])
        self.assertEqual(min(rows, key=lambda r: r['total'])['name'], report['selected'])
        self.assertEqual(rows[0]['total'] - rows[1]['total'], 14)

    def test_empty(self):
        with self.assertRaises(ValueError):
            search(b'')
