import json
import unittest
from .bridge import HERE, generate
from .search import audit, check
from .replay import portable


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE/'shared_search.json').read_text())
        self.rows = self.data['rows']

    def test_menu(self):
        self.assertEqual(len({generate(i) for i in range(-1,48)}),49)
        self.assertIn('__builtin_sqrtf',portable(None)[0])
        with self.assertRaises(ValueError):
            generate(48)

    def test_prices(self):
        best = check(self.rows)
        self.assertEqual((best['plan'], best['total']), (1,569093))
        self.assertEqual(min(r['total'] for r in self.rows if r['hard_min_micro']>0),569100)
        self.assertGreater(self.rows[44]['hard_min_micro'],122000000)

    def test_reject_mispricing(self):
        self.rows[2]['packed'] -= 1
        with self.assertRaisesRegex(ValueError,'accounting'):
            check(self.rows)

    def test_reject_changed_selection(self):
        self.rows[1]['shared'] = 500
        with self.assertRaisesRegex(ValueError,'selection'):
            check(self.rows)

    def test_reject_wrong_reader(self):
        self.data['native'] = dict(exact=True,status=0,sha=self.rows[0]['sha'])
        with self.assertRaisesRegex(ValueError,'native'):
            audit(self.data)
