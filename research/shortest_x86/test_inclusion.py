import json
import unittest
import inclusion as inc


class Inclusion(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((inc.HERE/'inclusion.json').read_text())

    def test_budget(self):
        self.assertEqual(inc.validate(self.d),self.d['result'])
        self.assertEqual(inc.price({'a':bytes(547670),'d.zpaq':bytes(13776)}),561461)

    def test_no_promote(self):
        self.assertIsNone(inc.choose(self.d,'standalone'))
        self.assertEqual(inc.choose(self.d,'linux-source')['price'],561461)

    def test_cost_tampering(self):
        self.d['source_packages'][2]['price']-=15
        with self.assertRaises(ValueError):
            inc.validate(self.d)

    def test_coverage(self):
        self.d['source_packages'].pop()
        with self.assertRaises(ValueError):
            inc.validate(self.d)

    def test_route(self):
        geo=bytes(range(256))*400
        moved,rest=inc.split(geo)
        self.assertEqual(len(moved),4928)
        self.assertEqual(inc.restore(moved,rest),geo)
        self.assertEqual([inc.lag(j) for j in [4727,4728]],[200,328])
        with self.assertRaises(ValueError):
            inc.restore(moved[:-1],rest)

    def test_foreign_input(self):
        with self.assertRaises(ValueError):
            inc.lift(b'')
        with self.assertRaises(ValueError):
            inc.variant(b'x'*13796,b'')

    def test_pin(self):
        self.d['regenerated']='stale'
        with self.assertRaises(ValueError):
            inc.validate(self.d)
