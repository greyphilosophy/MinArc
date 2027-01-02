import json
from pathlib import Path
import random
import tempfile
import unittest

from . import books, dual


class PairTests(unittest.TestCase):
    def test_lengths(self):
        with self.assertRaises(ValueError):
            books.optimize(b'', b'abcd')

    def test_boundary(self):
        rng=random.Random(31)
        a,b=rng.randbytes(10101),rng.randbytes(9933)
        expected=books.frame(a,b)
        self.assertEqual(int.from_bytes(expected[:4],'little'),len(a))
        self.assertEqual(expected[4:4+len(a)],a)
        self.assertEqual(expected[4+len(a):],b)
        with tempfile.TemporaryDirectory() as tmp:
            for i in (1,5,9,10):
                with self.subTest(i=i):
                    blob,r=books.measure(a,b,books.PLANS[i])
                    f=Path(tmp)/str(i)
                    dual.standalone.write(f,blob)
                    dual.replay(f,expected)
                    self.assertLess(r['switch'],min(len(a),len(b)))

    def test_ledger(self):
        r=json.loads(Path(__file__).with_name('books.json').read_text())
        rows=r['rows']
        books.certificate(r['singles'],rows)
        self.assertEqual(r['minimum'],min(
            sum(min(s['total'] for s in r['singles'][i::2]) for i in (0,1)),min(s['total'] for s in rows)))
        with self.assertRaises(ValueError):
            books.certificate(r['singles'],rows[:-1])
        rows[3]['reader']+=1
        with self.assertRaises(ValueError):
            books.certificate(r['singles'],rows)
