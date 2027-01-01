import json
from pathlib import Path
import tempfile
import unittest

from .clusters import discover
from .search import HERE, RULES, certificate, minimize, search


class RuleTests(unittest.TestCase):
    def test_hierarchy(self):
        rows = [[(0,1)],[(255,8192)],[(0,2)],[(255,4096)]]
        labels = discover(rows,1)
        self.assertEqual(labels[0],labels[2])
        self.assertEqual(labels[1],labels[3])
        self.assertNotEqual(labels[0],labels[1])
        self.assertEqual(labels,bytes(x>>4 for x in discover(rows,5)))
        self.assertEqual(discover([rows[0]]*3,3),bytes(3))

    def test_rules(self):
        _,states,banks,_ = minimize([i%4 for i in range(65536)])
        model = dict(start=0,states=states,banks=banks,
                     rows=[[(0,1),(255,2**24-1)],[(0,3)],[(255,1)],[(16,1),(17,19)]])
        with tempfile.TemporaryDirectory() as d:
            plans = [(1,0,5,63,3),(1,2,6,63,5),(1,0,7,63,2),(1,2,8,63,3)]
            report = search(model,Path(d)/'out',plans,('-Oz',))
            self.assertEqual(len(report['rows']),4)

    def test_evidence(self):
        report = json.loads((HERE/'shared.json').read_text())
        baseline = json.loads((HERE/'calgary.json').read_text())
        self.assertEqual(report['target'],baseline['target'])
        self.assertEqual(report['rows'][0]['sha'],baseline['winner'])
        self.assertEqual(certificate(report,RULES),(HERE/'SharedPrices.lean').read_text())
        report['rows'].reverse()
        with self.assertRaises(ValueError):
            certificate(report,RULES)
