import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import standalone as s


class MinArc(unittest.TestCase):
    def test_choice(self):
        for a,b,expected in [(2,3,'prior'),(3,3,'prior'),(4,3,'minarc')]:
            self.assertEqual(s.pick(a,b),expected)

    def test_wrong_image(self):
        prior,stats = s.choose(b'')
        candidate = dict(name='literal',bytes=4,sha256=hashlib.sha256(b'abcd').hexdigest())
        report = dict(winner='literal',candidates=[candidate])
        with self.assertRaises(ValueError):
            s.compare(prior,stats,b'fake',report)

    def test_complete(self):
        for x in [b'',b'hello world\n'*32,bytes(range(256))*4]:
            blob,r = s.race(x,lean=bool(shutil.which('lean')))
            self.assertEqual(len(blob),min(r['baseline']['output_bytes'],r['minarc']['output_bytes']))
            for row in r['minarc']['candidates']:
                if 'skipped_at_bytes' in row:
                    self.assertGreaterEqual(row['bytes'],row['skipped_at_bytes'])
                if row['name']==r['minarc']['winner']:
                    self.assertIn('decode_cpu_s',row)
            self.assertEqual(r['minarc']['input_sha256'],hashlib.sha256(x).hexdigest())
            self.assertEqual(r['output_sha256'],hashlib.sha256(blob).hexdigest())
            with tempfile.TemporaryDirectory() as d:
                exe = Path(d)/'restore'
                s.write(exe,blob)
                self.assertEqual(subprocess.check_output([exe],env={},cwd=d),x)
