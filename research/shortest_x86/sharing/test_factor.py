import json
import unittest
from .factor import HERE, certify, published, variants


class TestFactor(unittest.TestCase):
    def test_rewrites(self):
        models = dict(variants())
        self.assertEqual(len(set(models.values())), 8)
        for i, src in models.items():
            self.assertEqual('rows[LAYERS+1]' in src, bool(i & 2))
            self.assertEqual(src.count('gain.i='), 1 if i & 1 else 2)
            self.assertEqual('sigmoid(float &z' in src, i & 5 == 5)
            self.assertEqual(src.count('z=z>8?8:z< -8?-8:z;'), 1 if i & 4 else 2)

    def test_evidence(self):
        self.assertEqual(published()['mask'], 0)
        data = json.loads((HERE/'factor.json').read_text())
        self.assertEqual(len(data['cold']['cuts']), 7)
        data['cold']['cuts'].pop()
        with self.assertRaises(ValueError):
            certify(data['full'], data['cold'])
