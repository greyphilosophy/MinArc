from itertools import combinations
import subprocess
import tempfile
from pathlib import Path
import unittest

import numpy as np
from . import audit
from .partitions import fit, score, STEPS


class Discovery(unittest.TestCase):
    def test_exhaustive(self):
        rng = np.random.default_rng(157)
        for n in range(1,7):
            scores = rng.integers(-20,21,(n,len(STEPS)),dtype=np.int64)
            scores[:,0] = 0
            for k,(value,path) in enumerate(fit(scores,n),1):
                def cost(bounds):
                    return sum(max(scores[a:b].sum(axis=0))
                               for a,b in zip(bounds,bounds[1:]))
                exact = max(cost((0,*cuts,n)) for cuts in combinations(range(1,n),k-1))
                self.assertEqual((value,score(scores,path),len(path)),(exact,exact,k))
                self.assertEqual(path[-1][0],n)

    def test_opposite_residuals(self):
        scores = np.zeros((2,len(STEPS)),dtype=np.int64)
        scores[:,:3] = [[0,10,-10],[0,-10,10]]
        pooled,split = fit(scores,2)
        self.assertEqual(pooled,(0,[(2,0)]))
        self.assertEqual(split,(20,[(1,-1),(2,1)]))
        scores[1,1] = 2**60
        with self.assertRaises(ValueError):
            list(fit(scores,2))

    def test_coder_range_and_history(self):
        source = """
#include "context.h"
#include <cassert>
int main() {
    Context ctx{};
    unsigned last=0;
    for (unsigned p=0;p<32768;++p) {
        for (int s=-128;s<=128;++s) {
            unsigned q=Context::adjust(p,s,false);
            unsigned f=Context::adjust(p,s,true);
            assert(q<32768 && f<32768);
            assert(f==Context::adjust(p,p>=16384?-s:s,false));
            if (!s) assert(q==p);
        }
        for (int bit=0;bit<8;++bit) {
            for (int k=0;k<24;++k) assert(ctx.key(k,p,p%12,bit)<256);
            assert(ctx.key(12,p,p%12,bit)==last);
            ctx.update(p,(p>>(7-bit))&1);
        }
        last=p&255;
    }
}
"""
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'test'
            subprocess.run(['g++','-O2','-I',audit.HERE,'-x','c++','-','-o',exe],
                           input=source,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_receipts(self):
        self.assertEqual(audit.verify()['total'],569579)
        for key in ('main','packed','fixed','total'):
            data = audit.read(audit.HERE/'results.json')
            data['rows'][1][key] -= 1
            with self.assertRaises(ValueError):
                audit.validate(data,audit.read(audit.HERE/'replay.json'),
                               audit.read(audit.HERE.parent/'vocabulary/native.json'))
