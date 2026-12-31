import unittest
from .search import grid, minimum, recover
class Precision(unittest.TestCase):
    def test_minimum(self):
        for n in range(1,65):
            for lo in range(n):
                for hi in range(lo+1,n+1):
                    d=minimum(n,lo,hi)
                    self.assertTrue(1<=d<=n)
                    for m in range(1,d):
                        self.assertLess(len(set(grid(n,m,k) for k in range(lo,hi+1))),hi-lo+1)
                    for k in range(lo,hi+1):
                        self.assertEqual(recover(n,d,lo,hi,grid(n,d,k)),k)
    def test_nonmonotone(self):
        self.assertEqual(minimum(8,3,4),1)
        self.assertEqual(grid(8,2,3),grid(8,2,4))

    def test_population_bounds(self):
        for n in range(1,128):
            d=n//2+1
            self.assertEqual(minimum(n,n-1,n),d)
            self.assertEqual(minimum(n,0,n),n)
        with self.assertRaises(ValueError):
            recover(8,1,3,4,2)
        with self.assertRaises(ValueError):
            minimum(8,5,4)

    def test_run_construction_and_bound(self):
        # Exhaust all strings through length 8 and all one-bit prefix perturbations.
        from itertools import product
        for n in range(1,9):
            for word in product((0,1),repeat=n):
                x=[b^word[0] for b in word]
                points=[0]+[i for i in range(1,n) if x[i]!=x[i-1]]+[n]
                spans=list(zip(points[1::2],points[2::2]))
                k=sum(b-a for a,b in spans)
                self.assertEqual(k,sum(x))
                self.assertEqual(len(spans)+1,len(points)//2+len(points)%2)
                prefix=[sum(x[:i]) for i in range(n+1)]
                for i in points:
                    t=prefix.copy()
                    t[i]+=1 if i and x[i-1]==0 else -1
                    other=[b-a for a,b in zip(t,t[1:])]
                    self.assertNotEqual(other,x)
                    self.assertTrue(set(other)<={0,1})
                    for a in range(n):
                        for b in range(a+1,n+1):
                            if i!=a and i!=b:
                                self.assertEqual(sum(x[a:b]),sum(other[a:b]))
                d=minimum(n,k,k+1)
                for y in product((0,1),repeat=n):
                    if grid(n,d,sum(y))!=grid(n,d,k): continue
                    if all(grid(b-a,(b-a)//2+1,sum(y[a:b]))==(b-a)//2+1 for a,b in spans):
                        self.assertEqual(list(y),x)

    def test_causal_grid(self):
        for n in [4,8,16]:
            for k in range(n):
                d=minimum(n,k,k+1)
                self.assertEqual(grid(n,d,k+1),grid(n,d,k)+1)
                self.assertEqual(d==1,k==n//2-1)
