"""Independent finite audits for target families and their integration."""
import random
import unittest
from collections import Counter
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory

import minarc
from . import targets as t
from .transforms import run


def prices(data):
    # No prefix join, eligibility, cardinality or refinement pruning.
    for path in t.PROGRAMS:
        y = run(data,path)
        for k in range(len(t.LABEL)):
            if max(t.PERIOD.get(k,1), t.SHELL.get(k,1))>len(y):
                continue
            if not t.belongs(k,y):
                continue
            if k in t.SHELL:
                sizes = []
                for a,b in t.parts(len(y),t.SHELL[k]):
                    ones = sum(bi.bit_count() for bi in y[a:b])
                    size = comb(8*(b-a),ones)
                    sizes.append(2+((size-1).bit_length()+7)//8)
                body = sum(sizes)
            else:
                body = len(t.body(k,y))
            yield path,k,body+2


def exhaustive(data):
    costs = [list(prices(data[i:i+t.BLOCK])) for i in range(0,len(data),t.BLOCK)]
    return min(2+2*int(macro is not None)+sum(
        min(size+int(len(path)==2 and path!=macro) for path,k,size in row)
        for row in costs) for macro in [None,*t.PAIRS])


class TargetTests(unittest.TestCase):
    def check_plan(self,x):
        result = t.plan(x,Counter())
        packet = t.serialize(x,result)
        self.assertEqual(t.decode(packet,len(x)),x)
        self.assertEqual(len(packet),exhaustive(x))
        return result

    def test_exact(self):
        rng = random.Random(171)
        for n in [1,2,3,7,16,31,127,512,513,1024,1025,2048]:
            self.check_plan(rng.randbytes(n))
        for n in (1,2,29,512):
            for x in [bytes(n), bytes([255])*n, b'\x08'+bytes(n-1),
                      bytes([1])*n,bytes(i%4 for i in range(n))]:
                self.check_plan(x)

    def test_members_and_prices(self):
        self.assertEqual(t.width(1),0)
        for size in range(1,2049):
            k = t.width(size)
            self.assertLessEqual(size,256**k)
            if k:
                self.assertGreater(size,256**(k-1))
        with self.assertRaises(ValueError):
            t.width(0)
        for n in (1,2,5,16,31):
            entries=t.catalog(n)
            self.assertEqual(entries,tuple(sorted(entries)))
            for _,kind,_,_ in entries:
                y = bytes(n)
                if kind == t.ONES:
                    y = bytes([255])*n
                elif kind == t.POWER:
                    y = b'\x01'+y[1:]
                body=t.body(kind,y)
                record=b'Y\0\0'+bytes([kind])+body
                self.assertEqual(t.decode(record,n),y)

    def test_bidirectional(self):
        rng=random.Random(81)
        for n in (1,2,12):
            for _ in range(10):
                x=rng.randbytes(n)
                jobs=t.schedule(x,False,Counter())
                self.assertEqual(jobs,sorted(jobs))
                seen={(p,k) for bound,k,token,model,ps in jobs for p in ps}
                for p,k,_ in prices(x):
                    self.assertIn((p,k),seen)
        # Nontrivial reverse join: test that the difference after XOR is constant.
        p=bytes([8,0])
        x=run(b'\x05'*64,p,True)
        self.assertIn(p,[q for _,k,_,_,ps in t.schedule(x,False,Counter()) if k==4 for q in ps])

    def test_shell_rank(self):
        for n in [1,2]:
            counts=Counter()
            for i in range(1<<(8*n)):
                x=i.to_bytes(n,'little')
                w=i.bit_count()
                data=t.rank_shell(x)
                self.assertEqual(t.U16.unpack_from(data)[0],w)
                r=int.from_bytes(data[2:],'little')
                self.assertEqual(counts[w],r)
                counts[w]+=1
                self.assertEqual(t.unrank_shell(n,w,r),x)
            self.assertEqual(counts,Counter({w:comb(n*8,w) for w in range(n*8+1)}))

    def test_macro_amortization(self):
        p=bytes([0,0])
        # A linear ramp has a constant first difference after the initial byte.
        x=run(b'\x01'+bytes(511),p,True)
        rng=random.Random(814)
        y=run(bytes(rng.randrange(4) for _ in range(512)),p,True)
        self.assertIsNone(self.check_plan(y*2)[1])
        self.assertEqual(self.check_plan(y*4)[1],p)
        self.check_plan(x*3+y)

    def test_reject_bad_data(self):
        for packet in (b'Y', b'Y\4', b'Y\0\xff\0', b'Y\0\0\xff', b'Y\0\0\2\x08',
                       b'Y\0\0\3\x09', b'Y\0\0\x0d\1\0\x08', b'Y\0\0\x0d\xff\xff',
                       b'Y\0\0\0!', b'Y\0\0\x08', b'Y\1\xff\xff\0\0',b'Y\2\0\0'):
            with self.assertRaises(ValueError):
                t.decode(packet,1)

    def test_general(self):
        with TemporaryDirectory() as tmp:
            w=Path(tmp)
            src,arc,out=(w/n for n in ('src','arc','out'))
            # Large alphabet, small weight. Raw fallback for tiny unmodeled chunk.
            x=(1<<456).to_bytes(64,'little')
            src.write_bytes(x)
            stats={}
            self.assertEqual(minarc.pack(src,arc,w,minarc.MIB,[],stats=stats,targets=True),'MNA9')
            self.assertEqual(stats['targets']['selected_bytes'],arc.stat().st_size)
            minarc.recover(arc,out,w,[])
            self.assertEqual(out.read_bytes(),x)
            src.write_bytes(b'A'*100)
            self.assertEqual(minarc.pack(src,arc,w,minarc.MIB,[],targets=True),'MNA1')

    def test_native_roundtrip(self):
        n=512*32768
        pkt=b'OCSW'+n.to_bytes(4,'little')+bytes(4)+b'\x08\x07'+bytes(10)+b'\x04'+bytes(512)+bytes(50)
        route=t.plan(bytes(512),Counter())
        wrapped=t.serialize(bytes(512),route,True)+pkt[:25]+pkt[537:]
        self.assertEqual(t.decode(wrapped,n),pkt)
        with self.assertRaises(ValueError):
            t.decode(wrapped,n-1)
