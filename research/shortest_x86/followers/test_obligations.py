import unittest

from . import audit, obligations as o


class Adversarial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = audit.candidates()
        cls.table = o.index(cls.rows)

    def test_missing_winner(self):
        with self.assertRaises(ValueError):
            o.index([r for r in self.rows if o.label(r) != 'large:columns'])

    def test_missing_composition_same_count(self):
        with self.assertRaises(ValueError):
            o.index(self.rows[:-1] + [self.rows[0]])

    def test_no_receipt(self):
        start = 'two-strong:columns'
        result = o.discover(list(self.table), self.table, {start}, start)
        self.assertEqual(result['status'], 'unresolved')
        self.assertIn('large:columns', result['unresolved'])

    def test_inferior_parameters(self):
        start = 'joint:plain'
        result = o.discover(list(self.table), self.table, {start, 'large:columns'}, start)
        self.assertEqual(result['witnesses'], [[start, 'large:columns']])
        self.assertEqual(result['bytes'], 569632)

    def test_ci_requires_closure(self):
        with self.assertRaisesRegex(ValueError, 'unresolved obligations'):
            o.require_closed(dict(status='unresolved', unresolved=['large:columns']))

    def test_lean_rejects_false_minimum(self):
        with self.assertRaisesRegex(ValueError, 'is false'):
            o.lean('''def badPrice (k : Key) : Nat := if k == (9,true) then 1 else 2
example : pending badPrice (badPrice (0,true)) = [] := by decide
''')
