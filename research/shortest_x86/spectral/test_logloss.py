import json
import subprocess
import tempfile
import unittest
from .logloss import HERE, certify, modes


class LogTests(unittest.TestCase):
    def test_step(self):
        program = modes()+r"""
#include <cstdio>
int main() {
    int n, base, gain, delta, y;
    while(scanf("%d%d%d%d%d",&n,&base,&gain,&delta,&y)==5) {
        spectral::n=n;
        spectral::gain=gain;
        spectral::delta=delta;
        localLog::base=base;
        spectral::p=base+gain*delta/32768;
        spectral::learn(y);
        printf("%d\n", spectral::gain);
    }
}"""
        cases = []
        expected = []
        for n in [32768,65536]:
            for base in [1,23,n//2,n-1]:
                room = min(base,n-base)
                for d in [-room,0,room]:
                    for g in [-32768,-73,0,1337,32768]:
                        for y in [0,1]:
                            if n == 32768 and base + int(g*d/32768) >= n:
                                continue
                            cases.append(f'{n} {base} {g} {d} {y}\n')
                            p = base + int(g*d/32768)
                            mass = 2*p + (n==32768)
                            obs = mass if y else 2*n-mass
                            step = int((2*y-1)*4096*d/max(1,obs))
                            expected.append(max(-32768,min(32768,g+step)))
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['g++','-std=c++17','-x','c++','-','-o','step'],
                           cwd=tmp,input=program,text=True,check=True)
            out = subprocess.check_output(['./step'],cwd=tmp,input=''.join(cases),text=True)
        self.assertEqual(list(map(int,out.split())),expected)

    def test_receipts(self):
        data = json.loads((HERE/'logloss.json').read_text())
        self.assertEqual(certify(data),(HERE/'LogPrices.lean').read_text())
        data['book1'][1]['stream'] += 1
        with self.assertRaises(ValueError):
            certify(data)
