import json
import re
from pathlib import Path
import unittest

from .dual import MODES, PLANS, search


class DualTests(unittest.TestCase):
    def test_ledger(self):
        report = json.loads(Path(__file__).with_name('dual-book1.json').read_text())
        rows = report['results']
        self.assertEqual(tuple(r['name'] for r in rows[:-1]), MODES)
        lean = Path(__file__).with_name("Dual.lean").read_text()
        prices = lean.split("def prices :", 1)[1].split("def totals", 1)[0]
        recorded = re.findall(r"\((\d+),\[([0-9,]+)\]\)", prices)
        self.assertEqual(len(recorded), len(MODES))
        for r, (stream, readers) in zip(rows[:-1], recorded):
            self.assertEqual((r["experts"], r["width"]), PLANS[r["name"]][1:])
            self.assertEqual(int(stream), r["stream"])
            self.assertEqual([int(n) + r["stream"] for n in readers.split(",")],
                             [r["builds"][k] for k in ("", "-fno-tree-ter", "-fno-inline")])
            self.assertEqual(r['stream'] + r['reader'], r['total'])
            self.assertEqual(min(r['builds'].values()), r['total'])
            self.assertEqual(r['builds'][r['option']], r['total'])
        self.assertEqual(min(rows, key=lambda r: r['total'])['name'], report['selected'])
        self.assertEqual(rows[0]['total'] - rows[1]['total'], 14)
        self.assertEqual([r["total"] for r in rows[5:7]], [246014, 246393])
        self.assertEqual(rows[1]["total"] - rows[5]["total"], 65)

    def test_widths(self):
        self.assertEqual(sorted(w for m, k, w in PLANS.values() if m == 1 and k == 4),
                         [32, 64, 96, 128])

    def test_empty(self):
        with self.assertRaises(ValueError):
            search(b'')
