"""Algebra, closure, and evidence tests. No corpus or historical sources required."""
from copy import deepcopy
import json
from pathlib import Path
from random import Random
import shutil
import tempfile
import unittest

from . import runner,screen,outer,packing,certificate as cert
from ..search import write

class Math(unittest.TestCase):
    def test_complete_price_and_ties(self):
        for trial,expected in [(572715,1),(572716,0),(572717,0)]:
            old=dict(id=0,total=572716,main=497026)
            new=dict(id=1,total=trial,main=496983)
            self.assertEqual(cert.select([old,new])['id'],expected)
        with self.assertRaises(ValueError):
            cert.select([new])

    def test_hankel(self):
        rows=[[40 if i%8==j else 1 for j in range(8)] for i in range(64)]
        record=screen.train(rows)
        self.assertEqual(record['groups'],list(range(8))*8)
        with self.assertRaises(ValueError):
            screen.train([rows[0]]*64)

    def test_low_rank_and_train(self):
        rng=Random(42)
        for _ in range(128):
            a,b,c,d,p,q,r,s,g=[rng.randrange(-21,22) for _ in range(9)]
            self.assertEqual(a*(1+b)*c*(1+d),a*(1+d)*c*(1+b))
            left=a*(p*c+q*d)+b*(r*c+s*d)
            self.assertEqual(left,(a*p+b*r)*c+(a*q+b*s)*d)
            self.assertEqual(a*((p+g)*c+q*d)+b*(r*c+s*d),left+g*a*c)

    def test_amplitudes(self):
        for r in range(-5,6):
            for s in range(-5,6):
                for phase in (-1,1):
                    p=(1+r)**2+(phase+s)**2
                    n=(1-r)**2+(phase-s)**2
                    self.assertEqual(p-n,4*(r+phase*s))
                    self.assertEqual(p+n,2*(2+r*r+s*s))
                    self.assertGreater(min(4*p+1,4*n+1),0)

    def test_mask_ranges_and_coverage(self):
        settings=[2,3,1,3,3]
        plans=[screen.plan_for(i,settings) for i in range(32)]
        self.assertEqual(len(set(map(tuple,plans))),32)
        self.assertEqual(plans[-1],settings)
        for i in (-1,32):
            with self.assertRaises(ValueError):
                screen.plan_for(i,settings)
        rows=[dict(total=572690+j,edits=[[j,0x4141]]) for j in range(8)]
        edits=outer.finalists(rows)
        self.assertEqual(len(edits),4)
        self.assertLessEqual(max(map(len,edits)),3)

    def test_unchanged_range(self):
        text=packing.loader()
        self.assertIn('sub eax,232',text)
        self.assertNotIn('cmp eax,59392',text)
        self.assertIn('mov edx,TAIL_BYTES',text)
        self.assertIn('add esi,eax',text)

class Evidence(unittest.TestCase):
    def test_receipts(self):
        w=runner.validate()
        rows,best=cert.audit(cert.EVIDENCE)
        self.assertEqual(w,best)
        self.assertEqual(len({r['sha'] for r in rows}),193)
        self.assertLessEqual(w['total'],572220)
        self.assertEqual(rows[192]['total'],572220)
        self.assertEqual(rows[164]['total'],572205)
        self.assertEqual(rows[64]['total'],572615)
        self.assertEqual(rows[100]['total'],572599)
        self.assertEqual(rows[4]['main'],497009)
        self.assertEqual(rows[1]['main'],496983)
        self.assertEqual(rows[4]['total'],572709)
        verified=screen.read(cert.EVIDENCE/'verified.json')
        self.assertEqual(verified['winner'],w['sha'])

    def test_hankel_and_walsh_address_bounds(self):
        fit=screen.read(cert.EVIDENCE/'fit.json')
        self.assertEqual(sum(map(sum,fit['hankel']['rows'])),screen.P-8)
        self.assertEqual(len(set(fit['hankel']['groups'])),8)
        for h in range(64):
            for p in (0,255):
                i=24064+fit['hankel']['groups'][h]*256+p
                self.assertTrue(24064<=i<26112)
        masks=[r['mask'] for r in fit['peaks']]
        for j in range(20):
            term=sum((((1<<j)&m).bit_count()%2)<<k for k,m in enumerate(masks))
            self.assertLess(26112+term*256+255,28160)
        for key in ('groups','mask'):
            bad=deepcopy(fit)
            if key=='mask':
                bad['peaks'][0][key]=screen.P
            else:
                bad['hankel'][key][0]=8
            with self.assertRaises(ValueError):
                screen.specialize(bad,[1]*5)

    def test_reject(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/'receipts'
            shutil.copytree(cert.EVIDENCE,d)
            for filename,keypath,value in [
                ('fit',['hankel','groups',0],9),('fit',['peaks',0,'mask'],0),
                ('pilots',['selected',0],0),('streams',['rows',4,'readback'],False),
                ('builds',['rows',5,'packed'],3),('cross',['rows',1,'id'],32),
                ('cross',['rows',0,'inner'],'01'*32),('outer',['chosen','total'],0),
                ('routed',['rows',0,'digits'],100),('handoffs',['rows',1,'sha'],'00'*32),
                ('line_streams',['rows',1,'readback'],False),('lines',['rows',4,'digits'],2),
                ('line_handoffs',['rows',0,'id'],129),
                ('verified',['output'],'00'*32),('search',['selected'],193),
                ('proof',['sources'],{}),('proof',['inputs'],{}),
                ('outer',['peaks',0,'energy'],0),('builds',['rows',4,'sha'],'01'*32)]:
                p=d/(filename+'.json')
                raw=p.read_bytes()
                doc=json.loads(raw)
                part=doc
                for k in keypath[:-1]:
                    part=part[k]
                part[keypath[-1]]=value
                write(p,doc)
                with self.subTest(filename=filename,key=keypath), self.assertRaises(ValueError):
                    runner.validate(d)
                p.write_bytes(raw)
