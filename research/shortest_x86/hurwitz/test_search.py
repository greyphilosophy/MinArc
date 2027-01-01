import json
import tempfile
import unittest
from . import search as s


class Hurwitz(unittest.TestCase):
    def test_prices(self):
        data=json.loads((s.HERE/'results.json').read_text())
        self.assertTrue((s.HERE/'Hurwitz.lean').read_text().endswith(s.certificate(data)))
        proofs=(s.HERE/'Guarantees.lean').read_text()
        order=[row['mode'] for row in data['rows']]
        self.assertIn(f'def order : List Mask := {order}',proofs)
        self.assertIn(f'def losses : List (List Nat) :=\n  {s.costs()}',proofs)
        seen=[]
        for row in data['rows']:
            self.assertEqual(s.priority(seen),row['mode'])
            seen.append(row)
        data['rows'].pop()
        with self.assertRaises(ValueError):
            s.audit(data)

    def test_reader(self):
        data=bytes(range(256))*3+b'word WORD words '*100+b'\xff'*1024
        with tempfile.TemporaryDirectory() as tmp:
            w=s.Path(tmp)
            (w/'tables.h').write_text(s.tables())
            for mode in (0,3,15):
                s.trial(w,data,mode)

    def test_grid(self):
        weights,totals,loss=s.grid()
        self.assertEqual(totals,[11131,4858,6254,802])
        self.assertTrue(all(min(row)>0 for row in weights))
        self.assertEqual(min(range(4),key=lambda j:loss[j][0]),2)
