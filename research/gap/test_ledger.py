"""Offline checks using two measured MinArc traces and a synthetic reference."""
import json
import unittest

from . import ledger


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((ledger.ROOT / 'evidence/order-trace.json').read_text())
        # Exercise the reference parser without fetching or running a decoder.
        labels = ['init']
        for name in self.raw['ablation']['order']:
            if name == 'geo':
                labels.append('samples')
            labels.extend(['primary', name])
        self.raw['champion'] = [
            f'{label} {4+i} {2*i} {i}.0 {i}.0 100' for i, label in enumerate(labels)
        ]

    def test_order_and_framing(self):
        result = ledger.analyze(self.raw)
        rows = {r['name']: r for r in result['rows']}
        self.assertEqual(set(rows), set(ledger.SIZES))
        self.assertEqual(rows['book2']['order_bits'], -10720)
        self.assertEqual(rows['paper2']['order_bits'], 11698)
        self.assertEqual(rows['geo']['champion']['bits'], 24)
        self.assertEqual(rows['geo']['champion']['header']['decisions'], 2)
        self.assertEqual(result['frames'][:2], [[856, 267, 192, 32, 5], [856, 277, 192, 32, 7]])
        self.assertEqual(sum(r['order_bits'] for r in rows.values()) - 12, 211 * 8)
        for row in rows.values():
            self.assertEqual(row['gap_bits'], row['order_bits'] + row['remainder_bits'])

    def test_invalid_reference(self):
        lines = self.raw['champion']
        for bad in (lines[:-1], lines + lines[:1], lines[::-1],
                    lines[:-1] + ['pic 498867 100 50 50 100'],
                    lines[:-1] + ['pic 1 100 50 50 100']):
            with self.assertRaises(ValueError):
                ledger.analyze(dict(self.raw, champion=bad))

    def test_tampered_trace(self):
        for key in ('original', 'alternate'):
            for index, replacement in ((0, '1 1 1 1 1'), (-2, 'end 0 0'), (-1, 'verified bad')):
                lines = self.raw[key].copy()
                lines[index] = replacement
                with self.assertRaises(ValueError):
                    ledger.analyze(dict(self.raw, **{key: lines}))
        self.raw['ablation']['recovered'] = 'bad'
        with self.assertRaises(ValueError):
            ledger.analyze(self.raw)

    def test_manual_only(self):
        workflow = (ledger.ROOT / '.github/workflows/calgary-charge.yml').read_text()
        trigger = workflow.split('\non:\n', 1)[1].split('\nconcurrency:', 1)[0]
        self.assertEqual(trigger.strip(), 'workflow_dispatch:')
