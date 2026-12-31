import io
import unittest
from optimization.guild_proofs import difference, emit, obligation


class Transfers(unittest.TestCase):
    def test_shared_context(self):
        row = dict(old=['delta', 'planes2', 'planes2', 'xor'],
                   new=['delta', 'planes4', 'xor'])
        pair = difference(row)
        self.assertEqual(pair, (('planes2', 'planes2'), ('planes4',)))
        self.assertIn('Planes.rewrite', obligation(*pair))

    def test_only_pointwise(self):
        def commute(op):
            return obligation(('planes2', op, 'planes2'), ('planes4', op))
        self.assertIsNotNone(commute('catalog/triangular'))
        for op in ('stride4', 'delta', 'xor', 'unknown', 'local/astrolabe/motion'):
            self.assertIsNone(commute(op))

    def test_width(self):
        with self.assertRaises(ValueError):
            emit(dict(width=4096, verified=[]), io.StringIO(), io.StringIO())

    def test_bad_matches(self):
        rows = [dict(old=[f'bp/1b0c54470102{w}{w}00020d000f01', 'xor'],
                     new=['catalog/predecessor', 'xor']) for w in ('03', '06')]
        out = io.StringIO()
        self.assertEqual(emit(dict(width=8192, verified=rows), out, io.StringIO()), 2)
        self.assertNotIn('example', out.getvalue())

    def test_deduplicate(self):
        row = dict(old=['catalog/gray'] * 4, new=['catalog/unfold-two'] * 2)
        out = io.StringIO()
        self.assertEqual(emit(dict(width=8192, verified=[row, row]), out, io.StringIO()), 0)
        self.assertEqual(out.getvalue().count('example'), 1)
