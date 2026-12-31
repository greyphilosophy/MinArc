import unittest
from . import search as s


class Closure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = s.controls()

    def test_exact_missing_jobs(self):
        self.assertEqual(s.plan(self.rows), ['cross4096+classes','count4096+classes'])

    def test_reject_premature_minimum(self):
        with self.assertRaisesRegex(ValueError, 'is false'):
            s.certify(self.rows, min(self.rows,key=lambda x:x['total']))

    def test_no_duplicate_layout(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            s.literal(self.rows + self.rows[:1])

    def test_composition(self):
        self.assertEqual(s.generate('large+classes'), s.sil.generate('classes'))
        for rule in ('count4096','cross4096'):
            src, _ = s.generate(rule+'+classes')
            self.assertIn('++vocab[id].uses', src)
            self.assertIn('affinity[64][64]', src)
            self.assertIn('useBias' if rule == 'count4096' else 'ageBonus[1024]', src)
        with self.assertRaises(ValueError):
            s.generate('large+unknown')
