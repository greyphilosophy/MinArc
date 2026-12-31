"""No corpus, toolchain, or native code execution required."""
import unittest

from audit import audit, evidence


class Evidence(unittest.TestCase):
    def setUp(self):
        self.data = evidence()

    def test_verified_selection(self):
        self.assertEqual(audit(self.data), 572801)

    def test_same_length_different_program(self):
        self.data['receipt']['elf'] = '0' * 64
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_changed_slice(self):
        self.data['receipt']['files'][3]['offset'] += 1
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_missing_build(self):
        self.data['joint']['rows'].pop()
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_overhead_included(self):
        self.data['joint']['rows'][0]['packed'] -= 1
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_timeout_is_not_success(self):
        self.data['meter']['exit'] = 124
        with self.assertRaises(ValueError):
            audit(self.data)


if __name__ == '__main__':
    unittest.main()
