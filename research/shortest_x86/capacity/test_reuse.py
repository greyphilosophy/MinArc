import random
import json
from pathlib import Path
import tempfile
import unittest

from . import reuse, dual, competition


class ReuseTests(unittest.TestCase):
    def test_ledger(self):
        report = json.loads(Path(__file__).with_name('reuse-book1.json').read_text())
        rows = report['rows']
        i, _ = reuse.certificate(rows)
        self.assertEqual(i, report['winner'])
        self.assertEqual(rows[i]['total'], min(n for r in rows for n in r['builds'].values()))
        with self.assertRaises(ValueError):
            reuse.certificate(rows[:-1])
        rows[0]['reader'] += 1
        with self.assertRaises(ValueError):
            reuse.certificate(rows)

    def test_fused_packet(self):
        data = random.Random(1).randbytes(16384)
        old, info = competition.measure(data, (62, 3, True))
        new, row = reuse.measure(data, reuse.FUSED)
        self.assertEqual(old[info['reader']:], new[row['reader']:])
        self.assertLess(row['switch'], len(data))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'fused'
            dual.standalone.write(path, new)
            dual.replay(path, data)

    def test_residual(self):
        data = random.Random(2).randbytes(16384)
        with tempfile.TemporaryDirectory() as tmp:
            for s in (-1, 16):
                blob, row = reuse.measure(data, (252, s))
                self.assertLess(row['switch'], len(data))
                path = Path(tmp)/str(s)
                dual.standalone.write(path, blob)
                dual.replay(path, data)
