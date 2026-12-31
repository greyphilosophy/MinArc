import copy, json, unittest
from composition_search import *
from certify_composition import certify, PHASES, SHARED, verify_output

class Tests(unittest.TestCase):
    def test_grid(self):
        self.assertEqual([len(list(choices(p))) for p in PHASES],[36,12,12,16])
        for shift,share,*_ in choices('grid'):
            src = architecture((HERE/'prefix.c').read_text(),shift,share)
            self.assertIn(f'history>>{shift}',src)
            self.assertIn(f'history>>{shift*2}',src)
            self.assertEqual(src.count('&127)*8+j'),3*int(share))
    def test_route(self):
        for size in [0,1,24,25,26,4800]:
            raw = bytes(i%251 for i in range(size))
            for stride in [0,1,25]:
                a = bytearray(route(raw,stride))
                if stride:
                    for i in range(stride,len(a)):
                        a[i] ^= a[i-stride]
                self.assertEqual(a,raw)
    def test_contract(self):
        self.assertEqual(compare(LIMIT,True,True),'witness')
        self.assertEqual(compare(LIMIT,True,False),'unresolved')
        self.assertEqual(compare(0,False,True),'unresolved')
        self.assertEqual(compare(LIMIT+1,True,True),'above budget')
        with self.assertRaises(ValueError):
            verify_output(b'')
    def test_tamper(self):
        phases=json.loads((HERE/'joint_prefix.json').read_text())['phases']
        for key in ['shift','cut','packed','total','tail','salt']:
            d=copy.deepcopy(phases)
            d['grid']['rows'][1][key]+=1
            with self.assertRaises(ValueError):
                certify(d,{})
        phases['grid']['rows'].pop()
        with self.assertRaises(ValueError):
            certify(phases,{})

if __name__=='__main__':
    unittest.main()
