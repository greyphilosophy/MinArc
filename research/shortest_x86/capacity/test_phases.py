import json
import unittest
from pathlib import Path
from . import phases


def report(name):
    return json.loads(Path(__file__).with_name(name+'-book1.json').read_text())


class Tests(unittest.TestCase):
    def setUp(self):
        self.record = report('phases')
        self.rows = self.record['rows']

    def test_control(self):
        old = report('guidance')
        self.assertEqual(self.rows[0]['sha256'], old['rows'][old['selected']]['sha256'])
        self.assertEqual(min(self.rows[0]['sizes']), 243849)

    def test_switch(self):
        positions = {}
        for row in self.rows:
            a, b, s, limit = row['plan']
            key = a, s, limit
            self.assertEqual(positions.setdefault(key, row['switch']), row['switch'])
        for a in (9, 11):
            for s in range(1, 5):
                self.assertEqual(positions[a,s,0], 768771//4)
                times = [positions[a,s,t] for t in (65536,131072,262144)]
                self.assertTrue(0 < times[0] < times[1] < times[2] < 768771)

    def test_prices(self):
        ids = phases.leaders(self.rows)
        self.assertEqual(len(ids), 16)
        self.assertEqual([self.rows[i]['sha256'] for i in ids], self.record['verified'])
        for row in self.rows:
            self.assertEqual(len(row['sizes']), 3)
            self.assertGreater(min(row['sizes']), row['stream'])
        self.assertEqual(self.record['selected'],
                         min(range(64), key=lambda i:min(self.rows[i]['sizes'])))
        with self.assertRaises(ValueError):
            phases.proof(self.rows[:-1])

    def test_certificate(self):
        phases.d.lean(phases.proof(self.rows))
