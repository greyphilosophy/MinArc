import json
from pathlib import Path
import unittest

from . import discovery as d


class TestDiscovery(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name('discovery-book1.json').read_text())
        self.rows = self.data['rows']

    def test_recheck(self):
        d.lean(d.certificate(self.rows, self.data['selected']))

    def test_prices(self):
        rows = self.rows
        self.assertEqual(len({tuple(r['plan']) for r in rows}), len(rows))
        baseline = next(r for r in rows if r['plan'] == [1,4,104,2])
        old = json.loads(Path(__file__).with_name('width-book1.json').read_text())
        self.assertEqual(old['sha256'], self.data['sha256'])
        self.assertEqual(baseline['sha256'], old['verified'][0]['sha256'])
        winner = rows[self.data['selected']]
        self.assertEqual(winner['sha256'], self.data['verified'])
        self.assertEqual(winner['stream'] + self.data['reader'], self.data['total'])
        self.assertEqual(min(min(r['sizes']) for r in rows), self.data['total'])
        self.assertEqual(winner['sizes'][d.OPTIONS.index(self.data['option'])], self.data['total'])

    def test_reject_unsafe_literals(self):
        self.rows[0]['plan'][0] = 'invalid'
        with self.assertRaises(ValueError):
            d.certificate(self.rows, 0)
        with self.assertRaises(ValueError):
            d.literal([dict(stream=2, sizes=[1, 2, -3])])

    def test_input_bound(self):
        with self.assertRaises(ValueError):
            d.search(b'')
