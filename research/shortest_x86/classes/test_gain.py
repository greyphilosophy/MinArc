import json
import random
import tempfile
import unittest
from pathlib import Path
from shutil import copytree

import gain_search as g


class Gain(unittest.TestCase):
    def test_inverse_and_interaction(self):
        # Independent dense cofactor inverse versus Schur/Woodbury.
        rng=random.Random(71)
        for _ in range(64):
            m,j,k=[rng.uniform(-2,2) for _ in range(3)]
            u,v,e=[rng.uniform(-1,1) for _ in range(3)]
            a,d,f=3.,4.,5.
            h=[a,u,v,u,d,e,v,e,f]
            mass,bank,interaction=g.block((m,j,k),h,0)
            det=a*(d*f-e*e)-u*(u*f-v*e)+v*(u*e-d*v)
            num=(m*m*(d*f-e*e)+j*j*(a*f-v*v)+k*k*(a*d-u*u)
                 +2*m*j*(v*e-u*f)+2*m*k*(u*e-v*d)+2*j*k*(u*v-a*e))
            self.assertAlmostEqual(mass+bank+interaction,num/det)
        with self.assertRaises(ValueError):
            g.block([1]*3,[0]*9,0)

    def test_parity(self):
        for x in range(256):
            z=[1-2*((x>>i)&1) for i in range(8)]
            a=8-2*x.bit_count()
            self.assertEqual(sum(z),a)
            self.assertEqual(sum(z[i]*z[j] for i in range(8) for j in range(i)),(a*a-8)//2)

    def test_order_is_not_a_bound(self):
        rows=g.br.inputs()
        data=json.loads((g.HERE/'branch_results.json').read_text())
        leaves=data['exhaustive']['leaves']
        rng=random.Random(193)
        for _ in range(40):
            scores=[rng.randrange(-100,100) for _ in leaves]
            result=g.evaluate(rows,leaves,scores)
            self.assertEqual(result['winner'],41)
            for _,i,n,lb,w in result['cuts']:
                self.assertLessEqual((leaves[w][0],w),(lb,i))
                self.assertGreaterEqual(min(c[0] for c in leaves[i:i+n]),lb)

    def test_frozen(self):
        self.assertEqual(g.audit(g.EVIDENCE)['minimum'],571259)
        with tempfile.TemporaryDirectory() as name:
            d=Path(name)/'copy'
            copytree(g.EVIDENCE,d)
            for filename,key in [('gain','variants'),('verified','output'),('proof','logs')]:
                p=d/(filename+'.json')
                old=p.read_bytes()
                bad=json.loads(old)
                bad[key]=[]
                p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    g.audit(d)
                p.write_bytes(old)
