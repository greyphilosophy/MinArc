from pathlib import Path
import hashlib
import random
import tempfile
import unittest

import minarc


class DerivedTests(unittest.TestCase):
    def test_context_support(self):
        rng = random.Random(932)
        choices = [rng.sample(range(256),8) for _ in range(256)]
        buf = bytearray([0])
        while len(buf)<49153:
            buf.append(rng.choice(choices[buf[-1]]))
        data=bytes(buf)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            *_,recursive,packet=minarc.outcomes(data,root,True,True,True)
            self.assertEqual(packet[:4],b'OCPD')
            self.assertLess(len(packet),len(recursive))
            self.assertEqual(minarc.read_outcome(packet,root),data)
            self.assertEqual(minarc.read_outcome(recursive,root),data)
            archive=(minarc.HEADER.pack(b'MNAA',len(data),minarc.MIB,hashlib.sha256(data).digest())
                     +minarc.FRAME.pack(len(data),len(packet),hashlib.sha256(packet).digest())+packet)
            (root/'arc').write_bytes(archive)
            minarc.recover(root/'arc',root/'out',root,())
            self.assertEqual((root/'out').read_bytes(),data)
            for wrong in (packet[:-1],packet+b'X',packet[:30]+bytes([packet[30]^128])+packet[31:]):
                with self.assertRaises(RuntimeError):
                    minarc.read_outcome(wrong,root)

    def test_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for data in (b'X',b'Z'*127,bytes(range(128)),bytes(range(256))*17):
                packet=minarc.outcomes(data,root,True,True,True)[-1]
                self.assertEqual(minarc.read_outcome(packet,root),data)
