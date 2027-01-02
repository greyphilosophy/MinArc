import json
from pathlib import Path
import unittest
from . import nonlinear as n


class NonlinearTest(unittest.TestCase):
    def test_support_and_padding(self):
        self.assertEqual(n.relation(b'a'*256,8),[])
        self.assertEqual(n.relation(b'a'*257,8),[[97,97]])
        self.assertEqual(n.relation(bytes(256),8),[[0,0]])
        self.assertEqual(n.widths(n.bounds(b'abcd')),[27])

    def test_rectangle(self):
        self.assertEqual(len(n.witness([[0,0],[1,1]])),2)
        self.assertEqual(len(n.witness([[0,0],[1,1],[0,1],[1,0]])),1)

    def test_book1(self):
        r = json.loads(Path(__file__).with_name('nonlinear-book1.json').read_text())
        self.assertEqual(n.widths(r['stats']),[27,20,21,22,30,31,32,33])
        for s in r['stats']:
            self.assertEqual(n.witness(s['edges']),s['witness'])
        n.certify(r)
        r['rows'].pop()
        with self.assertRaises(ValueError):
            n.proof(r)
