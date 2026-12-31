import copy
import itertools
import json
import unittest

import pruning as p


class TestPruning(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(p.audit(json.loads((p.HERE / 'pruning_results.json').read_text())),
                         dict(images=80, built=2, pruned=78,
                              representatives=[571513, 571329], minimum=571329))

    def test_ties_and_classes(self):
        # Include a prefix that is more expensive but has more trim credit.
        for roots in itertools.product(itertools.product((0, 1), (10, 11, 14), (False, True)),
                                       repeat=3):
            prices = [(group, size - trim - mask.bit_count())
                      for group, size, can_trim in roots
                      for trim in ([0, 4] if can_trim else [0]) for mask in range(8)]
            built = set()

            def emit(i, mask, trim, index):
                price = roots[i][1] - trim - mask.bit_count()
                self.assertEqual(prices[index], (roots[i][0], price))
                built.add(index)
                return price

            selected, winner, cuts = p.frontier(roots, emit)
            expected = sorted(min((v, j) for j, (k, v) in enumerate(prices) if k == key)[1]
                              for key in {k for k, _ in prices})
            self.assertEqual(selected, expected)
            self.assertEqual(winner, min(expected, key=lambda j: prices[j][1]))
            self.assertEqual(len(built) + sum(c[1] for c in cuts), len(prices))

    def test_reject_bad_price(self):
        with self.assertRaises(ValueError):
            p.frontier([(0, 10, True)], lambda *_: 4)

    def test_bad_receipts(self):
        report = json.loads((p.HERE / 'pruning_results.json').read_text())
        for edit in (lambda x: x['cuts'].pop(),
                     lambda x: x['cuts'].append(x['cuts'][0]),
                     lambda x: x['cuts'][-1].__setitem__(3, 79),
                     lambda x: x['cuts'][0].__setitem__(2, 571331),
                     lambda x: x['leaves'][0].__setitem__(2, '0' * 64),
                     lambda x: x['paths'][-1].__setitem__('side', '0' * 64)):
            bad = copy.deepcopy(report)
            edit(bad)
            with self.assertRaises(ValueError):
                p.audit(bad)

    def test_native_receipt(self):
        costs = json.loads((p.HERE / 'pruning_costs.json').read_text())
        replay = costs['native']
        self.assertEqual(replay['image'], p.WINNER)
        self.assertEqual((replay['exit'], replay['size'], replay['output'], replay['exact']),
                         (0, 3141622, p.ir.TARGET, True))
        for k in ('interrupted', 'interrupted2'):
            self.assertEqual(costs[k]['image'], replay['image'])
            self.assertFalse(costs[k]['exact'])
