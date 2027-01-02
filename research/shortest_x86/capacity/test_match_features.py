import json
from pathlib import Path
import unittest

from . import match_features as mf


class MatchTests(unittest.TestCase):
    def test_limits(self):
        with self.assertRaises(ValueError):
            mf.search(b'abc')
        with self.assertRaises(ValueError):
            mf.dual.build_plan(b'abcd', 'bad', (1, 32, 27), verify=True,
                               match_feature=3)

    def test_standalone(self):
        # Only the reader differs until a full context repeats.
        data = bytes(range(256))
        _, report = mf.search(data)
        self.assertEqual(len({tuple(r['loss_bits']) for r in report['rows']}), 1)
        # Overlapping zeroes, divergent continuations and repeated binary text.
        data = bytes(128) + (b'abcd1234abcd9876' + bytes(range(256)))*6
        blob, report = mf.search(data)
        self.assertEqual(len({tuple(r['loss_bits']) for r in report['rows']}), 3)
        self.assertEqual(len(blob), min(r['total'] for r in report['rows']))

    def test_minima(self):
        root = Path(__file__).parent
        previous = json.loads((root/'residual-tokens.json').read_text())
        results = json.loads((root/'match-features.json').read_text())
        proofs = (root/'MatchFeatures.lean').read_text()
        for name in ('book1', 'obj2', 'pic'):
            case = results[name]
            rows = case['rows']
            self.assertEqual(case['input_sha256'], previous[name]['input_sha256'])
            self.assertEqual(rows[0]['sha256'], previous[name]['rows'][0]['sha256'])
            self.assertEqual(tuple(r['name'] for r in rows), mf.MODES)
            totals = []
            for r in rows + previous[name]['rows'][1:]:
                self.assertEqual(r['reader'] + r['stream'], r['total'])
                self.assertEqual(min(r['builds'].values()), r['total'])
                self.assertIsNotNone(r['decode'])
                totals.extend(r['builds'].values())
            self.assertEqual(len(totals), 18)
            self.assertEqual(min(rows, key=lambda r: r['total'])['name'], case['selected'])
            self.assertIn(f'def {name} : List Nat := {totals}', proofs)
            self.assertIn(f'theorem {name}Min : Minimum {name} {min(totals)} ', proofs)
