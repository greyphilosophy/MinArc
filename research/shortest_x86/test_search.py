import unittest
from search import solve, replay

class Search(unittest.TestCase):
    def test_small(self):
        for x, size in [(b'',1),(b'\0',2),(b'A',4),(b'\0'*4,4)]:
            r = solve(x)
            self.assertEqual((r['lower'],r['upper']),(size,size))
            self.assertEqual(replay(bytes.fromhex(r['hex']),len(x),64),x)

    def test_ramp(self):
        r = solve(bytes(range(32)))
        self.assertEqual((r['lower'],r['upper'],r['hex']),(6,6,'aafec0e2fbc3'))
        self.assertIsNone(replay(bytes.fromhex(r['hex']),32,96))

    def test_limited(self):
        x = b'AB'
        a = solve(x,trials=0)
        self.assertEqual((a['lower'],a['upper']),(1,5))
        self.assertEqual(solve(x,trials=3)['lower'],3)
        self.assertEqual(solve(x,ceiling=2)['lower'],3)
        self.assertTrue(solve(x)['optimal'])

    def test_prior(self):
        x = bytes(range(32))
        prior = bytes.fromhex('aafec0e2fbc3')
        r = solve(x,prior)
        self.assertEqual((r['search_through'],r['lower'],r['upper']),(5,6,6))
        self.assertEqual(solve(x,prior,trials=0)['upper'],6)
        with self.assertRaises(ValueError):
            solve(b'A',b'\xaa\xc3')
        with self.assertRaises(ValueError):
            solve(b'A',fuel=2)
        self.assertEqual(solve(b'A',bytes.fromhex('b041aac3'),trials=0)['upper'],4)
        self.assertEqual(solve(b'A',bytes.fromhex('b041aac3'))['hex'],'f3a4c341')

    def test_reject(self):
        for candidate in ['e2fec3','aae2ffc3','aae2fcc3','aab0c3','aaaac3','c3aa','ff']:
            self.assertIsNone(replay(bytes.fromhex(candidate),0,8))

    def test_layers(self):
        from search import layer
        for size,count in enumerate([1,1,260,520,68121],1):
            programs = list(layer(size))
            self.assertEqual(len(programs),count)
            self.assertEqual(len(set(programs)),count)
            self.assertTrue(all(len(p)==size for p in programs))
