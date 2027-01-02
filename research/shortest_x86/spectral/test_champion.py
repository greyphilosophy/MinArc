import json
import unittest
from .champion import HERE, certify


class ChampionTests(unittest.TestCase):
    def test_prices(self):
        rows = json.loads((HERE/'champion.json').read_text())
        self.assertEqual(certify(rows),(HERE/'ChampionPrices.lean').read_text())

    def test_reject_corruption(self):
        for key,value in [('output','0'*64),('main',492914),('fixed',0),('total',569084)]:
            with self.subTest(key=key):
                data = json.loads((HERE/'champion.json').read_text())
                data['feedback'][key] = value
                with self.assertRaises(ValueError):
                    certify(data)

    def test_missing_loss(self):
        rows = json.loads((HERE/'champion.json').read_text())
        del rows['ideal_bytes']['feedback']['obj2']
        with self.assertRaises(ValueError):
            certify(rows)
