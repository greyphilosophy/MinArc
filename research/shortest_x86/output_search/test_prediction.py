"""Small executable round trips and arithmetic edge cases."""
from pathlib import Path
import random
import json
import tempfile
import unittest

from predict import HERE, build, command, tokens


class PredictionTest(unittest.TestCase):
    def test_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            rng = random.Random(19)
            for i, data in enumerate((b'\xff', b'\0'*2048, bytes(range(256))*4,
                                      rng.randbytes(4097), b'abracadabra'*73,
                                      b'\x80\0\xff'*80, b'Hello WORD '*22, b'\x01')):
                with self.subTest(i=i):
                    image, row = build(work, data, data, i, False)
                    self.assertEqual(row['bytes'], row['packet']+row['overhead'])
                    self.assertEqual(image[:4], b'\x7fELF')
                    self.assertIn((work/'packet').read_bytes(), image)

    def test_grammar(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            sample = random.Random(1).randbytes(40000)
            data = sample + sample[:256] + bytes(range(256))*2 + b'z'*120
            stream = tokens(work, data)
            _, row = build(work, data, stream, 5, True)
            self.assertEqual(row['source'], len(stream))

    def test_range_oracle(self):
        # Compare the exact C writer with an independent interval reader.
        harness = r"""
        #define main unused_main
        #include "predict.c"
        #undef main
        int main(void) {
            hi = UINT32_MAX;
            unsigned p, y;
            while (scanf("%u%u",&p,&y)==2) bit(p,y);
            for (int k=24; k>=0; k-=8) WRITE(lo>>k);
        }
        """
        rng = random.Random(73)
        pairs = [(rng.choice([1,4095,2048,rng.randrange(1,4096)]),rng.randrange(2))
                 for _ in range(10000)]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work/'oracle.c').write_text(harness)
            command(work, 'gcc', '-I', HERE, '-DENCODE', '-DSIZE=1', '-DORDER=0',
                    '-DBITS=12', '-DRATE=16', '-DMIX=0', '-DEXTRA=0',
                    'oracle.c', '-o', 'oracle')
            raw = ''.join(f'{p} {b}\n' for p,b in pairs).encode()
            packet = command(work,'./oracle',data=raw)
        code = int.from_bytes(packet[:4],'big')
        low, high, pos = 0, 2**32-1, 4
        for p,b in pairs:
            boundary = low+(high-low)//4096*(4096-p)
            self.assertEqual(code>boundary,b)
            if b:
                low = boundary+1
            else:
                high = boundary
            while low//2**24==high//2**24:
                low = low%2**24*256
                high = high%2**24*256+255
                code = code%2**24*256+packet[pos]
                pos += 1
            self.assertLessEqual(low,code)
            self.assertLessEqual(code,high)
        self.assertEqual(pos,len(packet))

    def test_ledger(self):
        from prediction_check import certificate, check
        report = json.loads((HERE/'prediction.json').read_text())
        self.assertEqual(certificate(report), (HERE/'PredictionMinimum.lean').read_text())
        report['rows'][3]['overhead'] -= 1
        with self.assertRaises(ValueError):
            check(report)
        report['rows'][3]['overhead'] += 1
        report['rows'].pop()
        with self.assertRaises(ValueError):
            check(report)

    def test_split(self):
        for width in (1, 2, 4095, 4096, 4097, 2**24, 2**32-1):
            for p in range(1,4096):
                mid = (width >> 12)*(4096-p)
                self.assertTrue(0 <= mid < width)


if __name__ == '__main__':
    unittest.main()
