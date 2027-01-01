import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from . import filters, characters


def reference(h, fails):
    x, y = h%32 - 16, h//32%32 - 16
    u, v = 0, 0
    for _ in range(2):
        u, v = int(2*(u*u-v*v)/16) + x, int(4*u*v/16) + y
    near = int(u*u+v*v <= 1024)

    def strong(q, last, stride=1):
        score = sum(Fraction((1 if n%q == 1 else -1) * (1 if h & (1<<(stride*(n-1))) else -1), n)
                    for n in range(1,last+1) if n%q in (1,q-1))
        return int(abs(score)>1)

    a, b = strong(3,5), strong(4,7)
    return dict(direct=near, chi4=b, chi3=a, cross4=2*near+b, recent=h%2, xor3=a, xor4=b,
                single=0, **{k:0 for k in characters.BANK}, pair=h%4, triple=h%8, error=fails%2,
                **{f'lag{k}':strong(3,5,k) for k in (2,4,8,16)})


class FilterTests(unittest.TestCase):
    def test_reference(self):
        body = ['#include <cstdio>', 'int main(){int correction[8][1], *active;',
                'for(int i=0;i<8;i++) correction[i][0]=i;']
        names = [n for n in characters.NEW if n not in characters.RATES]
        for name in names:
            body.extend(['for(unsigned i=0;i<4096;++i){unsigned hist=(i&1023)|((i>>10)<<16);unsigned fails=i>>11;',
                         characters.snippet(name),
                         'printf("%d\\n",int(*active));}'])
        body.append('}')
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'filter'
            subprocess.run(['g++','-x','c++','-','-o',exe], text=True,
                           input='\n'.join(body), check=True)
            values = subprocess.check_output([exe], text=True).splitlines()
        table = [reference(h | (upper << 16), upper//2) for upper in range(4) for h in range(1024)]
        expected = (str(row[n]) for n in names for row in table)
        for i, (got, want) in enumerate(zip(values, expected, strict=True)):
            self.assertEqual(got, want, i)

    def test_shared(self):
        for name, k in characters.RATES.items():
            src, _ = characters.render(name)
            self.assertIn('hidden[16],active[16],', src)
            self.assertNotIn('active=correction', src)
            self.assertIn(f'(y-finalP)*({k}.f/1024)', src)

    def test_evidence(self):
        self.assertEqual(len(filters.candidates(filters.grid())), 108)
        filters.verify()
        cells = filters.grid()
        for row in cells['xor3']['forecast']['rows']:
            row['forecast'] = '11'*32
        with self.assertRaises(ValueError):
            filters.candidates(cells)
