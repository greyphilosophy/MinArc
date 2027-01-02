import json
from pathlib import Path
import unittest

from . import temporary as t


class TemporaryTests(unittest.TestCase):
    def setUp(self):
        p=Path(__file__).parent
        self.report=json.loads((p/'temporary-book1.json').read_text())
        self.rows=self.report['rows']
        self.controls=json.loads((p/'saturation-book1.json').read_text())['rows']

    def test_baselines(self):
        for i,old in [(0,1),(1,3)]:
            self.assertEqual(self.rows[i]['sha256'],self.controls[old]['sha256'])

    def test_coverage(self):
        ids=t.select(self.rows)
        self.assertEqual(len(ids),8)
        self.assertEqual(self.report['verified'],[self.rows[i]['sha256'] for i in ids])
        self.assertEqual(self.report['selected'],min(range(30),key=lambda i:min(self.rows[i]['sizes'])))
        with self.assertRaises(ValueError):
            t.select(self.rows[:-1])

    def test_certificate(self):
        t.d.lean(t.proof(self.rows))
