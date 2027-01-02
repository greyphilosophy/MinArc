import json
from pathlib import Path
import unittest
from . import autonomous as a


class AutoTests(unittest.TestCase):
    def test_boundary(self):
        for k in (8,16):
            self.assertIn((1,k*2,16,6),list(a.edits((1,k,32,6),4)))
        self.assertFalse(a.valid((1,64,16,6)))
        self.assertFalse(a.valid((1,32,64,6)))

    def test_no_duplicates(self):
        p = [1,8,31,6]
        plans = a.propose([p,p], [dict(plan=p,sizes=[1])], 10, 2)
        self.assertNotIn(p,plans)
        self.assertEqual(len(set(map(tuple,plans))),10)

    def test_book(self):
        r = json.loads(Path(__file__).with_name('auto-book1.json').read_text())
        rows = r['rows']
        self.assertTrue(all(a.valid(x['plan']) for x in rows))
        a.d.lean(a.proof(rows,r['neural_index']))
        self.assertEqual(r['total'],min([r['fast_bytes']]+[min(x['sizes']) for x in rows]))
