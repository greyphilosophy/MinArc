import random
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import insufficiency as ins
from . import sets


class InsufficiencyTests(unittest.TestCase):
    def test_strict(self):
        self.assertEqual(ins.compare([100,80,90],80)['verdict'],'no separation')
        self.assertEqual(ins.compare([100,80,90],79)['saving'],1)
        for cs in ([],[1,-1],[True]):
            with self.assertRaises(ValueError):
                ins.compare(cs,0)

    def test_noncausal(self):
        a = bytes(432)
        b = a[:216]+bytes([1])*216
        self.assertEqual(a[:1],b[:1])
        self.assertNotEqual(ins.reverse_rows(a,216)[:1],ins.reverse_rows(b,216)[:1])
        self.assertEqual(ins.reverse_rows(ins.reverse_rows(b,216),216),b)
        for w in (0,5,65536):
            with self.assertRaises(ValueError):
                ins.reverse_rows(b,w)

    def test_compact(self):
        rng = random.Random(114)
        for n in (1,4,12,63,64,65,96,128,512):
            for x in (rng.randbytes(n),bytes(n),bytes([255])*n):
                plan = sets.plan(x,4,Counter())
                b,bits = ins.tight(x,plan[1])
                self.assertEqual(len(b),2+(bits+7)//8)
                self.assertEqual(ins.expand(b,n),sets.encode(x,True,plan))
                for bad in (b[:-1],b+b'\0',b'X'+b[1:]):
                    with self.assertRaises(ValueError):
                        ins.expand(bad,n)

    def test_genuine_members(self):
        x = bytes([0,85,170,255])*2
        for desc in [bytes([15]),bytes([31]),bytes([92,8]),bytes([96,8,8,8])]:
            plan = ([],[(2,desc)])
            b,_ = ins.tight(x,plan[1])
            body = ins.expand(b,len(x))
            self.assertEqual(sets.decode(b'S\0'+body[2:],len(x)),x)

    def test_native(self):
        with TemporaryDirectory() as td:
            w = Path(td)/'probe'
            x = bytes(range(256))*32
            ins.run_native(w,x)
            pkt = ins.packet(w,x)
            self.assertEqual(ins.guidance(pkt,len(x))['original'],1)
            (w/'out').write_bytes(x[:-1])
            with self.assertRaises(ValueError):
                ins.packet(w,x)

    def test_pin(self):
        with TemporaryDirectory() as td:
            f = Path(td)/'wrong'
            f.write_bytes(bytes(511909))
            with self.assertRaises(ValueError):
                ins.audit(Path(td),[],f)
