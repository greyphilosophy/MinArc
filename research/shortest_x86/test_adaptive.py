import json
import unittest
import adaptive as a

class TestAdaptive(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((a.HERE/'adaptive.json').read_text())

    def test_prices(self):
        prices=a.audit(self.d)
        self.assertEqual(self.d['sources'],a.fingerprints())
        self.assertEqual(min(prices.values()),self.d['certificate']['minimum'])
        self.assertEqual(len(prices),self.d['certificate']['distinct'])
        self.assertEqual(prices[self.d['certificate']['winner']],min(prices.values()))

    def test_missing_trial(self):
        self.d['fine']['rows'].pop()
        with self.assertRaises(ValueError):
            a.audit(self.d)

    def test_price_drift(self):
        self.d['builds'][1]['packed']-=1
        with self.assertRaises(ValueError):
            a.audit(self.d)

    def test_replay_drift(self):
        self.d['compact']['inner']=''
        with self.assertRaises(ValueError):
            a.audit(self.d)

    def test_wrong_update(self):
        self.d['tune']['rows'][1]['params'][0]=0
        with self.assertRaises(ValueError):
            a.audit(self.d)

    def test_transfer(self):
        self.assertEqual(self.d['tune']['target'],'3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        self.assertEqual(self.d['compact']['inner'],self.d['builds'][0]['inner'])
        self.assertEqual(self.d['builds'][0]['stream'],'f532345d8038e2c8f9375c9586c19fe4eab0a869de5d12b76dd5f0d76be44d9c')

if __name__=='__main__':
    unittest.main()
