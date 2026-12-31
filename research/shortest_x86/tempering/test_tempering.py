import random
import unittest

from . import audit
from .combine import schedules
from .search import DOMAINS, SEED, bank, mutate, source


class TemperingTests(unittest.TestCase):
    def test_grammar(self):
        self.assertEqual(source(SEED), bank.synthesize('control'))
        rng = random.Random(116)
        p = SEED
        changed = set()
        for _ in range(500):
            q = mutate(p, rng)
            diff = [i for i in range(len(p)) if p[i] != q[i]]
            self.assertEqual(len(diff), 1)
            changed.update(diff)
            self.assertIn(q[diff[0]], DOMAINS[diff[0]])
            p = q
        self.assertEqual(changed, set(range(len(SEED))))

    def test_reject_unsafe(self):
        for i, invalid in enumerate([1024, 8, 17, float('nan'), 1.9, 0, 6, 65536, 262144, True]):
            with self.assertRaises(ValueError):
                source(SEED[:i]+(invalid,)+SEED[i+1:])

    def test_width(self):
        src = source(SEED[:2]+(12,)+SEED[3:])
        self.assertEqual(src.count('i<12;i++)'), 2)
        self.assertIn('hidden[16]', src)

    def test_span_coverage(self):
        log = (audit.HERE/'recs.txt').read_text()
        for spans in schedules(log):
            self.assertEqual(sum(abs(n) for n,_,_ in spans), 25600)
            self.assertEqual(sum(n<0 for n,_,_ in spans), 25)
        for bad in (log.replace('1346 ', '1345 ', 1), log.replace('-48 ', '-49 ', 1),
                    log+'9\n'):
            with self.assertRaises(ValueError):
                schedules(bad)

    def test_cost(self):
        row = audit.read('grid')['rows'][0]
        for key in ('main','geo','packed','total'):
            with self.assertRaises(ValueError):
                audit.check_price(dict(row, **{key:row[key]+1}))

    def test_witness(self):
        self.assertLess(audit.verify()['total'],571172)

    def test_path(self):
        from math import exp
        screen = audit.read('screen')
        path = screen['path']
        self.assertEqual(len(path), 240)
        rng = random.Random(116)
        current = SEED
        score = screen['initial']
        for j,(plan, value, accepted) in enumerate(path):
            self.assertEqual(mutate(current, rng), tuple(plan))
            t = 1.5 * (0.015/1.5)**(j/239)
            self.assertEqual(accepted, value <= score or rng.random() < exp((score-value)/t))
            if accepted:
                current, score = tuple(plan), value
        self.assertEqual(screen['finalists'], [r['plan'] for r in audit.read('results')['rows'][::2]])

    def test_bound(self):
        from .build import validate
        winner = audit.read('descent')['winner']
        validate(winner, 64)
        with self.assertRaises(ValueError):
            validate(winner, 28)
        with self.assertRaises(ValueError):
            validate(winner[:-1], 64)

    def test_build(self):
        rows = audit.candidates()
        self.assertEqual(len({row['sha'] for row in rows}), 183)
        self.assertEqual(sum(row['total']==570999 for row in rows), 4)
        winner = min(rows, key=lambda row:row['total'])
        self.assertEqual(winner['sha'], audit.read('build')['sha'])

    def test_cpu(self):
        from .cost import ledger
        times = ledger()
        self.assertTrue(all(t>0 for t in times.values()))
        self.assertGreater(times['results'],times['finish'])
