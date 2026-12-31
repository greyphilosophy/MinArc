import json
from pathlib import Path
import re
import unittest

from .search import frontier, masks, reader, recover, sha256, solve, token

HERE = Path(__file__).parent


class BasisTests(unittest.TestCase):
    def test_certificate(self):
        source = (HERE / 'Positional.lean').read_text()
        body = source.split('def words : List Nat := [')[1].split(']')[0]
        words = tuple(map(int, re.findall(r'\d+', body)))
        self.assertEqual(len(words), 32)
        rows = list(frontier(words))
        report = json.loads((HERE / 'result.json').read_text())
        self.assertEqual(len(rows), 2304)
        self.assertEqual(sha256(json.dumps(rows).encode()).hexdigest(), report['ledger'])
        valid = [r for r in rows if r[-1] <= 107]
        self.assertEqual(len(valid), 583)
        best = min(valid, key=lambda r: sum(r[-2:]))
        self.assertEqual(list(best), report['winner'])
        self.assertEqual(sum(best[-2:]) + report['fixed'], 571314)
        self.assertEqual(min(sum(r[-2:]) for r in valid if r[0] < 256), 133)

    def test_redundancy(self):
        # Exhaust both one- and two-digit possibilities. Three or more cost
        # at least three bytes, so use the complete recurrence for comparison.
        def cost(n, b):
            return min(len(token(x, 1, 0, False)) + (cost(q, b) if q else 0)
                       for q in range(n // b + 1) if 0 <= (x := n-q*b) < 256)
        for b in (128, 129, 173, 255, 256):
            for n in (0, 1, 127, 128, 255, 256, 257, 384, 777, 1024):
                data = solve([n], b, 1, 0, False)
                self.assertEqual(len(data), cost(n, b))
                self.assertEqual(recover(data, b, 1, 0, False), (n,))

    def test_tokens(self):
        words = tuple(range(256))
        for k in (1, 3, 5, 9):
            for signed in (False, True):
                key = (256, k, 185, signed)
                self.assertEqual(recover(solve(words, *key), *key), words)
                self.assertEqual(len(reader(*key)), 22 if k == 1 else 23)

    def test_rejections(self):
        for bad in (b'', b'\x01', b'\x02'):
            with self.assertRaises(ValueError):
                recover(bad, 256, 1, 0, True)
        with self.assertRaises(ValueError):
            masks(b'unpinned')
        with self.assertRaises(ValueError):
            solve([1], 1, 1, 0, False)

    def test_native_failure_retains_receipt(self):
        from unittest.mock import patch
        from subprocess import CompletedProcess
        from .replay import replay
        import tempfile

        with tempfile.TemporaryDirectory() as root:
            image = Path(root) / 'mock'
            image.write_bytes(b'test')
            with patch('positional.replay.sha256') as digest, \
                 patch('positional.replay.subprocess.run') as run:
                corpus = Path(root)
                hashes = []
                for i, line in enumerate((HERE.parents[1] / 'calgary.sha256').read_text().splitlines()):
                    h, name = line.split()
                    hashes.append(h)
                    (corpus / name).write_bytes(bytes(3141622 if i == 0 else 0))
                digest.return_value.hexdigest.side_effect = hashes + [
                    json.loads((HERE / 'result.json').read_text())['image'], 'partial']
                run.return_value = CompletedProcess([], -9, b'partial')
                result = replay(image, corpus)
                self.assertFalse(result['exact'])
                self.assertEqual(result['status'], -9)
                self.assertEqual(result['size'], 7)
                self.assertGreaterEqual(result['user'], 0)

    def test_layout_prices(self):
        result = json.loads((HERE / 'align.json').read_text())
        rows = result['rows']
        self.assertEqual([r['packed'] for r in rows], [13218, 13208, 13478, 13442, 13403])
        for row in rows:
            self.assertEqual(row['total'], row['packed'] + 1080 + 557016)
        winner = min(rows, key=lambda row: row['total'])
        self.assertEqual(result['winner'], winner['name'])
        self.assertEqual(winner['total'], 571304)
        self.assertEqual(winner['inner'], json.loads((HERE / 'columns.json').read_text())['inner'])
