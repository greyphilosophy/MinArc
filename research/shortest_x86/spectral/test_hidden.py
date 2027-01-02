import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from .hidden import HERE, descriptor, discover
from .hidden_audit import certify
from .spectrum import WAVE
from .test_spectral import trunc


class HiddenTests(unittest.TestCase):
    def test_peaks(self):
        # Three known integer frequencies and an incomplete last period.
        import math
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'cold'
            with path.open('wb') as f:
                for t in range(8195):
                    v=sum(a*math.cos(2*math.pi*k*t/4096)
                          for a,k in [(4000,97),(2000,511),(1000,1577)])
                    f.write(struct.pack('<HBB',round(16000+v),0,0))
            self.assertEqual(discover(path,32768)['bins'],[97,511,1577])

    def test_native(self):
        source=r"""
#include <cstdio>
#include "hidden.h"
int main(){
    unsigned char spec[7];
    if(fread(spec,1,7,stdin)!=7)return 1;
    printf("%u\n",spectral::load(spec));
    int p,n,y;
    while(scanf("%d%d%d",&p,&n,&y)==3){
        printf("%d\n",spectral::forecast(p,n));
        spectral::learn(y);
    }
}
"""
        bins=[1918,460,1556]
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['g++','-O3','-I',HERE,'-x','c++','-','-o','probe'],
                           input=source,cwd=d,text=True,check=True)
            for n in (32768,65536):
                rows=[((t*991)%n,n,int(t%16<8)) for t in range(4103)]
                text=''.join('%d %d %d\n'%row for row in rows).encode()
                for mask in range(8):
                    spec=descriptor(bins,mask)
                    raw=subprocess.check_output(['./probe'],cwd=d,input=spec.ljust(7,b'\0')+text)
                    selected=[k for i,k in enumerate(bins) if mask>>i&1]
                    w=[0]*(2*len(selected))
                    expected=[1+len(w)]
                    for t,(p,_,y) in enumerate(rows):
                        bias=trunc((2*p-n)*4,n)
                        x=[max(0,WAVE[(t*k//256+j)%16]+bias)-max(0,bias)
                           for k in selected for j in (0,4)]
                        score=sum(a*b for a,b in zip(x,w))
                        q=p+trunc(trunc(score,128)*min(p,n-p),32768)
                        self.assertTrue(0<=q<n)
                        expected.append(q)
                        w=[max(-8192,min(8192,a-trunc(a,2048)+trunc((n*y-q)*b,4096)))
                           for a,b in zip(w,x)]
                    self.assertEqual(expected,list(map(int,raw.split())))

    def test_ledger(self):
        data=json.loads((HERE/'hidden.json').read_text())
        self.assertEqual(certify(data),(HERE/'HiddenPrices.lean').read_text())
        data['obj2']['rows'][5]['selector']-=1
        with self.assertRaises(ValueError):
            certify(data)
