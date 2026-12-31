import unittest
from .guild_search import windows, rank, synthesize
from . import guild_codec, numerical


class Discovery(unittest.TestCase):
    def test_offsets(self):
        for count in (2,3,5):
            for n in (8192,8201,16384,24577,3141622,67108864):
                offsets=windows(n,8192,count)
                self.assertEqual(offsets,sorted(set(offsets)))
                self.assertEqual(offsets[0],0)
                self.assertEqual(offsets[-1]+8192,n-n%8192)
                self.assertTrue(all(i%8192==0 for i in offsets))
        with self.assertRaises(ValueError):
            windows(8191,8192)

    def test_equivalence(self):
        self.assertEqual(synthesize(['22','4'],['dd','gg','f']),['4dd','4f'])
        self.assertIn('4dd',guild_codec.menu())
        x=bytes(range(256))*32
        for p in guild_codec.menu():
            self.assertEqual(guild_codec.block(guild_codec.block(x,p),p,True),x)

    def test_regret(self):
        scores=rank({'a':[0,80,80],'b':[4,20,20]}, {'a':0,'b':3})
        self.assertLess(scores['b'], scores['a'])
        with self.assertRaises(ValueError):
            rank({'a':[1],'b':[1,2]}, {'a':0,'b':0})

    def test_padded_models(self):
        from research.bench_guild import samples
        raw=bytes(8192)+dict(samples())['waves']
        layouts=[numerical.nominate(raw[i:i+8192])[0] for i in windows(len(raw),8192)]
        self.assertEqual(layouts[0].width,1)
        self.assertIn(numerical.Layout('<f',0,32,0),layouts)
