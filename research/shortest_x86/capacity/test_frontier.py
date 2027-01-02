import json
from pathlib import Path
import unittest
from . import frontier as f


class FrontierTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(Path(__file__).with_name('frontier-book1.json').read_text())
        self.rows = self.report['rows']

    def test_grid(self):
        self.assertEqual(len(set(map(tuple,f.plans()))),45)
        self.assertEqual([w*k for _,k,w,_ in f.plans()[::3]],
                         [x for k in f.COUNTS for x in (768,1536,27*k)])
        with self.assertRaises(ValueError):
            f.winners(self.rows[::-1])

    def test_recovery_ledger(self):
        winners = f.winners(self.rows)
        self.assertEqual([self.rows[i]['sha256'] for i in winners],self.report['verified'])
        self.assertEqual(min(winners,key=lambda i:min(self.rows[i]['sizes'])),self.report['selected'])
        prior = json.loads(Path(__file__).with_name('auto-book1.json').read_text())
        self.assertEqual(prior['input_sha256'],self.report['input_sha256'])
        self.assertEqual(prior['verified'],self.rows[6]['sha256'])

    def test_certificate(self):
        f.d.lean(f.proof(self.rows))
