import copy
import json
import random
import unittest

import branch_search as b


class BranchTest(unittest.TestCase):
    def test_independent_minimum(self):
        rng = random.Random(193)
        for _ in range(100):
            rows = b.inputs()
            costs = []
            for r in rows:
                r['main'] = rng.randrange(20)
                for i, p in enumerate(r['pictures']):
                    p[0] = rng.randrange(41)
                    for loader in [1086, 1080]:
                        costs.append(loader+r['main']+p[0]+b.PIC[i]+37781+4573-4)
            result = b.search(rows, lambda i: (costs[i], None))
            self.assertEqual(result['winner'], costs.index(min(costs)))
            for _, start, count, bound, witness in result['cuts']:
                for j in range(start, start+count):
                    self.assertLessEqual(bound, costs[j])
                    self.assertLessEqual((costs[witness], witness), (costs[j], j))

    def test_reader_picture_tradeoff_and_tie(self):
        rows = b.inputs()[:2]
        for r in rows:
            r['main'] = 100
            r['pictures'][0][0] = 32
            r['pictures'][1][0] = 10
        # The relaxed floor combines incompatible minima. Both actual
        # pairs tie, so only the earlier basis-transformed ID may win.
        price = 1080 + 37781 + 4573 + 18253 - 4 + 32 + 100
        self.assertLess(b.floor(rows, 0, 8), price)
        result = b.search(rows, lambda i: (price + (6 if i%2 == 0 else 0), None))
        self.assertEqual(result['winner'], 1)
        with self.assertRaises(ValueError):
            b.search(rows, lambda i: (price-1, None))

    def test_receipts(self):
        recorded = json.loads((b.HERE/'branch_results.json').read_text())
        fast, full = recorded['pruned'], recorded['exhaustive']
        self.assertEqual(b.audit(fast, full)['minimum'], 571259)
        for edit in (lambda r: r['cuts'].pop(), lambda r: r['cuts'][0].reverse(),
                     lambda r: r['built'][0].__setitem__(2, 'a'*64),
                     lambda r: r['replays'].append(20)):
            bad = copy.deepcopy(fast)
            edit(bad)
            with self.assertRaises(ValueError):
                b.audit(bad, full)
        bad = copy.deepcopy(full)
        bad['leaves'][26][0] -= 1
        with self.assertRaises(ValueError):
            b.audit(fast, bad)

    def test_native(self):
        replay = json.loads((b.HERE/'branch_results.json').read_text())['native']
        self.assertEqual(replay['image'], b.WINNER)
        self.assertEqual((replay['output'], replay['size'], replay['exit'], replay['exact']),
                         (b.ir.TARGET, 3141622, 0, True))

    def test_mask_byte_and_escape_flags(self):
        from struct import pack_into
        raw = bytearray(1086)
        raw[251:274] = bytes.fromhex('3c4174053c407504f9aceb02d0f8880773e983c708e2e4')
        for offset in (96, 104, 234, 817, 912):
            pack_into('<I', raw, offset, 1086)
        raw[1001:1008] = bytes([64, 255, 65, 128, 1, 254, 255])
        result = b.positional(raw)
        self.assertEqual(len(result), 1080)
        self.assertEqual(result[995:1002], bytes([1, 70, 0, 199, 143, 140, 141]))
        raw[251] ^= 1
        with self.assertRaises(ValueError):
            b.positional(raw)


class ReplayTest(unittest.TestCase):
    def test_packed_lanes(self):
        for row in b.inputs():
            self.assertEqual(b.lane_prices(row),
                             [b.floor([row], i, 1) for i in range(4)])
        row['main'] = 1 << 32
        with self.assertRaises(ValueError):
            b.lane_prices(row)

    def test_shared_reader(self):
        from unittest.mock import patch
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            row = b.inputs()[10]
            packed = row['pictures'][0][0]
            size = 37781 + row['main'] + 4573 + b.PIC[0]
            inner = bytes(size)
            raw = bytes(size + 1086 + packed - 4)
            row['pictures'][0] = [packed, b.digest(raw), b.digest(inner)]
            (root / '10-2.run').write_bytes(raw)
            (root / 'trace').write_bytes(b'')
            (root / 'roundtrip').write_bytes(bytes(row['main']))
            checked = {}
            with patch.object(b, 'handoff', return_value=inner) as link, \
                 patch.object(b.subprocess, 'check_output', return_value=b'8064') as events:
                for trace in ('a', 'a', 'b'):
                    row['trace'] = trace
                    b.restore(root, root, row, 0, 0, checked)
                self.assertEqual(link.call_count, 3)
                self.assertEqual(events.call_count, 2)
