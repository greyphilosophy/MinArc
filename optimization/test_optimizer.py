import itertools
import random
import unittest

from .optimizer import solve, simplify

def reference(fees, menu):
    return min(sum(c for c,_ in p)+sum(fees[i] for i in {j for _,ids in p for j in ids})
               for p in itertools.product(*menu))

class Tests(unittest.TestCase):
    def test_sharing(self):
        menu = [[(6,[]),(3,[0])]]*2
        for method in ['dual','closure','dp','branch','auto']:
            r = solve([5],menu,method)
            self.assertEqual((r['cost'],r['lower']), (11,11))
            self.assertEqual(r['indices'], [1,1])

    def test_dual_gap(self):
        # Triangle vertex cover. No integer price split can reach two.
        menu = [[(0,[a]),(0,[b])] for a,b in [(0,1),(1,2),(2,0)]]
        r = solve([1]*3,menu,'dual')
        self.assertLess(r['lower'],2)
        self.assertFalse(r['optimal'])
        with self.assertRaises(ValueError):
            solve([1]*3,menu,'closure')
        for method in ('dp','branch','auto'):
            r = solve([1]*3,menu,method)
            self.assertEqual((r['cost'],r['lower']),(2,2))

    def test_equivalence(self):
        self.assertEqual(simplify(bytes([7,7,8,9,0,7,7])), bytes([0,7,7]))
        self.assertEqual(simplify(bytes([1,7,7,7,0,9,8])),bytes([1,7,0,9,8]))
        self.assertEqual(simplify(bytes([2,7,7,9,8,0])), bytes([2,7,7,0]))
        self.assertEqual(simplify(bytes([20,7,7])),bytes([20,7,7]))
        self.assertEqual(solve([4], [[(6,[0]), (5,[0,0]), (4,[])]],'dp')['removed'],2)

    def test_bad_inputs(self):
        for fees,menu in [([1],[[]]), ([],[[(2,[0])]]),([-1],[]),([],[ [(-1,[])] ])]:
            with self.assertRaises(ValueError):
                solve(fees,menu)

    def test_random(self):
        rng=random.Random(731)
        for i in range(200):
            fees=[rng.randrange(9) for _ in range(rng.randrange(1,6))]
            menu=[[(rng.randrange(12),rng.choices(range(len(fees)),k=rng.randrange(4)))
                   for _ in range(rng.randrange(1,5))] for _ in range(rng.randrange(6))]
            best=reference(fees, menu)
            for method in ('dp','branch','auto','dual'):
                r=solve(fees,menu,method)
                self.assertLessEqual(r['lower'],best)
                self.assertGreaterEqual(r['cost'],best)
                if method!='dual':
                    self.assertEqual(r['cost'],best)
            binary=[[(rng.randrange(15),[]),(rng.randrange(8),rng.sample(range(len(fees)),rng.randrange(len(fees)+1)))]
                    for _ in range(rng.randrange(7))]
            ans=solve(fees,binary,'closure')
            self.assertEqual(ans['cost'],reference(fees,binary))
            self.assertTrue(ans['optimal'])
