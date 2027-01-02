import shutil
from itertools import permutations, product
import unittest

from . import neural_order as order, probability_order as prob


class ProbabilityTests(unittest.TestCase):
    files = [b'B'*4096, b'A'*4096, b'A'*4096, b'\xff'*4096]

    def test_search(self):
        table = prob.prices(self.files)
        cost, groups = prob.optimal(4, table)
        self.assertEqual(sorted(sum(groups, [])), list(range(4)))
        self.assertEqual(len(groups), 3)
        # Independently price every order and reset pattern for pure runs.
        def charge(ids, flags):
            return 32768 + sum(32776 if reset else
                               4096 * (1 if self.files[i] == self.files[j] else 13)
                               for i, j, reset in zip(ids, ids[1:], flags))
        self.assertEqual(cost, min(charge(ids, flags) for ids in permutations(range(4))
                                   for flags in product((False, True), repeat=3)))
        ids = sum(groups, [])
        self.assertEqual(cost, charge(ids, [i in {g[0] for g in groups} for i in ids[1:]]))
        self.assertEqual(prob.optimal(1, prob.prices([b'x'])), (8, [[0]]))

    def test_menu(self):
        plans = order.proposals(self.files, True)
        self.assertEqual(plans[:-2], order.proposals(self.files))
        self.assertEqual(prob.fingerprints(self.files), [16384]*3 + [65536])
        self.assertEqual([p[0] for p in plans[-2:]], ['probability', 'conditional'])
        for _, mode, spans in plans[-2:]:
            order.layout(b''.join(self.files), list(map(len, self.files)), spans, mode)
        with self.assertRaises(ValueError):
            order.certificate([4], plans, [])

    @unittest.skipUnless(shutil.which("lean"), "requires Lean 4.19")
    def test_certificate(self):
        plans = order.proposals(self.files, True)
        rows = [dict(name=name, mode=mode, spans=spans, reader=3, stream=2, total=5,
                     option='', builds={'':5, '-fno-tree-ter':6, '-fno-inline':7})
                for name, mode, spans in plans]
        lengths = list(map(len, self.files))
        self.assertEqual(order.check(lengths, plans, rows), 0)
        with self.assertRaises(ValueError):
            order.certificate(lengths, plans, rows[:-1])
