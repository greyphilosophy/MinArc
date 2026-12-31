import unittest
from .search import choose, MODES


class Routes(unittest.TestCase):
    def test_selection(self):
        rows = [dict(mode=m, columns=c, total=100)
                for m in MODES for c in (True, False)]
        self.assertIs(choose(rows), rows[0])
        rows[-1]['total'] = 99
        self.assertIs(choose(rows), rows[-1])
        rows[-1]['total'] = 101
        self.assertIs(choose(rows), rows[0])
        with self.assertRaises(ValueError):
            choose(rows[:-1])

    def test_receipts(self):
        import json
        from .audit import check, HERE
        report, native = (json.loads((HERE/name).read_text())
                          for name in ('prices.json', 'native.json'))
        self.assertEqual(check(report,native), (HERE/'Prices.lean').read_text())
        with self.assertRaises(ValueError):
            check(report,dict(native,exact=False))
        report['rows'][-1]['packed'] -= 1
        with self.assertRaises(ValueError):
            check(report,native)

    def test_forecasts(self):
        from array import array
        from pathlib import Path
        import random
        import subprocess as sp
        import tempfile
        from .search import compile_filter, source
        rng = random.Random(156)
        data = b'a'*1500 + b'abcdabcxabcdabcy'*50 + rng.randbytes(400)
        probs = [rng.choice((0,32767,16384,rng.randrange(32768))) for _ in range(len(data)*8)]
        words = array('I',(p | (11<<16) | (((data[i//8]>>(7-i%8))&1)<<24)
                           for i,p in enumerate(probs)))
        with tempfile.TemporaryDirectory() as td:
            w = Path(td)
            for mode in MODES[1:]:
                self.assertIn('route.learn(y)',source(mode))
                compile_filter(w,mode)
                out = sp.check_output([w/'recode'],input=words.tobytes())
                expected = array('I',((word & 0xffff0000) | p for word,p in
                                      zip(words,reference(data,iter(probs),mode))))
                self.assertTrue(expected.tobytes()==out,mode)


def reference(data, base, mode):
    """Recompute the C forecast from the unchanged reader's bit trace."""
    last, cells = {}, {}
    distance = 0
    for i, byte in enumerate(data):
        h = 0
        for j in range(1,5):
            h = (257*h + (1+data[i-j] if i >= j else 0)) & 0xffffffff
        h = ((h ^ (h>>16))*0x7feb352d) & 0xffffffff
        key = (h ^ (h>>15)) & 0xfffff
        if not distance and key in last:
            distance = i-last[key]
        last[key] = i
        for k in reversed(range(8)):
            p = next(base)
            match = 1 + ((data[i-distance]>>k)&1) if distance else 0
            repeat = 0
            if i and data[i-1]>>(k+1) == byte>>(k+1):
                repeat = 1 + ((data[i-1]>>k)&1)
            cell = (p//256, match, repeat, k if mode==7 else None)
            zeros, ones, prior = cells.get(cell, (0,0,1))
            mid = (p//256)*256+128
            n = zeros+ones
            q = mid if mode==4 else (
                (32768*ones+16*mid+n//2)//(n+16))
            w = 1024 if mode==5 else prior
            yield (w*q+(4096-w)*p+2048)//4096
            y = (byte>>k)&1
            hit = w*(2*q+1 if y else 65535-2*q)
            evidence = hit+(4096-w)*(2*p+1 if y else 65535-2*p)
            prior = 1+(4094*hit+evidence//2)//evidence
            shrink = int(n == 1023)
            cells[cell] = ((zeros+1-y)>>shrink, (ones+y)>>shrink, prior)
            if match and match-1 != y:
                distance = 0
