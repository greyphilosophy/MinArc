import unittest
from suites import FULL, select


class Plan(unittest.TestCase):
    def test_fallback(self):
        for paths in ([], ['unknown'], ['core/run.cpp'], ['README.md', 'lean-toolchain'],
                      ['.github/workflows/test.yml'], ['proofs/axioms.inc']):
            self.assertEqual(select(paths), FULL)

    def test_docs(self):
        self.assertFalse(select(['RESULTS.md', 'evidence/external-baselines.jsonl']))

    def test_union(self):
        self.assertEqual(select(['test_partial.py', 'research/shortest_x86/hurwitz/test_auto.py']), FULL)
        self.assertEqual(select(['test_spatial.py']), {'core', 'images'})
        self.assertEqual(select(['proofs/ArithmeticCoder.lean']),
                         {'core', 'optimizer', 'conformance'})
