"""OCX1 native replay, deterministic dual coding, fallback and corruption checks."""
import random
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import minarc


class Experts(unittest.TestCase):
    def test_replay(self):
        tool=minarc.CORE/'online'
        rng=random.Random(823)
        row=rng.randbytes(37)
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            src,alt=d/'in',d/'expert'
            for raw in (b'x',bytes(8192),bytes(range(256))*21,rng.randbytes(8192),
                        b''.join(row+bytes([k%64]) for k in range(360))):
                src.write_bytes(raw)
                baseline=subprocess.check_output([tool,'c',src])
                self.assertEqual(subprocess.check_output([tool,'pair',src,alt]),baseline)
                data=alt.read_bytes()
                self.assertEqual(data[:4],b'OCX1')
                self.assertEqual(subprocess.check_output([tool,'d',alt]),raw)
                for bad in (data[:8]+bytes([data[8]^1])+data[9:],data[:-2],data+b'\0\0'):
                    alt.write_bytes(bad)
                    self.assertNotEqual(subprocess.run([tool,'d',alt],capture_output=True).returncode,0)

    def test_strict_selection(self):
        def simulate(exe,args,cwd,dest=None,stdin=None):
            if exe=='pack.py':
                args[1].write_bytes(bytes(160))
            else:
                if args[0]=='pair':
                    if length is None:
                        raise RuntimeError('simulated failure')
                    args[2].write_bytes(b'OCX1'+bytes(length))
                dest.write_bytes(b'OCM1'+bytes(100))
        for payload in (bytes(range(256))*16, bytes(range(256))*4, bytes(range(128))):
            for length,winner in [(99,b'OCX1'),(100,b'OCM1'),(101,b'OCM1'),(None,b'OCM1')]:
                with tempfile.TemporaryDirectory() as td, patch.object(minarc,'run',simulate):
                    self.assertEqual(minarc.member(payload,Path(td))[:4],winner)


if __name__=='__main__':
    unittest.main()
