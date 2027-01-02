import json
from pathlib import Path
import re
import unittest

from .width_sweep import summarize


class SweepTests(unittest.TestCase):
    def test_all_build_prices(self):
        here = Path(__file__).parent
        report = json.loads((here/'width-book1.json').read_text())
        self.assertEqual(report['sha256'], json.loads((here/'dual-book1.json').read_text())['sha256'])
        rows = report['prices']
        self.assertEqual([r[0] for r in rows], list(range(1, 257)))
        size = min(min(r[2:]) for r in rows)
        winners = [r[0] for r in rows if min(r[2:]) == size]
        self.assertEqual(size, report['minimum'])
        self.assertEqual(winners, report['winners'])
        self.assertEqual(winners, [r['width'] for r in report['verified']])
        lean = (here/'WidthSweep.lean').read_text()
        self.assertIn(f'validate {winners} {size} 1 measured', lean)
        streams = lean.split("def streams : List Nat := ", 1)[1].splitlines()[0]
        self.assertEqual(json.loads(streams), [r[1] for r in rows])
        prices = re.findall(r'⟨(\d+),(\d+),(\d+),(\d+)⟩', lean)
        self.assertEqual([list(map(int, p)) for p in prices],
                         [[w, a, b, c] for w, _, a, b, c in rows])

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            summarize(b'data', [])

    def test_ties_and_costs(self):
        rows = [dict(width=i, experts=4, total=17, reader=7, stream=10,
                     option='', builds={'': 17, '-fno-tree-ter': 18, '-fno-inline': 19})
                for i in range(1, 257)]
        self.assertEqual(len(summarize(b'data', rows)['winners']), 256)
        rows[0]['stream'] += 1
        with self.assertRaises(ValueError):
            summarize(b'data', rows)
