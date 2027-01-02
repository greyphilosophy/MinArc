import json
from pathlib import Path
import unittest
from . import corpus_order as small, document_order as doc, order_certificate as cert


class OrderingTests(unittest.TestCase):
    def test_empty_duplicates(self):
        files = [b'',b'alpha', b'alpha', b'', b'beta']
        blob,report = doc.optimize(files)
        self.assertEqual(doc.decode(blob),files)
        self.assertLessEqual(report['total'],report['ordered'])
        with self.assertRaises(ValueError):
            doc.decode(blob+b'x')

    def test_reject_overlap(self):
        files = [b'ab',b'cd']
        blob = small.encode(files,[[1],[0]],2)
        self.assertEqual(small.decode(blob),files)
        with self.assertRaises(ValueError):
            small.decode(blob[:12]+bytes([17])+blob[13:])

    def test_search(self):
        # Compare independent interval DP against all 261 Lean-generated plans.
        files = [b'cat'*10,b'dog'*17,b'cat'*9,b'kitten',b'dog'*13]
        plans = json.loads(Path(__file__).with_name('order-five.json').read_text())['ledger']
        self.assertEqual(len(plans),261)
        best = min(len(doc.encode(files,p)) for p,_ in plans)
        blob, _ = doc.optimize(files)
        self.assertEqual(len(blob), best)

    def test_evidence(self):
        r = json.loads(Path(__file__).with_name('document-order.json').read_text())
        edges = {(a,b,c):v for a,b,c,v in r['edges']}
        plan,price,count = doc.search(14, edges)
        self.assertEqual((plan,price+58,count),(r['plan'],r['total'],r['states']))
        cert.source(r)
        r['edges'].pop()
        with self.assertRaises(ValueError):
            cert.source(r)
