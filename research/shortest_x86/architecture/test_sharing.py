import json
import unittest

from graph import compile_graph
from runner import ROOT, SEED
import sharing


class SharingTests(unittest.TestCase):
    def test_closure(self):
        # Same grammar shape as the control, without any external corpus.
        src = (SEED/'adaptive_expert.h').read_text()
        plan = compile_graph(src, (4, 0, 1))
        with self.assertRaises(ValueError):
            sharing.rewrite(plan.replace('finalP=x/(x+', 'finalP=x/(x+1+'), 'gain')
        variants = list(sharing.closure(plan))
        self.assertEqual(len(variants), 16)
        self.assertEqual(len({code for code, _ in variants}), 16)
        for code, path in variants:
            self.assertEqual(code.count('gain.i='), 1 if 'gain' in path else 2)
            self.assertEqual('rows[LAYERS+j]' in code, 'slots' in path)
            self.assertEqual('unsigned char routes' in code, 'byte' in path)
            self.assertEqual('256*j+routes[j]' in code, 'flat' in path)
            for rule in {'gain', 'slots', 'flat', 'byte'} - set(path):
                self.assertIn(sharing.rewrite(code, rule), {v for v, _ in variants})

    def test_evidence(self):
        best = sharing.audit()
        self.assertLess(best[3], 571259)
        data = json.loads((ROOT/'sharing.json').read_text())
        self.assertEqual(data['rows'][0][2], 13348)
        self.assertGreaterEqual(13348 - best[2], 28)
