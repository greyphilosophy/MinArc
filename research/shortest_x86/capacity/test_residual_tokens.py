import itertools
import json
from pathlib import Path
import unittest

from . import residual_tokens as rt


class TokenTests(unittest.TestCase):
    def test_exact_boundaries(self):
        words = [b'aaaa', b'aaab'] + [bytes([i])*4 for i in range(14)]
        for n in range(10):
            for seq in itertools.product(b'ab', repeat=n):
                data = bytes(seq)
                costs = [256*(i % 8 + 1) for i in range(n)]

                def exhaustive(i):
                    if i == n:
                        return 0
                    v = costs[i] + exhaustive(i+1)
                    if data[i:i+4] in words:
                        v = min(v, 3072 + exhaustive(i+4))
                    return v

                packed, _, price = rt.parse(data, costs, words, 97)
                self.assertEqual(price, exhaustive(0))
                out = bytearray()
                it = iter(packed[65:])
                for b in it:
                    k = next(it) if b == packed[0] else 0
                    out.extend(packed[4*k-3:4*k+1] if k else bytes([b]))
                self.assertEqual(out, data)

    def test_trace(self):
        self.assertEqual(rt.losses(b'\x00\x80'*8), [2048])
        for bad in (bytes(16), bytes(2)):
            with self.assertRaises(ValueError):
                rt.losses(bad)

    def test_standalone(self):
        data = bytes(range(256))*3
        packed, _, _ = rt.parse(data, [2048]*len(data),
                                [data[i:i+4] for i in range(16)], 255)
        blob, row = rt.build(packed, 'test', original=data)
        self.assertEqual(len(blob), row['stream'] + row['reader'])

    def test_ledger(self):
        root = Path(__file__).parent
        lean = (root/'ResidualTokens.lean').read_text()
        ledger = json.loads((root/'residual-tokens.json').read_text())
        for name in ('book1', 'obj2', 'pic'):
            case = ledger[name]
            rows = case['rows']
            self.assertEqual([r['name'] for r in rows],
                             ['plain', 'frequency', 'residual', 'replace'])
            totals = []
            for r in rows:
                self.assertEqual(r['reader'] + r['stream'], r['total'])
                self.assertEqual(min(r['builds'].values()), r['total'])
                self.assertIsNotNone(r['decode'])
                totals.extend(r['builds'].values())
            self.assertEqual(min(rows, key=lambda r: r['total'])['name'], case['selected'])
            self.assertIn(f'def {name} : List Nat := {totals}', lean)
            self.assertIn(f'theorem {name}Min : Minimum {name} {min(totals)} ', lean)
