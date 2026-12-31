import random
import subprocess as sp
import tempfile
import unittest
from pathlib import Path

from search import HERE, layout, synthesize, walk
from mutate import evaluate


class OutputTest(unittest.TestCase):
    def test_walk(self):
        for seed in range(32):
            for n in (4,6):
                self.assertEqual(set(walk(n, random.Random(seed))),set(range(n)))

    def test_refuse_unknown_control(self):
        with self.assertRaises(ValueError):
            layout(bytes(571314),14)

    def test_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            data = bytes(range(256))*2 + b'abcde'*43 + b'Z'*134
            rows,_ = synthesize(data,folder,random.Random(1))
            self.assertEqual(len(rows),4)
            self.assertTrue(all(rows[3][1]['counts'][1:]))
            self.assertEqual(rows[0][1]['packet'],len(data)+(len(data)+127)//128)
            rng = random.Random(1)
            long = rng.randbytes(40000)
            for target in (b'x', bytes(range(255,-1,-1)),long+long[:255],b'xyz'*50):
                evaluate(folder,target,(16,240,1))

    def test_oracle(self):
        # Exhaust all legal edges on short targets with a separate forward DP.
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            sp.run(['g++','-std=c++17',HERE/'synth.cpp','-o','synth'],cwd=folder,check=True)
            for x in (b'a',b'abcdabcdabcd',b'zzzzz',bytes([254,255,0,1,2]),b'hello world'):
                lines = sp.check_output(['./synth'],cwd=folder,input=x).splitlines()
                for mask,line in enumerate(lines):
                    costs = [0]+[1000]*len(x)
                    for i in range(len(x)):
                        for j in range(i+1,len(x)+1):
                            part = x[i:j]
                            price = len(part)+1
                            if mask&1 and len(part)>=3 and len({
                                    (b-a)%256 for a,b in zip(part,part[1:])})==1:
                                price = 3
                            if mask&2 and len(part)>=4 and any(
                                    x[p:p+len(part)]==part for p in range(i)):
                                price = min(price,4)
                            costs[j] = min(costs[j],costs[i]+price)
                    self.assertEqual(int(line.split()[0]),costs[-1])


if __name__ == '__main__':
    unittest.main()
