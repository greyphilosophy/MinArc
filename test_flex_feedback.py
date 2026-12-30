"""Run after bash core/build.sh. No corpus download required."""
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import minarc
from optimization import flex_feedback as ff


class FlexTests(unittest.TestCase):
    def test_modes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/'packet'
            n = ff.REGION + 1
            head = struct.pack('<4sII', b'FJX2', n, 1) + b'x'
            part = b'\x03' + bytes(4) + (struct.pack('<I', 5) + bytes(5))*8
            p.write_bytes(head + part*2)
            self.assertTrue(ff.eligible(p,n))
            for bad in [head + part, head + part*2 + b'x',
                        head + part + b'\x02' + part[1:], head + part*2]:
                p.write_bytes(bad)
                self.assertFalse(ff.eligible(p, n-1 if bad == head + part*2 else n))

    def test_tie_and_verified_replacement(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src, out, packet = d/'in', d/'out', d/'whole'
            src.write_bytes(bytes(range(128)))
            packet.write_bytes(b'\0' + src.read_bytes())
            out.write_bytes(bytes(217))
            self.assertEqual(ff.compete(src,out,d,True,minarc.recover)['winner'],'incumbent')
            self.assertEqual(out.read_bytes(),bytes(217))
            out.write_bytes(bytes(218))
            self.assertEqual(ff.compete(src,out,d,True,minarc.recover)['winner'],'shared')
            self.assertEqual(out.read_bytes()[:4],b'MNP1')
            out.write_bytes(bytes(218))
            packet.write_bytes(b'\0' + bytes(128))
            with self.assertRaises(ValueError):
                ff.compete(src,out,d,False,minarc.recover)
            self.assertEqual(out.read_bytes(),bytes(218))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = d/'input'
            src.write_bytes((minarc.ROOT/'minarc.py').read_bytes())
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, minarc.ROOT/'minarc.py', *args, '-j1']))
            for flags, name in [([], 'regular'), (['--general-only'], 'joint')]:
                r = cli('compress',src,d/name,*flags,'--feedback')
                f = r['flex']
                self.assertTrue(f['reuse'])
                self.assertIn('selected',f['offers'])
                self.assertEqual(r['output_bytes'], min([f['prior_bytes']] +
                    [row['total'] for row in f['offers'].values()]))
                back = d/(name+'.raw')
                cli('decompress',d/name,back)
                self.assertEqual(back.read_bytes(),src.read_bytes())


if __name__ == '__main__':
    unittest.main()
