import itertools
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import grammar as g
from pasqda.joint import PROFILES, switches


class Grammar(unittest.TestCase):
    def test_exhaustive_words(self):
        counts = [0] * 16
        for length in range(9):
            for word in itertools.product(range(4), repeat=length):
                mask = sum((word.count(i) % 2) << i for i in range(4))
                self.assertEqual(g.normalize(word), mask)
                counts[mask] += 1
        self.assertEqual(counts, g.enumerate_masks())
        self.assertEqual(sum(counts) * 20, 1747620)
        self.assertEqual(len(set(g.shapes())), 160)
        for bad in ([-1], [4], [True], [0] * 9):
            with self.assertRaises(ValueError):
                g.normalize(bad)

    def test_masks(self):
        self.assertEqual(list(map(switches, PROFILES)), [0, 1, 2, 4, 8, 15])
        self.assertEqual(list(map(switches, range(16))), list(range(16)))
        with self.assertRaises(ValueError):
            switches(16)

    def test_alignment(self):
        for p, m in itertools.product(range(32), repeat=2):
            row = dict(prefix=p, fixed=10, main=m)
            for tail in (True, False):
                padding = (-(p if tail else p + m + 5702)) % 32
                self.assertEqual(g.price(row, tail), p + 10 + m + 5702 + padding)

    def receipt(self):
        return json.loads(Path(__file__).with_name('grammar.json').read_text())

    def test_tampering(self):
        r = self.receipt()
        r['rows'].pop()
        with self.assertRaises(ValueError):
            g.proof_input(r)
        r = self.receipt()
        r['rows'][0]['images'][0]['total'] -= 1
        with self.assertRaises(ValueError):
            g.proof_input(r)
        r = self.receipt()
        r['rows'][0]['prefix'] = '0,0,0,false⟩'
        with self.assertRaises((TypeError, ValueError)):
            g.proof_input(r)

    @unittest.skipUnless(shutil.which('lean'), 'requires Lean')
    def test_lean(self):
        r = self.receipt()
        g.check_report(r)
        r['rows'][r['ties'][0][0]]['cut'] = True
        failure = subprocess.run(
            ['lean', '-j1', '--stdin'], input=g.proof_input(r), text=True, capture_output=True
        )
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn('false', failure.stdout)
