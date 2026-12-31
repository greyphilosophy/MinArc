import unittest,json
import typeset as t

class TestWidth(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((t.HERE/'typeset.json').read_text())

    def test_minimum(self):
        self.assertEqual(t.audit(self.d),571740)

    def test_receipt(self):
        for part,key in [('replay','sha'),('replay','bytes')]:
            with self.subTest(key=key):
                d=json.loads(json.dumps(self.d))
                d[part][key]=0
                with self.assertRaises(ValueError):t.audit(d)

    def test_cost(self):
        self.d['linked'][1]['packed']-=1
        with self.assertRaises(ValueError):t.audit(self.d)

    def test_width(self):
        self.d['setup']['widths'][97]=0
        with self.assertRaises(ValueError):t.audit(self.d)

    def test_missing(self):
        self.d['linked'].pop()
        with self.assertRaises(ValueError):t.audit(self.d)
