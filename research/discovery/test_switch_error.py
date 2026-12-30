"""Independent stage reference, including zero history, ties and counter aging."""
from collections import defaultdict
from pathlib import Path
import random
import struct
import subprocess
import tempfile
import unittest

FULL = 1 << 30
SOURCE = r"""
#include <algorithm>
#include <cstdio>
#include <cstdint>
using namespace std;
using U=uint32_t;
using W=uint64_t;
#include "switch_error.h"
int main(){
    static Correction model;
    U q,bit;
    while(scanf("%u %u",&q,&bit)==2){
        auto p=model.predict(q);
        fwrite(&p,4,1,stdout);
        model.learn(bit);
    }
}
"""


def reference(events, masks, depth):
    banks = [defaultdict(lambda: (0,0,0)) for _ in range(depth)]
    histories = [0]*depth
    for i, (q, bit) in enumerate(events):
        for j in range(depth):
            high = q > FULL//2
            p = min(q, FULL-q)
            expected = (p+8192)//16384
            keys = tuple((histories[j]&m).bit_count()%2 for m in masks)
            key = high, max(0,expected.bit_length()-1), i%8, keys
            mass, misses, count = banks[j][key]
            z = p*(1048576+misses)//(1048576+mass)
            z = max(1, p//2, min(FULL-1, 2*p+1, z))
            q = FULL-z if high else z
            error = int(high) ^ bit
            histories[j] = (2*histories[j]+error) % (1<<32)
            row = mass+expected, misses+65536*error, count+1
            banks[j][key] = tuple(v//2 for v in row) if count == 4095 else row
        yield q


class SwitchError(unittest.TestCase):
    def test_corrections(self):
        rng = random.Random(94)
        events = [(FULL//2, 0)]*40000
        events += [(0, 0), (FULL, 1), (FULL-1, 0), (1, 1), (FULL//2+1, 0)]
        events += [(rng.randrange(FULL+1), rng.randrange(2)) for _ in range(8192)]
        data = ''.join(f'{p} {b}\n' for p,b in events).encode()
        for masks, depth in [((129,0,0),1), ((0x80000081,0x10101,0x411),2)]:
            with self.subTest(masks=masks), tempfile.TemporaryDirectory() as tmp:
                exe = Path(tmp)/'test'
                flags = [f'-DDISCOVERY_{name}={value}u'
                         for name,value in zip(('MASK','SECOND','THIRD','DEPTH'),(*masks,depth))]
                subprocess.run(['g++','-O2','-std=c++17','-I',Path(__file__).parent,
                                *flags,'-x','c++','-','-o',exe],input=SOURCE.encode(),check=True)
                results = subprocess.check_output([exe],input=data)
                expected = b''.join(struct.pack('<I',v) for v in reference(events,masks,depth))
                self.assertEqual(results, expected)

    def test_published_ledger(self):
        import json
        import re
        here = Path(__file__).resolve().parent
        primary = json.loads((here/'switching.json').read_text())
        sweep = json.loads((here/'calibration.json').read_text())
        checks = json.loads((here/'replay.json').read_text())
        self.assertEqual(len(checks['streams']), 34)
        rows = primary['rows'] + sweep['rows']
        table = (here/'SwitchError.lean').read_text().split('def ledger :',1)[1].split('def price',1)[0]
        self.assertEqual([(r['stream'],r['reader']) for r in rows],
                         [(int(a),int(b)) for a,b in re.findall(r'\((\d+), (\d+)\)',table)])
        for row in rows:
            self.assertEqual(row['bits']+row['padding'],8*row['stream'])
            self.assertEqual(row['framing'],107)
            self.assertEqual(row['total'],row['reader']+107+row['stream'])
        self.assertEqual(min(rows,key=lambda r:r['total'])['name'], sweep['winner'])
        self.assertEqual(sweep['recovered'], primary['source'])
        for row in primary['rows']:
            self.assertEqual(row['recovered'], primary['source'])
