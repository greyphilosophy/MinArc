import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ..subset_search import frontier, pruning
from . import portfolio as p
from .models import generate, label, UNIVERSE, PLANS


class Portfolio(unittest.TestCase):
    def test_domain(self):
        self.assertEqual(len(UNIVERSE), 32)
        self.assertEqual({label(m): m for m in PLANS.values()}, PLANS)
        self.assertEqual(len({generate(n)[0] for n in UNIVERSE}), 32)
        for v in (-1, 32, True):
            with self.assertRaises(ValueError):
                label(v)
        for name, mask in UNIVERSE.items():
            src, _ = generate(name)
            markers = ['parentOf[', 'NEIGHBORS 512', '.5f*i/WIDTH', 'float keep=', 'ctxBias[']
            self.assertEqual([x in src for x in markers], [bool(mask & 1 << i) for i in range(5)])

    def test_missing(self):
        original = p.historical()
        report = p.summary(original)
        self.assertEqual(report['next'][0], 'recall+clocks')
        self.assertEqual(len(report['pending']), 25)
        self.assertFalse(report['complete'])
        self.assertNotIn('keep', report)
        status = p.status()
        self.assertEqual(status['measured'] + len(status['pending']), 32)
        self.assertEqual(status['layouts'], 2 * status['measured'])
        self.assertEqual(p.proof(original), p.proof(dict(reversed(list(original.items())))))

    def test_measured_interactions(self):
        report = p.status()
        scores = {(r["base"], r["a"], r["b"]): r["interaction"] for r in report["interactions"]}
        self.assertEqual(scores[0, 1, 2], -8)
        self.assertEqual(scores[0, 1, 4], -31)
        self.assertEqual(scores[0, 1, 8], -61)
        self.assertEqual(scores[0, 2, 4], -16)
        self.assertEqual(scores[0, 2, 8], -20)
        self.assertEqual(scores[0, 4, 8], -101)
        self.assertNotIn(12, report["pending"])

    def test_rescue(self):
        prices = {0: 571239, 1: 571243, 2: 571253}
        missing = frontier(prices, 2)
        self.assertEqual(missing['pending'], [3])
        self.assertEqual(missing['interactions'], [])
        report = frontier(prices | {3: 571236}, 2)
        self.assertTrue(report['complete'])
        self.assertEqual(report['keep'][3], 3)
        self.assertEqual(report['interactions'][0]['interaction'], 21)
        self.assertTrue(report['interactions'][0]['rescued'])
        # A favorable interaction can still lose overall.
        self.assertFalse(frontier({0: 10, 1: 16, 2: 16, 3: 12}, 2)['interactions'][0]['rescued'])

    def test_schedule_learns_without_pruning(self):
        prices = {i: 100 for i in range(16) if i.bit_count() <= 2}
        before = frontier(prices, 4)['pending']
        self.assertEqual(before[0], 7)
        prices[12] = 80
        after = frontier(prices, 4)['pending']
        self.assertEqual(after[0], 13)
        self.assertCountEqual(before, after)

    def test_legacy_order(self):
        for g in ([0, -1, -2, 4] + [-9] * 28, [0] * 32, [i * i % 11 for i in range(32)]):
            expected = [
                min((i for i in range(32) if i & m == i), key=lambda i: (-g[i], i.bit_count(), i))
                for m in range(32)
            ]
            result = pruning(g, 5)
            self.assertEqual(result['keep'], expected)
            self.assertEqual(
                result['edges'],
                [
                    [m, i, g[m] - g[m ^ (1 << i)]]
                    for m in range(32)
                    for i in range(5)
                    if m & (1 << i)
                ],
            )
        with self.assertRaises(ValueError):
            pruning([0] * 31, 5)

    def test_reject(self):
        original = p.historical()
        for key, value in [
            ('name', 'clocks'),
            ('columns', False),
            ('main', 1),
            ('forecast', 'ab' * 32),
        ]:
            rec = copy.deepcopy(original[0])
            rec['rows'][0][key] = value
            with self.assertRaises(ValueError):
                p.checked(rec, 0)
        with self.assertRaises(ValueError):
            p.checked(dict(original[0], source='stale'), 0)
        with self.assertRaises(ValueError):
            p.checked(dict(original[0], rows=original[0]['rows'][:1]), 0)

    def test_interrupt(self):
        with tempfile.TemporaryDirectory() as td:
            w = Path(td)
            with patch.object(p.bench, 'run', side_effect=RuntimeError('interrupted')):
                with self.assertRaises(RuntimeError):
                    p.measure(w, None, None, None, 6)
            self.assertEqual(list(w.iterdir()), [])

    def test_resume(self):
        with tempfile.TemporaryDirectory() as td:
            w = Path(td)
            records = p.load()
            m = p.summary(records)['pending'][0]
            rec = copy.deepcopy(records[0])
            image = w / f'mask-{m}.run'
            image.write_bytes(b'example')
            rec.update(source=p.fingerprint(m), cost=dict(parent=1, child_user=0, child_system=0))
            for row in rec['rows']:
                row.update(name=label(m), sha=p.sha256(image.read_bytes()).hexdigest())
            (w / f'mask-{m}.json').write_text(p.json.dumps(rec))
            resumed = p.summary(p.load(w))
            self.assertNotIn(m, resumed['pending'])
            self.assertEqual(resumed['measured'], len(records) + 1)
            image.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'local winner changed'):
                p.load(w)
