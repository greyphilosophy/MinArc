import unittest
from .search import choose, bounds, rank_order

class Counts(unittest.TestCase):
    def test_cost(self):
        for n,k in [(9,1),(10,0),(11,0)]:
            self.assertEqual(choose([10,n]),k)
    def test_precision(self):
        for n in range(1,65):
            for k in range(n+1):
                q=(2*k*n+n)//(2*n)
                self.assertEqual(bounds(n,q,n),(k,k))
        self.assertEqual(bounds(32,2,4),(12,19))
    def test_rank(self):
        self.assertEqual(sorted(rank_order),list(range(256)))
        for i,x in enumerate(rank_order):
            self.assertEqual(rank_order.index(x),i)

    def test_bins(self):
        for n in range(1,40):
            for d in range(1,40):
                for k in range(n+1):
                    q=(2*k*d+n)//(2*n)
                    l,r=bounds(n,q,d)
                    self.assertTrue(l<=k<=r)
                    if d>=n: self.assertEqual((l,r),(k,k))
                    if l: self.assertLess((2*(l-1)*d+n)//(2*n),q)
                    if r<n: self.assertGreater((2*(r+1)*d+n)//(2*n),q)

    def test_streams(self):
        from .bench import trial,Path,tempfile
        import random
        noise=random.Random(7).randbytes(1025)
        data=b''.join([bytes(range(256)),bytes(128),b'a'*31+b'b',noise,b'Calgary '*64])
        with tempfile.TemporaryDirectory() as w:
            for m,f in [(m,0) for m in range(6)]+[(5,1),(5,2),(1,3),(1,4),(5,3),(5,4)]:
                r=trial(Path(w),data,m,f)
                if f:
                    self.assertGreater(r['corrections'],0)
                    self.assertGreater(r['blocks'],r['corrections'])

    def test_spacing(self):
        from .spacing import extended
        from .search import menu
        masks=[0]+[255]*31
        offered=[r[1][0] for r in extended(masks)]
        self.assertEqual(len(set(offered)),29)
        self.assertEqual(len(offered),29)
        initial=[s[1][0] for s in menu(masks) if s[0].startswith('endpoints')]
        for d in range(1,17):
            self.assertIn(1|(1<<d),offered+initial)
            self.assertIn(1|(1<<d)|(1<<(d//2)),offered)
