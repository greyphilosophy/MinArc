import unittest
from .models import PLANS, render
from .audit import audit, read, validate


class Successors(unittest.TestCase):
    def test_evidence(self):
        self.assertLess(audit()['total'],570000)

    def test_missing_or_duplicate(self):
        rows=read('ledger.json')['rows']
        for trial in (rows[:-1],rows[:-1]+rows[:1]):
            with self.assertRaises(ValueError):
                validate(trial)

    def test_repricing(self):
        rows=read('ledger.json')['rows']
        rows[2]['packed']+=1
        with self.assertRaises(ValueError):
            validate(rows)

    def test_channels(self):
        for name in PLANS:
            src,_=render(name)
            cached,_=render(name,True)
            self.assertNotIn('fread(',src)
            self.assertIn('fread(features+18,8,1,cache)',cached)
            if name!='large':
                self.assertIn('features[19]=v;',src)
                for s in (src,cached):
                    self.assertIn('features[20]=',s)
                    self.assertIn('remember(y);hist=2*hist+y;',s)
                    self.assertIn('if(savedPrefix>=128)',s)
                    self.assertEqual(s.count('vote(prefix,'),1)

    def test_prefix(self):
        for byte in range(256):
            for i in range(8):
                prefix=(256+byte)>>(8-i)
                pair=(256+byte)>>(8-prefix.bit_length())
                self.assertEqual(pair>>1,prefix)
                self.assertEqual(pair&1,(byte>>(7-i))&1)
                self.assertNotEqual(0,prefix)

    def test_wrap(self):
        for depth in (64,128,256):
            for cursor in (0,1,depth-1,depth,2**32-1):
                slots=[((cursor-1-i)%2**32)&(depth-1) for i in range(depth)]
                self.assertEqual(len(set(slots)),depth)
                self.assertEqual(slots[-1],cursor%depth)
