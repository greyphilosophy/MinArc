import json
import subprocess
import tempfile
import unittest
from .local import HERE, descriptor
from .local_audit import certify
from .spectrum import WAVE
from .test_spectral import trunc


def fresh(rows, bins, policy, n):
    # Rebuild each quadrature directly from raw past residuals.
    bins=list(dict.fromkeys([*bins,16,32,64,128,256,512,768,1024])) if policy else []
    columns=[[WAVE[(t*k//256+q)%16] for t in range(len(rows))]
             for k in bins for q in (0,4)]
    errors=[n*y-p for p,y in rows]
    weights=[0]*len(columns)
    for t,(p,y) in enumerate(rows):
        if t%64==0:
            active=0
            for i,width in enumerate((64,256,1024)):
                if t<width or not (policy>>i&1):
                    continue
                z=[sum(a*b for a,b in zip(col[t-width:t],errors[t-width:t]))
                   for col in columns]
                powers=[a*a+b*b for a,b in zip(z[::2],z[1::2])]
                if max(powers):
                    active|=1<<powers.index(max(powers))
        bias=trunc(4*(2*p-n),n)
        indices=[j for j in range(len(columns)) if active>>(j//2)&1]
        hidden={j:max(0,columns[j][t]+bias)-max(0,bias) for j in indices}
        score=sum(weights[j]*hidden[j] for j in indices)
        q=p+trunc(trunc(score,128)*min(p,n-p),32768)
        yield active,q
        for j in indices:
            w=weights[j]
            weights[j]=max(-8192,min(8192,w-trunc(w,2048)+trunc((n*y-q)*hidden[j],4096)))


class LocalTests(unittest.TestCase):
    def test_fresh_windows(self):
        source=r"""
#include <cstdio>
#include "local.h"
int main(){
    unsigned char spec[7];
    if(fread(spec,1,7,stdin)!=7) return 1;
    spectral::load(spec);
    int p,n,y;
    while(scanf("%d%d%d",&p,&n,&y)==3){
        int q=spectral::forecast(p,n);
        printf("%u %d\n",spectral::active,q);
        spectral::learn(y);
    }
}
"""
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['g++','-O3','-I',HERE,'-x','c++','-','-o','probe'],
                           input=source,cwd=d,text=True,check=True)
            for n,bins in [(32768,[768,1792,489]),(65536,[1966,387,947])]:
                rows=[(0,0)]*128+[((991*t)%n,int(t%(4 if t<1100 else 16)<2))
                                  for t in range(2137)]
                text=''.join(f'{p} {n} {y}\n' for p,y in rows).encode()
                for mask in range(8):
                    spec=descriptor(bins,mask).ljust(7,b'\0')
                    out=subprocess.check_output(['./probe'],input=spec+text,cwd=d)
                    native=[tuple(map(int,line.split())) for line in out.splitlines()]
                    self.assertEqual(list(fresh(rows,bins,mask,n)),native)

    def test_receipts(self):
        data=json.loads((HERE/'local.json').read_text())
        self.assertEqual(certify(data),(HERE/'LocalPrices.lean').read_text())
        data['pic']['rows'][3]['selector']=0
        with self.assertRaises(ValueError):
            certify(data)
