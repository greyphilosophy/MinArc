from unittest import TestCase

from .inverse import check


class InverseTest(TestCase):
    def test_magnitude_and_coverage(self):
        rows = [(t, s, 2-(t == 15*s), 15, 493532 if t == 15 else 493023)
                for t in range(16) for s in range(2)
                if (t >> (2*s)) & 3 != 3*s or t == 15*s]
        rows[rows.index((3, 0, 2, 15, 493023))] = (3, 0, 2, 10, 493316)
        self.assertEqual(check(rows, 'shared4096')[:2], (0, 0))
        with self.assertRaises(ValueError):
            check(rows[:-1], 'shared4096')
        with self.assertRaises(ValueError):
            check(rows[:-1]+rows[:1], 'shared4096')
