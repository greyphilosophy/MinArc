import hashlib
from pathlib import Path
import random
import tempfile
import unittest

import minarc


class AlphabetTests(unittest.TestCase):
    def test_nested(self):
        rng = random.Random(444)
        data = bytes(rng.choices(list(range(0, 256, 8)), k=16384)) + rng.randbytes(16384) + b'q'*130
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            *_, baseline, alpha = minarc.outcomes(data, root, switching=True, alphabets=True)
            self.assertEqual(alpha[:4], b'OCRA')
            self.assertLess(len(alpha), len(baseline))
            self.assertEqual(minarc.read_outcome(alpha, root), data)
            header = 27 + (len(data)+32767)//32768
            for bad in (alpha[:-1], alpha+b'x', alpha[:header-1]+b'\x01'+alpha[header:]):
                with self.assertRaises(RuntimeError):
                    minarc.read_outcome(bad, root)
            # Decode a real framed OCRA member, including the last partial region.
            packet = (minarc.HEADER.pack(b'MNAA',len(data),minarc.MIB,hashlib.sha256(data).digest())
                      +minarc.FRAME.pack(len(data),len(alpha),hashlib.sha256(alpha).digest())+alpha)
            (root/'arc').write_bytes(packet)
            minarc.recover(root/'arc',root/'out',root,())
            self.assertEqual((root/'out').read_bytes(),data)

    def test_short_and_unrestricted(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for data in (b'\0', bytes(range(256))*3):
                alpha = minarc.outcomes(data, root, switching=True, alphabets=True)[-1]
                self.assertEqual(minarc.read_outcome(alpha, root),data)
