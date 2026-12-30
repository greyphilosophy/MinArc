"""Finite set identities, exhaustive small ranks and corrupted certificates."""
from collections import Counter
from itertools import product
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest

import minarc
from . import sets as s


class SetsTests(unittest.TestCase):
    def test_relations(self):
        for support in range(1,16):
            valid,apart = s.relations(support)
            self.assertEqual(valid,tuple(m for m in range(1,16) if support & m == support))
            self.assertEqual(apart,2**(4-support.bit_count())-1)
        stats = Counter()
        for h in product(range(5),repeat=4):
            if sum(h):
                self.assertEqual(s.best(h,stats)[0],s.floor_price(h))
        for key in ('inclusion','disjoint','dominated','intersection','difference'):
            self.assertGreater(stats[key],0)

    def test_exhaustive(self):
        # Enumerate the actual sets, without using any price or rank formula.
        words = list(product(range(4),repeat=4))
        def check(d, members):
            self.assertEqual(s.size(4,d),len(members))
            for i,w in enumerate(members):
                self.assertEqual(s.walk(4,d,w),i)
                self.assertEqual(s.walk(4,d,rank=i),bytes(w))
            with self.assertRaises(ValueError):
                s.walk(4,d,rank=len(members))
        for mask in range(1,16):
            a = s.ALPH[mask]
            subset = [w for w in words if set(w)<=set(a)]
            check(bytes([mask]),subset)
            check(bytes([16+mask]),[w for w in subset if max(a) in w])
            for i in a:
                for r in range(5):
                    check(bytes([32+4*mask+i,r]),[w for w in subset if w.count(i)==r])
        groups = {}
        for w in words:
            groups.setdefault(bytes([96]+[w.count(i) for i in range(3)]),[]).append(w)
        for d,ws in groups.items():
            check(d,ws)

    def test_partition(self):
        rng = random.Random(73)
        for n in (1,3,4,5,31,32,33,63,64,65,93,128,513):
            for x in (bytes(n),rng.randbytes(n),bytes([255])*n,bytes(i%3 for i in range(n))):
                d,path = s.plan(x,32,Counter())
                b = s.encode(x,False,(d,path))
                self.assertEqual(len(b),d[-1]+2)
                self.assertEqual(s.decode(b,n),x)
                for bad in (b[:-1],b+b'!'):
                    with self.assertRaises(ValueError):
                        s.decode(bad,n)

    def test_certificate(self):
        x = bytes(128)
        d,path = s.plan(x,32,Counter())
        for bad,p in ((d[:-1]+[d[-1]+1],path),(d[:-1]+[d[-1]-1],path),
                      (d,path[1:]),(d,[(2,b'\2'),*path[1:]]),(d,[(4,b'\1')])):
            with self.assertRaises(ValueError):
                s.verify(x,32,bad,p)
        # Feasible literal path and matching claimed cost, but a cheaper edge exists.
        with self.assertRaises(ValueError):
            s.verify(bytes(32),32,[0,34],[(1,b'\x0f')])

    def test_invalid(self):
        for b in (b'',b'S\2',b'S\0\0\1',b'S\0\1\0',b'S\0\1\x10',b'S\0\1\x07\xff',
                  b'S\0\1\x60\5\0\0',b'S\0\1\x24\5',b'S\1\1\1',b'S\0\1\xff\0'):
            with self.assertRaises(ValueError):
                s.decode(b,1)

    def test_native(self):
        n = 96*32768
        x = bytes(48)+bytes([255])*48
        native = b'OCSW'+n.to_bytes(4,'little')+bytes(4)+b'\x08\x07'+bytes(10)+b'\4'+x+bytes(50)
        b = s.encode(x,True,s.plan(x,4,Counter()))+native[:25]+native[121:]
        self.assertEqual(s.decode(b,n),native)
        with self.assertRaises(ValueError):
            s.decode(b,n-1)

    def test_cli(self):
        with TemporaryDirectory() as tmp:
            t = Path(tmp)
            src,arc,out = (t/name for name in ('src','arc','out'))
            src.write_bytes(bytes([85])*64+bytes([170])*64)
            stats = {}
            fmt = minarc.pack(src,arc,t,minarc.MIB,[],stats=stats,sets=True)
            self.assertEqual(fmt,'MNS1')
            self.assertEqual(stats['sets']['selected_bytes'],arc.stat().st_size)
            minarc.recover(arc,out,t,[])
            self.assertEqual(out.read_bytes(),src.read_bytes())
            src.write_bytes(bytes(100))
            self.assertEqual(minarc.pack(src,arc,t,minarc.MIB,[],sets=True),'MNA1')
