import json
import random
from copy import deepcopy
from residual_check import check
import tempfile
import unittest
from pathlib import Path

from residual_search import build, definitions, learn, recall, region, specialize
from test_sequence import fork


class ResidualTest(unittest.TestCase):
    def test_losing_parent(self):
        rng = random.Random(455)
        # Two alphabets recur by column. A discrete multiple is also useful.
        pattern = [rng.choice((2, 8)) for _ in range(109)]
        part = bytes(rng.randrange(pattern[i % 109]) for i in range(20000))
        row, = learn([part])
        self.assertTrue(row['failed'])
        self.assertEqual(row['width'] % 109, 0)
        self.assertGreaterEqual(row['price'], row['base'])
        self.assertLess(row['bytes'], row['base'])

    def test_recall(self):
        widths = recall({'screen': [dict(failed=True, width=37),
                                    dict(failed=False, width=7)]})
        self.assertEqual(widths, [37])
        # The first half hides the periodic structure from the cold proposals.
        rng = random.Random(92)
        part = rng.randbytes(4000) + bytes(
            rng.randrange(2 if i % 37 < 20 else 8) for i in range(12000))
        row, = learn([part], widths)
        self.assertIn((((37, 0),),), [p for p, cost in row['ledger']])
        self.assertLessEqual(row['bytes'], row['cold'])
        with self.assertRaises(ValueError):
            recall({'screen': [dict(failed=True, width=1)]})

    def test_receipt(self):
        ledger = json.loads(Path(__file__).with_name('residual.json').read_text())
        check(ledger)
        for key in ('packet', 'overhead', 'bytes'):
            changed = deepcopy(ledger)
            changed['rows'][0][key] += 1
            with self.assertRaises(ValueError):
                check(changed)
        changed = deepcopy(ledger)
        next(p for p in changed['screen'] if p.get('failed'))['failed'] = False
        with self.assertRaises(ValueError):
            check(changed)
        ledger['rows'].pop()
        with self.assertRaises(ValueError):
            check(ledger)

    def test_native_ragged(self):
        parts = [bytes(range(177)), fork(), bytes(range(221))]
        data = b''.join(parts)
        rows = [dict(start=0, size=177, width=7, failed=True),
                dict(start=len(data)-221, size=221, width=5, failed=False)]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for mode in ('failed', 'joint', 'layout'):
                source, header = specialize(data, rows, mode)
                self.assertEqual(source == data, mode != 'layout')
                if mode == 'failed':
                    self.assertNotIn('221u', header)
                (folder/'residual.h').write_text(header)
                flags = definitions((1, 3), *region(data)) + ['-DRESIDUAL','-I.']
                _, row = build(folder, data, source, 9, False, definitions=flags)
                self.assertEqual(row['bytes'], row['packet'] + row['overhead'])


if __name__ == '__main__':
    unittest.main()
