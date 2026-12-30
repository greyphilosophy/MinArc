import random
import unittest
from .model import (SQ, normalize, rank_one, fwht, spectrum, PIVOTS, encode_masks,
                    parse_masks)
from .tensor import canonical,sign
from .search import candidates
from .certify import KEYS


class Dequant(unittest.TestCase):
    def test_zero_and_boundaries(self):
        self.assertIsNone(SQ([[],[0,0]]).sample(0))
        z = SQ([[0],[2,-1],[0],[1,1,1],[]])
        self.assertEqual(z.norm2,8)
        self.assertEqual(z.query(1,1),-1)
        self.assertEqual([z.sample(t) for t in range(8)], [1]*5+[3]*3)
        for bad in [-1,8]:
            with self.assertRaises(ValueError):
                z.sample(bad)

    def test_walsh_direct_and_tensors(self):
        test = bytes(range(255,-1,-1))*2
        a = spectrum(test,2)
        for f in (0,1,7,42,83,216,255):
            self.assertEqual(a[f],tuple(sum(sign(x,f)*(1 if y & (1<<j) else -1)
                for x,y in zip(test,test[2:])) for j in range(8)))
        self.assertEqual(fwht(fwht(list(test))),[len(test)*x for x in test])
        props,choices = candidates(test,list(range(32)))
        self.assertEqual(len(choices),14)
        self.assertTrue(all(x['schedules']==28 for x in canonical(props)))
        props[0]['mask'] ^= 1
        with self.assertRaises(ValueError):
            canonical(props)

    def test_rank_and_pivot(self):
        rng = random.Random(9)
        for data in (bytes(4800), b'\xff'*4800, rng.randbytes(4800),
                     bytes(range(25))*192):
            for pivot in (*PIVOTS,(0,0),(190,24)):
                e=rank_one(data,pivot)
                self.assertEqual(rank_one(e,pivot,True),data)
                if pivot:
                    a,k=pivot
                    self.assertEqual(e[:25*(a+1)],data[:25*(a+1)])
                    self.assertEqual(e[k::25],data[k::25])
        with self.assertRaises(ValueError):
            rank_one(b'bad',(0,0))

    def test_wire(self):
        ms = [0,255,65535,1<<63]*8
        self.assertEqual(parse_masks(encode_masks(ms)),ms)
        with self.assertRaises(ValueError):
            encode_masks([66]*32)
        for x in (b'\xe8'+(355).to_bytes(4,'little')+bytes(600), bytes(1024)):
            self.assertEqual(normalize(normalize(x),True),x)
        self.assertEqual([h*42+f*3+r for h,f,r in KEYS],list(range(126)))


if __name__=='__main__':
    unittest.main()
