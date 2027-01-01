"""No private inputs needed."""
from copy import deepcopy
import json
import unittest

from . import full


class Standalone(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((full.HERE/'calgary.json').read_text())

    def test_prices(self):
        self.assertEqual(full.audit_prices()['offers'], [1151558, 1151550])

    def test_bad_charge_or_replay(self):
        for key in ('rank','residual','packed','side','loader_net','total'):
            data = deepcopy(self.report)
            data['rows'][1][key] += 1
            with self.assertRaises(ValueError):
                full.audit_prices(data)
        self.report['rows'][2]['native']['exact'] = False
        with self.assertRaises(ValueError):
            full.audit_prices(self.report)

    def test_select(self):
        rows = self.report['rows']
        for idx in (1,2):
            trial = deepcopy(rows)
            trial[idx]['total'] = 569172
            self.assertIs(full.select(trial), trial[idx])
            trial[idx]['total'] += 1
            self.assertIs(full.select(trial), trial[0])
        with self.assertRaises(ValueError):
            full.select(rows[:2])
