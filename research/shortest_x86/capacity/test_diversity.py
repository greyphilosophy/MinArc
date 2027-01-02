import json
from pathlib import Path
import unittest

from . import diversity as x


class DiversityTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(Path(__file__).with_name('diversity-book1.json').read_text())
        self.rows = self.report['rows']

    def test_control(self):
        prior = json.loads(Path(__file__).with_name('auto-book1.json').read_text())
        self.assertEqual(prior['input_sha256'],self.report['input_sha256'])
        self.assertEqual(prior['verified'],self.rows[0]['sha256'])

    def test_plan_coverage(self):
        self.assertEqual({(m,r) for m,k,w,r in x.grid()},
                         {(i,j) for i in range(16) for j in (5,6,7,8)})
        with self.assertRaises(ValueError):
            x.best(self.rows[:-1])
        with self.assertRaises(ValueError):
            x.best(self.rows[::-1])

    def test_verified_minima(self):
        winners = x.best(self.rows)
        self.assertEqual([self.rows[j]['sha256'] for j in winners],self.report['verified'])
        self.assertEqual(min(range(64),key=lambda j:min(self.rows[j]['sizes'])),
                         self.report['selected'])
        for j in winners:
            self.assertTrue(all(min(self.rows[j]['sizes']) <= min(r['sizes'])
                                for r in self.rows if r['plan'][0]==self.rows[j]['plan'][0]))

    def test_neighborhood(self):
        minima = x.local_minima(self.rows)
        self.assertEqual(self.report["local_minima"], minima)
        self.assertEqual(min(r[2] for r in minima), min(min(r["sizes"]) for r in self.rows))

    def test_proof(self):
        x.d.lean(x.proof(self.rows))
