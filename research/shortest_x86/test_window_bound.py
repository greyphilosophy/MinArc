from pathlib import Path
import subprocess
import tempfile
import unittest
import random

from window_bound import exclusions, storage, inventory


def simple(data):
    for k in range(1,25):
        words={data[i:i+k] for i in range(len(data)-k+1)}
        yield k,len(words),sum(w[4:]!=w[:-4] for w in words)


class Windows(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            s=b'abcd'*42+random.Random(18).randbytes(257)+b'xyz'*20
            self.assertEqual(inventory(p,s),list(simple(s)))
            for s in [b'',b'a',bytes(500),b'aaaaaaaabaaaaaaa',bytes(range(200))]:
                got=subprocess.check_output(['./windows'],input=s,cwd=tmp)
                self.assertEqual([tuple(map(int,x.split())) for x in got.splitlines()],list(simple(s)))

    def test_threshold(self):
        counts=[(11,1975917,1975826)]
        self.assertEqual(storage(counts,140287),572976)
        self.assertEqual(exclusions(counts,572971)['through_fuel'],140287)
        self.assertLessEqual(storage(counts,140288),572971)

    def test_mixed_blocks(self):
        rng=random.Random(19)
        for length in range(1,64):
            code=rng.randbytes(length)
            pieces=[code, rng.randbytes(8), rng.randbytes(4)*45,code[::-1][:6],
                    code[1:],code[:length//2],bytes(80)]
            for count in range(1,len(pieces)+1):
                target=b''.join(pieces[:count])
                rows=list(simple(target))
                self.assertLessEqual(storage(rows,count),length)
                self.assertLess(exclusions(rows,length)['through_fuel'],count)
