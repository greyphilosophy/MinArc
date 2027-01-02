import unittest
from . import capacity_forecast as f


class CapacityForecastTest(unittest.TestCase):
    def test_fit(self):
        # Synthetic D(k) = 100 + 192/k.
        self.assertEqual(f.forecast(112,106),[624,618])
        self.assertEqual(f.forecast(10,10),[60,60])

    def test_backtest(self):
        r = f.load('forecast')
        f.check(r)
        test = r['retrospective']['tests'][0]
        self.assertEqual(test['train'],[240521,239806])
        self.assertEqual(test['actual'],[239762,239741])
        self.assertTrue(all(x>y for x,y in zip(test['absolute_error6'],test['carry_error6'])))
        r['retrospective']['tests'][0]['actual'][0] += 1
        with self.assertRaises(ValueError):
            f.proof(r)

    def test_moments(self):
        t = f.load('forecast')['observations']
        self.assertEqual(t['steps'],768771*8)
        self.assertEqual(t['zeros']+t['ones'],t['steps'])
        self.assertLessEqual(t['better']+t['worse'],t['reuses'])
        self.assertLessEqual(t['reuses'],64*t['steps'])
        self.assertAlmostEqual(t['effective_lanes'],64/(1+63*t['pooled_correlation']))
