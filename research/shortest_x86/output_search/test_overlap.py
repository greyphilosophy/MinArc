import unittest
from overlap import select, MODES


class TestOverlap(unittest.TestCase):
    def test_selection(self):
        for prices, expected in [([9,10,11,12],0), ([9]*4,0), ([10,8,9,10],1)]:
            rows = [dict(mode=m, bytes=b) for m,b in zip(MODES, prices)]
            self.assertEqual(select(rows)['mode'], expected)
            with self.assertRaises(ValueError):
                select(rows[:-1])

    def test_replay(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from test_sequence import fork
        from overlap import trial, digest
        import random
        data = b'hello world '*200 + fork() + random.Random(1).randbytes(4096)
        with TemporaryDirectory() as tmp:
            rows = [trial(data, Path(tmp), mode) for mode in MODES]
            self.assertEqual(len({r['costs']['trace_sha'] for r in rows}), 4)
            for row in rows:
                self.assertEqual(row['output'], digest(data))
                self.assertEqual(row['bytes'], row['packet'] + row['overhead'])

    def test_receipt(self):
        from overlap_check import HERE, check
        import json
        report = json.loads((HERE/'overlap.json').read_text())
        self.assertEqual(check(report), (HERE/'OverlapPrice.lean').read_text())
        report['rows'][1]['code'] += 1
        with self.assertRaises(ValueError):
            check(report)
