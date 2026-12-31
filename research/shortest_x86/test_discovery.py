import json
import shutil
import tempfile
import unittest
from pathlib import Path

import discovery as d


class Discovery(unittest.TestCase):
    def receipt(self):
        return json.loads((d.HERE / 'discovery.json').read_text())

    def test_mask_ranking(self):
        # Exact scalar reference for the packed bit-plane implementation.
        src = bytes((i*i+11*i+31) % 256 for i in range(120))
        banks = list(d.masks(src))
        self.assertEqual(banks[0], d.seed_masks())
        for bit in range(8):
            y = [v >> bit & 1 for v in src[8:]]
            scores = []
            for k in range(64):
                x = [src[j-1-k//8] >> (k%8) & 1 for j in range(8, len(src))]
                scores.append(abs(len(x)*sum(a*b for a, b in zip(x, y)) - sum(x)*sum(y)))
            order = sorted(range(64), key=lambda i: -scores[i])
            for m, width in enumerate((4, 12), 1):
                self.assertEqual(banks[m][24+bit], sum(1 << k for k in order[:width]))
        for m, width in enumerate((4, 12), 1):
            self.assertEqual(list(d.masks(bytes(40)))[m][-1], (1 << width)-1)

    def test_records(self):
        plan = [[-28 if i == 23 else -48, 0, 0] for i in range(25)]
        rows = []
        for i, h in enumerate(plan):
            length = 736 if i == 24 else 320 if i % 3 == 2 else 1394
            rows.extend([h, [length+h[0], 12, 64]])
        d.valid_plan(rows)
        rows[1:2] = [[64, 6, 16], [1282, 28, 128]]
        d.valid_plan(rows)
        for wrong in ([65, 6, 16], [64, 29, 16], [64, 6, 10]):
            with self.assertRaises(ValueError):
                d.valid_plan([rows[0], wrong] + rows[2:])
        with self.assertRaises(ValueError):
            d.valid_plan(rows[:-1])

    def test_learn_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            raw = bytes(102400)
            fit = d.learn(w, raw, 2)
            d.valid_plan(fit['spans'])
            defs = d.config(w, [None, None, fit], 5)
            d.stream(w, raw, d.c.setting(7), defs)

    def test_neighborhoods(self):
        self.assertEqual(d.SPATIAL, [None, (4, 4), (8, 6), (16, 8)])
        with tempfile.TemporaryDirectory() as tmp:
            d.stream(Path(tmp), bytes(range(216))*2376, 'multi', d.neighborhood(1))

    def test_receipt(self):
        receipt = self.receipt()
        self.assertEqual(len(d.prices(receipt)), 72)
        self.assertEqual(min(d.prices(receipt))[0], 578015)
        d.validate(receipt)
        for key in ['total', 'output_bytes', 'output_sha256', 'sha256']:
            data = self.receipt()
            data['winner'][key] = 0
            with self.assertRaises(ValueError):
                d.validate(data)

    def test_tampering(self):
        for change in (
            lambda p: p['pairs'].pop(),
            lambda p: p['pairs'][0]['rows'].reverse(),
            lambda p: p['pairs'][0]['rows'][1].update(bootstrap=0),
            lambda p: p['pairs'][0]['rows'][2].update(learned=[1]*8),
            lambda p: p['plans'][0]['spans'].pop(),
            lambda p: p.update(index=0),
        ):
            data = self.receipt()
            change(data)
            with self.assertRaises(ValueError):
                d.certificate(data)

    @unittest.skipUnless(shutil.which('lean'), 'requires Lean')
    def test_union(self):
        d.prove(self.receipt())
