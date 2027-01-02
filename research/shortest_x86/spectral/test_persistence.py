import json
import unittest
from .persistence import HERE, audit, survival


class PersistenceTests(unittest.TestCase):
    def test_reversals_and_silence(self):
        import numpy as np
        x=np.zeros((16,2,2),dtype=np.int64)
        x[:,0,0]=[100,-100]*8
        x[5]=0
        y=survival(x.cumsum(axis=0).astype('<u4'),1)
        self.assertEqual(y['1']['starts'],14)
        self.assertEqual(y['1']['matches'],13)
        self.assertEqual(y['1']['aligned'],0)
        self.assertEqual(y['2']['aligned'],12)

    def test_constant_removed(self):
        import numpy as np
        from .spectrum import WAVE
        signal=np.full(64*16,31,dtype=np.int64)
        cols=np.array([[WAVE[(t*16//256+j)%16] for j in (0,4)]
                       for t in range(len(signal))])
        prefix=(signal[:,None]*cols).reshape(16,64,1,2).sum(axis=1).cumsum(axis=0).astype('<u4')
        self.assertEqual(survival(prefix,1)['1']['matches'],15)
        self.assertEqual(survival(prefix,1,(signal,[16]))['1']['starts'],0)

    def test_receipts(self):
        data=json.loads((HERE/'persistence.json').read_text())
        audit(data)
        data['pic']['policies']['energy']['stream']+=1
        with self.assertRaises(ValueError):
            audit(data)

    def test_native_reversal(self):
        import subprocess
        import tempfile
        # Accumulate a rotating sequence, crossing the unsigned wrap boundary
        # and the ring boundary. Every prediction precedes its target.
        source=r"""
#include <cstdio>
#include "local.h"
#include "inversion.h"
int main(){
    reversal::History h;
    unsigned a=~0u-8,b=0;
    int x,y;
    for(unsigned t=0;scanf("%d%d",&x,&y)==2;t++){
        spectral::prefix[t%16][0]=a;
        spectral::prefix[t%16][1]=b;
        h.boundary(t,1,1);
        printf("%u ",h.reverse);
        a+=x;b+=y;
    }
    for(auto& row:h.outcomes)
        for(unsigned n:row) printf("%u ",n);
}
"""
        frames=[(9,1),(-8,0),(3,2),(0,0),(2,-4),(1,3)]*8
        def sign(i):
            a,b=frames[i-2]
            c,d=frames[i-1]
            v=a*c+b*d
            return (v>0)-(v<0)
        expected=[int(i>=2 and sign(i)<0) for i in range(len(frames))]
        counts=[[0]*3 for _ in range(3)]
        for i in range(3,len(frames)):
            counts[{1:0,-1:1,0:2}[sign(i-1)]][sign(i)+1]+=1
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['g++','-I',HERE,'-x','c++','-','-o','check'],input=source,
                           text=True,cwd=d,check=True)
            raw=subprocess.check_output(['./check'],input=''.join(f'{x} {y}\n' for x,y in frames),
                                        text=True,cwd=d)
        self.assertEqual(list(map(int,raw.split())),expected+sum(counts,[]))
