import json
import unittest
from itertools import combinations, product
from pathlib import Path
from . import trust as tr


class Tests(unittest.TestCase):
    def setUp(self):
        self.report=json.loads(Path(__file__).with_name('trust-book1.json').read_text())
        self.rows=self.report['rows']

    def test_minimum(self):
        selected=self.report['selected']
        self.assertIn(selected,self.report['verified'])
        self.assertEqual(selected,min(range(len(self.rows)),key=lambda i:tr.price(self.rows[i])))
        tr.ph.d.lean(tr.proof(self.rows,self.report['rounds']))

    def test_geometry(self):
        # Independent expansion of all admissible unseen lattice points.
        for t in self.report['rounds']:
            c=t['center']
            h={1:(1,1,1,1),2:tr.STEP,3:(4,2,4,2)}[t['radius']]
            f={x:tr.price(self.rows[i]) for x,i in zip(tr.STENCIL,t['stencil'])}
            z=f[(0,)*4]
            def axis(i,s):
                return tuple(s if j==i else 0 for j in range(4))
            g=[f[axis(i,1)]-f[axis(i,-1)] for i in range(4)]
            d=[f[axis(i,1)]+f[axis(i,-1)]-2*z for i in range(4)]
            pairs=list(combinations(range(4),2))
            m=[sum(x[i]*x[j]*v for x,v in f.items()) for i,j in pairs]
            self.assertEqual([z]+g+d+m,t['coeff'])
            seen={tuple(row['plan']) for row in self.rows[:t['first']]}
            scores=[]
            for v in product(*(range(-a,a+1) for a in h)):
                p=tuple(a+b for a,b in zip(c,v))
                if p in seen:
                    continue
                x=[4*a//b for a,b in zip(v,h)]
                q=64*z+sum(8*a*b+2*e*b*b for a,b,e in zip(g,x,d))
                q+=sum(a*x[i]*x[j] for a,(i,j) in zip(m,pairs))
                scores.append([q,*p])
            self.assertEqual(sorted(scores)[:4],t['trials'])
            for j,trial in enumerate(t['trials']):
                self.assertEqual(self.rows[t['first']+j]['plan'],trial[1:])
