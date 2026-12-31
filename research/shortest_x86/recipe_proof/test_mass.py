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

    def test_unpriced_alternative(self):
        from unittest.mock import patch
        from . import alternative
        inner = b'AAAB' + bytes(m.s.TAIL)
        with self.assertRaises(ValueError):
            alternative.discover(inner,100)
        with patch.object(m.s, 'INNER', m.s.digest(inner)), \
             patch.object(alternative.alu, 'discover', side_effect=AssertionError):
            lower = m.s.TAIL-4+7
            code, report = alternative.discover(inner, lower)
            self.assertIn('theorem prefixCut', code)
            self.assertNotIn('\nimport ', '\n'+code)
            import shutil
            if shutil.which('lean'):
                m.s.lean(m.s.proof_text()+code)
            self.assertEqual(report['status'], 'excluded')
            self.assertEqual(report['priced_members'], 0)
            _, report = alternative.discover(inner, lower+1)
            self.assertEqual(report['status'], 'open')
        inner = b'ABAB' + bytes(m.s.TAIL)
        with patch.object(m.s, 'INNER', m.s.digest(inner)):
            code, report = alternative.discover(inner, 1)
            self.assertEqual((code,report['status']), ('','open'))

    def test_stateful_family(self):
        from unittest.mock import patch
        from . import alternative
        from .. import state_search
        # Conflicting successors alone cannot exclude a hidden register.
        raw = b'ABAC'*20 + bytes(m.s.TAIL)
        with patch.object(m.s, 'INNER',m.s.digest(raw)):
            self.assertEqual(alternative.stateful(raw,1)[1]['status'],'open')
        seq = b''.join(bytes((255,i//256,i%256)) for i in range(257))
        raw = seq + bytes(m.s.TAIL)
        with patch.object(m.s, 'INNER',m.s.digest(raw)), \
             patch.object(state_search,'candidates',side_effect=AssertionError):
            floor = len(raw)-1
            proof,r = alternative.stateful(raw,floor)
            self.assertIn('statePrefixCut',proof)
            import shutil
            if shutil.which('lean'):
                m.s.lean(m.s.proof_text()+proof)
            self.assertEqual(r['status'],'excluded')
            self.assertEqual(r['priced_members'],0)
            self.assertEqual(alternative.stateful(raw,floor+1)[1]['status'],'open')
            shared,_ = alternative.stateful(raw,1,shared=True)
            self.assertNotIn('namespace WideALU',shared)
        with self.assertRaises(ValueError):
            alternative.stateful(raw,1)
