import json
from pathlib import Path
import unittest
from . import synthesis as s


class SynthesisTest(unittest.TestCase):
    def test_lag_and_tie(self):
        a = s.measure(b'abab',1)
        self.assertEqual((a['rank'],a['mass'],a['fine'],a['paired'],a['pooled']),
                         (2,2,4,4,2))
        self.assertEqual(a['table'][97],0)
        self.assertEqual(a['table'][98],1)
        self.assertEqual(s.measure(b'abab',4)['rank'],1)

    def test_clamp_and_deduplicate(self):
        stats = [dict(mass=m,rank=27,lag=i,table=[0]*256)
                 for i,m in enumerate([0,100],1)]
        self.assertEqual([p for p,_ in s.plans(stats,100)],
                         [[0,27,0,0],[1,27,1,27],[2,27,31,27]])

    def test_measured(self):
        report = json.loads(Path(__file__).with_name('synthesis-book1.json').read_text())
        s.certify(report)
        report['rows'].pop()
        with self.assertRaises(ValueError):
            s.certify(report)
