"""Run from the MinArc root with Python 3, Lean 4.19 and GCC on Linux x86-64."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bench import ROOT, sfx


class Routes(unittest.TestCase):
    def test_stable_minimum(self):
        for prices, expected in [([9, 8], 1), ([8, 8], 0), ([7, 8], 0)]:
            self.assertEqual(sfx.choose(prices), expected)

    def test_mixed(self):
        data = (b'words and spaces\n'*128 + bytes(range(256))*8 +
                hashlib.shake_256(b'gln').digest(4096))
        with tempfile.TemporaryDirectory() as tmp:
            source, image = Path(tmp)/'input', Path(tmp)/'image'
            source.write_bytes(data)
            command = [sys.executable, ROOT/'minarc.py', 'gln', source, image]
            record = json.loads(subprocess.check_output(command))
            source.unlink()
            self.assertEqual(subprocess.check_output([image], cwd='/', env={}), data)
            sizes = [r['total'] for r in record['rows']]
            self.assertEqual(len(sizes), 7)
            self.assertEqual(image.stat().st_size, min(sizes))
            self.assertLess(min(sizes), sizes[0])
            self.assertEqual(record['winner'], record['rows'][sizes.index(min(sizes))]['name'])


if __name__ == '__main__':
    unittest.main()
