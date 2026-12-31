import json
import unittest
from collections import Counter
from fractions import Fraction
from . import mass as m


class MassTests(unittest.TestCase):
    def test_syntax(self):
        # Independent enumeration at depth 2, retaining duplicate spellings.
        terms = []
        for depth in range(3):
            last, terms = terms, [(0, False, 2)]
            for k, long, n in last:
                terms.append((k, True, n+2))
                terms.extend((k ^ 2**i, long, n+5) for i in range(7))
                terms.extend((k ^ j, long or flag, n+b+2) for j, flag, b in last)
            expected = Counter()
            for k, flag, n in terms:
                expected[k, flag] += Fraction(1, 2**n)
            d, weights = m.prior(depth)
            self.assertEqual(expected, {k: Fraction(w, d) for k,w in weights.items()})

    def test_evidence(self):
        data = json.loads((m.s.HERE/'results.json').read_text())
        settings = [None]*128
        for row in data['rows']:
            settings[row['key']] = row['speed'], row['swap']
        for count in (0, 122, 123, 124):
            bounds, _ = m.ledger(data, settings, count)
            source, keys, units = m.proof(bounds, data['winner'], data['total'])
            self.assertEqual(len(keys), 124-count)
            self.assertEqual('theorem minimum' in source, count == 124)
            self.assertEqual(units < 256, count == 124)
        with self.assertRaises(ValueError):
            m.ledger(dict(data, rows=data['rows'][:-1]), settings, None)
        with self.assertRaises(ValueError):
            m.proof(bounds, data['winner'], data['total']-1)
        with self.assertRaises(ValueError):
            m.ledger(data, settings, 125)
