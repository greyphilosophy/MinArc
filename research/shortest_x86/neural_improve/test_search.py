import json
import unittest
from .search import HERE, descend, neighbors, validate


class NeuralImproveTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE/'results.json').read_text())

    def test_prices(self):
        self.assertEqual(validate(self.data)['total'], 570997)
        self.assertEqual(self.data['path'], [0, 5])
        self.assertEqual(descend(lambda _: 17), [0])

    def test_policy_changes_after_move(self):
        path = descend(lambda i: abs(7-i))
        self.assertEqual(path, [0, 5, 7])
        self.assertNotIn(7, neighbors(0))
        self.assertIn(7, neighbors(5))

    def test_bad_mask(self):
        self.data['rows'][1]['mask'] ^= 1
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_bad_projection_preserves_totals(self):
        cells = self.data['rows'][1]['cells']
        cells[0], cells[1] = cells[1], cells[0]
        self.data['rows'][1]['mask'] = sum((b<a)<<k for k,(a,b) in enumerate(cells))
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_missing_neighbor(self):
        self.data['rows'].pop()
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unpaid_header(self):
        self.data['rows'][2]['total'] -= 12
        with self.assertRaises(ValueError):
            validate(self.data)
