import copy
import unittest
import inline_match as inline


class InlineTest(unittest.TestCase):
    def test_receipt(self):
        a = inline.receipt(15)
        inline.check(a)
        for row in a['rows']:
            self.assertEqual(row['total'],row['main']+61760+row['packed']+row['loader'])
            self.assertLessEqual(row['hits'],row['votes'])
            self.assertLessEqual(row['votes'],inline.N)
        for name in ('levels','main'):
            other=copy.deepcopy(a)
            other['control'][name]=''
            with self.assertRaises(ValueError):
                inline.check(other)
        for name in ('output_sha256','image_sha256'):
            other=copy.deepcopy(a)
            other['verified'][name]=''
            with self.assertRaises(ValueError):
                inline.check(other)

    def test_selection(self):
        a=inline.receipt(15)
        a['rows'][1]['key']=[0,0,0]
        with self.assertRaises(ValueError):
            inline.check(a)
