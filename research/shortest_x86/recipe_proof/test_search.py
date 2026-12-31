import json
import unittest
from . import search as s


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((s.HERE/'results.json').read_text())
        cls.settings = [None]*128
        for row in cls.data['rows']:
            cls.settings[row['key']] = (row['speed'],row['swap'])

    def modified(self, index, **changes):
        rows = self.data['rows'].copy()
        rows[index] = dict(rows[index], **changes)
        return dict(self.data, rows=rows)

    def test_counterexample(self):
        bounds, _ = s.validate(self.data, self.settings)
        self.assertLess(min(bounds), bounds[0])
        self.assertEqual(min(bounds)+s.FIXED, self.data['total'])

    def test_missing_key(self):
        with self.assertRaises(ValueError):
            s.validate(dict(self.data,rows=self.data['rows'][:-1]), self.settings)

    def test_false_cut(self):
        i = next(i for i,x in enumerate(self.data['rows']) if x['cut'])
        with self.assertRaises(ValueError):
            s.validate(self.modified(i, lower=1), self.settings)

    def test_wrong_rate(self):
        with self.assertRaises(ValueError):
            s.validate(self.modified(1,speed=0), self.settings)

    def test_fixed_reader(self):
        from ..positional.search import solve
        for i in range(8):
            words = s.masks(i)
            self.assertEqual(len(solve(words,256,1,185,False)),85)
            self.assertEqual(sorted(words), sorted(s.masks(0)))
