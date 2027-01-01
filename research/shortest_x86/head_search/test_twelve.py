import unittest
from . import twelve as t
from .search import audited_menu


class TwelveTests(unittest.TestCase):
    def test_order(self):
        self.assertEqual(len(t.SIZES),12)
        self.assertEqual(set(t.SIZES)-set(t.BASE),set(audited_menu()))
        self.assertEqual(tuple(t.SIZES)[:4],('single_keep','incumbent','h00','shared22000'))
        for n in t.BASE:
            self.assertNotIn('sqrtss', t.control(n)[0])

    def test_receipts(self):
        row = dict(name='h15', main=493339, forecast='a'*64)
        t.verify_receipt(row,'h15','a'*64)
        with self.assertRaises(ValueError):
            t.verify_receipt(row,'h11','a'*64)
        with self.assertRaises(ValueError):
            t.verify_receipt(row,'h15','b'*64)
        with self.assertRaises(ValueError):
            t.verify_receipt(dict(row,main=493338),'h15','a'*64)

    def test_partial(self):
        with self.assertRaises(ValueError):
            t.measure({}, {})

    def test_measurements(self):
        rows = t.json.loads((t.o.HERE/'twelve.json').read_text())
        t.check_reference(rows)
        self.assertEqual(rows[-1]['floor'],rows[-1]['replay'])
        self.assertEqual(rows[3]['replay']-rows[-1]['replay'],8234)
        rows[6]['sha256'] = rows[5]['sha256']
        with self.assertRaises(ValueError):
            t.check_reference(rows)
