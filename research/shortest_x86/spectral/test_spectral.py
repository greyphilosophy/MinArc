import json
import subprocess
import tempfile
import unittest
from .audit import HERE, certify
from .spectrum import WAVE, project
from pathlib import Path
import struct


def trunc(a,b):
    return a//b if a>=0 else -((-a)//b)


class SpectralTests(unittest.TestCase):
    def test_predictor(self):
        source = r"""
#include <cstdio>
#include <cstdlib>
#include "modes.h"
int main(int argc,char** argv) {
    spectral::mask=atoi(argv[1]);
    int p,n,y;
    while(scanf("%d%d%d",&p,&n,&y)==3){
        printf("%d\n",spectral::forecast(p,n));
        spectral::learn(y);
    }
}
"""
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['g++','-O3','-I',HERE,'-x','c++','-','-o','probe'],
                           input=source,cwd=d,text=True,check=True)
            for n in (32768,65536):
                rows=[((t*991)%n,n,int(t%16<8)) for t in range(4096)]
                text=''.join('%d %d %d\n'%row for row in rows)
                for mask in range(8):
                    actual=subprocess.check_output(['./probe',str(mask)],cwd=d,input=text,text=True)
                    w=[0]*6
                    expected=[]
                    for t,(p,_,y) in enumerate(rows):
                        x=[WAVE[(16*t//period+shift)%16] if mask & (1<<j) else 0
                           for j,period in enumerate((4,8,16)) for shift in (0,4)]
                        score=sum(a*b for a,b in zip(x,w))
                        q=p+trunc(trunc(score,128)*min(p,n-p),32768)
                        expected.append(q)
                        self.assertTrue(0<=q<n)
                        w=[max(-8192,min(8192,a-trunc(a,2048)+trunc((n*y-q)*b,4096)))
                           for a,b in zip(w,x)]
                    self.assertEqual(list(map(int,actual.split())),expected)

    def test_prices(self):
        rows=json.loads((HERE/'results.json').read_text())
        self.assertEqual(certify(rows),(HERE/'SpectralPrices.lean').read_text())
        rows['obj2'][2]['selector']=0
        with self.assertRaises(ValueError):
            certify(rows)
        rows['obj2'].pop()
        with self.assertRaises(ValueError):
            certify(rows)

    def test_projection(self):
        # The residual is a pure period-eight wave plus a constant offset.
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'wave'
            path.write_bytes(b''.join(struct.pack('<HBB',100-WAVE[(2*i)%16],0,0)
                                      for i in range(35)))
            result=project(path,False)
            self.assertEqual(result['omitted_bits'],3)
            self.assertEqual([x['cosine'] for x in result['modes']],[0,1088,0])
            self.assertEqual([x['quadrature'] for x in result['modes']],[0,0,0])
