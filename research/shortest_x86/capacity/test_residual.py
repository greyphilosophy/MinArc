import json
import unittest

from .residual import HERE, MODELS, RATES, certificate, summarize


class ResidualTests(unittest.TestCase):
    def test_record(self):
        rows = json.loads((HERE/'residual.json').read_text())
        self.assertEqual(set(rows), set(MODELS))
        self.assertEqual(certificate(rows), (HERE/'ResidualPrices.lean').read_text())
        for name, (digest, main, packed) in MODELS.items():
            r = rows[name]
            self.assertEqual((r['forecast'],r['main'],r['packed']), (digest,main,packed))
            self.assertEqual(r['total'], 61369+main+packed)
            self.assertEqual(len(r['corrected_main']), 5*len(RATES))
            self.assertEqual(min(r['corrected_main']), main)
            self.assertEqual(r['max_extra_bytes_for_strict_win'], -1)

    def test_geometry_and_missing_cells(self):
        lines = [' '.join(['1']*(4**d)) for d in range(1,5)]
        lines += ['-1 256 493023']
        lines += [f'{d} {k} 493020' for d in range(5) for k in RATES]
        row = summarize('incumbent','\n'.join(lines))
        self.assertEqual(row['max_extra_bytes_for_strict_win'],2)
        for p in row['profiles']:
            self.assertEqual((p['rank'], p['greedy99']), (1,1))
        lines[-1] = lines[-2]
        with self.assertRaises(ValueError):
            summarize('incumbent','\n'.join(lines))
