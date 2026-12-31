import json
from pathlib import Path
import unittest

from synthesis.build import emit, endpoints, masks, solve, table
from synthesis.runner import WINNER, native
from synthesis.side import replay

HERE = Path(__file__).resolve().parent / 'synthesis'
DIGITS = bytes.fromhex('8f8d8c8f8c1d1d5c8e0f00bf8c4f0e1c0e8d8c8e00c700c7871c00c700c78d8f00c7864e4e8e4e4f7e0f7f3e8e8f8f8c00c71d4f1c8a8f8f8c8dfe01c76f8a5c8e01c70e1c7f948b1c91ad0e8d8c8e8f8c8e8e8f8d')


class Joint(unittest.TestCase):
    def test_independent_forward(self):
        rows = masks(bytes(995)+DIGITS)
        self.assertEqual((len(rows),sum(e for _,e in rows)),(76,32))
        minimum = 1000
        for n in range(8):
            for b in range(256):
                op, digits = table(rows,n,b)
                stream = iter(digits)
                recovered = []
                for t in stream:
                    x = ((t>>1 or next(stream))+b)&255
                    bits = format(x,'08b')
                    recovered.append((int(bits[n:]+bits[:n],2), t&1))
                self.assertEqual(rows,recovered)
                minimum = min(minimum,len(op)+len(digits))
        self.assertEqual(minimum,104)
        self.assertEqual(table(rows,0,185)[1],DIGITS)

    def test_side(self):
        self.assertEqual(list(endpoints(2978887498,3018017661,bytes(4))),
                         [(1,0xb18e3800),(2,0xb18f0000),(3,0xb2000000)])
        self.assertEqual(list(endpoints(1,1,bytes(4))),[])
        self.assertRaises(ValueError,replay,b'',b'',b'',b'')

    def test_bounds(self):
        receipt = json.loads((HERE/'receipt.json').read_text())
        self.assertEqual(receipt['sha'],WINNER)
        self.assertEqual(receipt['size'],571314-107+104-4)
        for k,row in receipt['overlaps'].items():
            self.assertEqual(row['size'],571307+12-int(k))
        self.assertRaises(ValueError, solve, b'bad')
        self.assertRaises(ValueError, native, b'bad', b'')
        for a in (40,44):
            self.assertRaises(ValueError,emit,bytes(1200),bytes(26),bytes(78),a,True)
        self.assertRaises(ValueError, emit, bytes(1100), bytes(22), bytes(85), 0, True)

    def test_replay_evidence(self):
        from synthesis.runner import validate_native
        row = dict(image=WINNER, bytes=571307, exit=0, stderr=0, exact=True,
                   size=3141622, sha='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        validate_native(row)
        for key, bad in dict(image='other', bytes=0, exit=-9, stderr=1,
                             exact=False, size=0, sha='bad').items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_native({**row, key: bad})
        self.assertNotIn('native', json.loads((HERE/'receipt.json').read_text()))
