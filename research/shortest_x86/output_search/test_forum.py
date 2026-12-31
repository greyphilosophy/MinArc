"""Independent price and replay checks for the seven-model portfolio."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from forum import MASKS, digest


def certificate(report):
    rows = report['rows']
    if tuple(r['mask'] for r in rows) != MASKS:
        raise ValueError('missing or reordered variants')
    for r in rows:
        if r['output'] != report['target'] or r['bytes'] != r['packet'] + r['overhead']:
            raise ValueError('output or byte accounting')
    best = min(rows, key=lambda r: r['bytes'])
    if best['mask'] != report['winner']:
        raise ValueError('selection')
    triples = [(r['mask'], r['packet'], r['overhead']) for r in rows]
    return f"example : Forum.minimum {triples} {best['bytes']} = true := by decide\n"


class ForumTests(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/'sample'
            target.write_bytes(bytes(range(256))*4+b'abracadabra'*300)
            out = Path(tmp)/'results'
            subprocess.run([sys.executable, Path(__file__).with_name('forum.py'),
                            target, out], check=True)
            report = json.loads((out/'forum.json').read_text())
            self.assertEqual(report['target'], digest(target.read_bytes()))
            certificate(report)
            for r in report['rows']:
                image = (out/f"{r['mask']}.run").read_bytes()
                self.assertEqual((len(image), digest(image)), (r['bytes'], r['sha']))
            report['rows'][1]['packet'] += 1
            with self.assertRaises(ValueError):
                certificate(report)


if __name__ == '__main__':
    unittest.main()
