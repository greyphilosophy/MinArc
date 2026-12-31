import json
import unittest
from pathlib import Path
from .models import render, large
from .portfolio import select
from .raster import spatial


def lean(rows):
    best = select(rows)
    entries = [f"⟨{a['mask']},{str(a['columns']).lower()},{a['main']},{a['packed']},{a['raster']}⟩" for a in rows]
    return ('def measured : List Port.Price := [\n  ' + ',\n  '.join(entries)
            + f"]\n\nexample : Port.certified measured {best['total']} = true := by decide\n")


class PortTests(unittest.TestCase):
    def test_features(self):
        self.assertEqual(render(0),large('large'))
        for k in range(4):
            src, _ = render(k)
            self.assertEqual('gateHead' in src,bool(k&1))
            self.assertEqual('avg[node]' in src,bool(k&2))
        with self.assertRaises(ValueError):
            render(4)
        self.assertEqual(spatial().count('Features+5'),4)

    def test_certificate(self):
        root = Path(__file__).parent
        report = json.loads((root/'prices.json').read_text())
        rows = report['rows']
        self.assertEqual(select(rows)['sha'],report['winner'])
        receipt = json.loads((root/'native.json').read_text())
        self.assertEqual(receipt['sha'],report['winner'])
        self.assertTrue(receipt['exact'])
        self.assertEqual((receipt['size'],receipt['status']),(3141622,0))
        self.assertTrue((root/'Port.lean').read_text().endswith(lean(rows)))
        rows[5]['packed'] += 1
        with self.assertRaises(ValueError):
            select(rows)
