import unittest
from overlap import LEARNED, select


class Learned(unittest.TestCase):
    def test_grid(self):
        for prices, expected in [([9,10,11,12,13],0), ([9]*5,0), ([10,9,8,7,6],7)]:
            rows = [dict(mode=m, bytes=b) for m,b in zip(LEARNED, prices)]
            self.assertEqual(select(rows, LEARNED)['mode'], expected)
            with self.assertRaises(ValueError):
                select(rows[:-1], LEARNED)

    def test_native(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from test_sequence import fork
        from overlap import trial, digest
        import random
        data = b'a'*8192 + fork() + random.Random(2).randbytes(4096) + b'hello '*200
        import compact_search
        from unittest.mock import patch
        from array import array
        traces = []
        command = compact_search.command

        def capture(folder, *args, **kwargs):
            result = command(folder, *args, **kwargs)
            if args[0] == './encode':
                traces.append(array('H', (folder/'trace').read_bytes()))
            return result

        with TemporaryDirectory() as tmp, patch.object(compact_search, 'command', capture):
            rows = [trial(data, Path(tmp), mode) for mode in LEARNED]
        self.assertEqual(len(traces), len(LEARNED))
        for mode, trace in zip(LEARNED[1:], traces[1:]):
            expected = array('H', reference(data, iter(traces[0]), mode))
            self.assertTrue(trace == expected, mode)
        self.assertEqual(len({r['costs']['trace_sha'] for r in rows}), len(LEARNED))
        self.assertTrue(all(r['output'] == digest(data) for r in rows))

    def test_certificate(self):
        from overlap_check import HERE, check
        import json
        report = json.loads((HERE/'learned.json').read_text())
        self.assertEqual(check(report, modes=LEARNED), (HERE/'LearnedPrice.lean').read_text())
        report['rows'][-1]['mode'] = 6
        with self.assertRaises(ValueError):
            check(report, modes=LEARNED)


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
            cell = (p//32, match, repeat, k if mode==7 else None)
            zeros, ones, prior = cells.get(cell, (0,0,1))
            mid = (p//32)*32+16
            n = zeros+ones
            q = mid if mode==4 else max(1, min(4095,
                (4096*ones+16*mid+n//2)//(n+16)))
            w = 1024 if mode==5 else prior
            yield (w*q+(4096-w)*p+2048)//4096
            y = (byte>>k)&1
            hit = w*(q if y else 4096-q)
            evidence = hit+(4096-w)*(p if y else 4096-p)
            prior = 1+(4094*hit+evidence//2)//evidence
            shrink = int(n == 1023)
            cells[cell] = ((zeros+1-y)>>shrink, (ones+y)>>shrink, prior)
            if match and match-1 != y:
                distance = 0
