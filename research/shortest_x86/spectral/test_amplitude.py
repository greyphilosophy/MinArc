import json
import subprocess
import tempfile
import unittest
from .amplitude import HERE, descriptor
from .amplitude_audit import certify, check_histograms
from .test_local import fresh
from .test_spectral import trunc


def nearest(c,d):
    # Independent grid minimization using exact Python integers.
    q=min(32768,max(-32768,32768*c//d))
    return min((q,min(32768,q+1)),key=lambda a:((d*a-32768*c)**2,-abs(a)))


class AmplitudeTests(unittest.TestCase):
    def test_fit(self):
        src=r"""
#include "amplitude.h"
#include <cstdio>
int main(){
    long long c,d;
    while(scanf("%lld%lld",&c,&d)==2)
        printf("%d\n",spectral::fit(c,d));
}
"""
        rows=[(c,d) for d in (1,3,8,65536,16777216,2473968271360)
              for c in (-d-1,-d,-d+1,-12345,-1,0,1,12345,d-1,d,d+1)]
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['g++','-O3','-I',HERE,'-x','c++','-','-o','fit'],
                           cwd=tmp,input=src,text=True,check=True)
            out=subprocess.check_output(['./fit'],cwd=tmp,text=True,
                                        input=''.join(f'{c} {d}\n' for c,d in rows))
        self.assertEqual(list(map(int,out.split())),[nearest(c,d) for c,d in rows])

    def test_online(self):
        src=r"""
#include "amplitude.h"
#include <cstdio>
int main(){
    unsigned char spec[7];
    if(fread(spec,1,7,stdin)!=7)return 1;
    spectral::load(spec);
    int p,n,y;
    while(scanf("%d%d%d",&p,&n,&y)==3){
        int q=spectral::forecast(p,n);
        printf("%d %d\n",spectral::gain,q);
        spectral::learn(y);
    }
}
"""
        bins=[768,1792,489]
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['g++','-O3','-I',HERE,'-x','c++','-','-o','online'],
                           cwd=tmp,input=src,text=True,check=True)
            for n in (32768,65536):
                rows=[((991*t)%n,int(t%(4 if t<900 else 16)<2)) for t in range(2100)]
                raw=''.join(f'{p} {n} {y}\n' for p,y in rows).encode()
                unscaled=list(fresh(rows,bins,7,n))
                for policy in range(1,8):
                    actual=subprocess.check_output(['./online'],cwd=tmp,
                                                   input=descriptor(bins,policy)+raw)
                    expected=[]
                    c=e=0
                    decay=1<<(4+2*policy)
                    for (p,y),(_,pred) in zip(rows,unscaled,strict=True):
                        d=pred-p
                        a=nearest(c,e+n*n//64)
                        q=p+trunc(a*d,32768)
                        self.assertTrue(0<=q<n)
                        expected.append((a,q))
                        c+=d*(n*y-p)-trunc(c,decay)
                        e+=d*d-e//decay
                    self.assertEqual([tuple(map(int,s.split())) for s in actual.splitlines()],expected)

    def test_costs(self):
        data=json.loads((HERE/'amplitude.json').read_text())
        check_histograms(data,json.loads((HERE/'gains.json').read_text()))
        self.assertEqual(certify(data),(HERE/'AmplitudePrices.lean').read_text())
        data['obj2']['rows'][4]['selector']=0
        with self.assertRaises(ValueError):
            certify(data)
