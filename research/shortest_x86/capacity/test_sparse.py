import json
from pathlib import Path
import unittest
from . import sparse as s


class SparseTest(unittest.TestCase):
    def test_capacity(self):
        plans = s.grid()
        self.assertEqual(len(plans),16)
        for available,k,b,w in plans:
            self.assertEqual(w,30)
            seen = set()
            for byte in range(256):
                route = ((byte*2654435761) & 0xffffffff)%b
                selected = [j if j<k-8 else j+8*route for j in range(k)]
                self.assertEqual(len(set(selected)),k)
                seen.update(selected)
            self.assertEqual(seen,set(range(available)))

    def test_bad_count(self):
        with self.assertRaises(ValueError):
            s.ph.dual.build_plan(bytes(4),"mixed",(1,32,30),verify=False,banks=2,
                                 regional=(4,0),phase=(64,3.75,32768),guide=(8,1))
        with self.assertRaises(ValueError):
            s.build(bytes(4),[33,32,1,30])
        with self.assertRaises(ValueError):
            s.search(bytes(3))

    def test_prices(self):
        path = Path(__file__).with_name('sparse-book1.json')
        report = json.loads(path.read_text())
        rows = report['rows']
        self.assertEqual(report['selected'],min(range(16), key=lambda i:min(rows[i]['sizes'])))
        old = json.loads(path.with_name('nonlinear-book1.json').read_text())
        self.assertEqual(old['input_sha256'],report['input_sha256'])
        self.assertEqual(rows[4]['sha256'],old['rows'][old['selected']]['sha256'])
        s.certify(report)
        rows.reverse()
        with self.assertRaises(ValueError):
            s.proof(report)
