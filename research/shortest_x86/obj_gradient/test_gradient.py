import unittest
from .audit import HERE, proof, rows


class GradientTest(unittest.TestCase):
    def test_witness(self):
        text = (HERE/'results.csv').read_text()
        self.assertEqual(proof(text), (HERE/'GradientPrices.lean').read_text())
        menu = rows(text)
        self.assertEqual(min(menu[1:-1], key=lambda row: row[4])[0], 'opcode_sign')
        self.assertEqual(menu[0][4] - menu[-1][4], 163)

    def test_relabelled_interaction(self):
        text = (HERE/'results.csv').read_text()
        with self.assertRaisesRegex(ValueError, 'witness labels'):
            rows(text.replace('sign_lane,', 'unrelated,'))

    def test_invalid_step_or_missing_control(self):
        text = (HERE/'results.csv').read_text()
        for invalid in (text.replace(',3,492839,', ',4,492839,'),
                        text.replace('baseline,', 'joint,')):
            with self.assertRaises(ValueError):
                rows(invalid)
