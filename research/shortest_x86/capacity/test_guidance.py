import json
import unittest
from pathlib import Path
from . import guidance as g
from . import discovery as d


class Tests(unittest.TestCase):
    def setUp(self):
        self.report=json.loads(Path(__file__).with_name('guidance-book1.json').read_text())
        self.rows=self.report['rows']

    def test_control(self):
        old=json.loads(Path(__file__).with_name('temporary-book1.json').read_text())
        self.assertEqual(old['input_sha256'],self.report['input_sha256'])
        self.assertEqual(old['rows'][old['selected']]['sha256'],self.rows[0]['sha256'])

    def test_temporal(self):
        for i,(r,t) in enumerate(g.GRID):
            self.assertEqual(len(self.rows[i]['loss_bits']),4)
            if r and t<4:
                match=g.GRID.index((r,4))
                self.assertEqual(self.rows[i]['loss_bits'][:t],self.rows[match]['loss_bits'][:t])

    def test_prices(self):
        for row in self.rows:
            self.assertEqual(row['stream']+row['reader'],min(row['builds'].values()))
            self.assertEqual(row['total'],row['stream']+row['reader'])
        self.assertEqual([self.rows[i]['sha256'] for i in g.leaders(self.rows)],self.report['verified'])
        self.assertEqual(self.report['selected'],min(range(len(self.rows)),key=lambda i:self.rows[i]['total']))

    def test_certificate(self):
        d.lean(g.proof(self.rows))
