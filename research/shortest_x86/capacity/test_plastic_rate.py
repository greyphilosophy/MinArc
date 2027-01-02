import json
from pathlib import Path
import unittest

from . import plastic_rate as pr


class Tests(unittest.TestCase):
    def test_restart(self):
        # Cross the phase boundary immediately to exercise both banks.
        import random
        data=random.Random(42).randbytes(8192)
        _,r=pr.dual.build_plan(data,'restart',(1,64,30),verify=True,rate64=1,differ=12,
                                guide=(8,1),phase=(64,3.75,1),banks=2,plastic=(1,256,0))
        self.assertGreater(sum(a[1] for a in r['activity']),0)
        self.assertEqual(r['activity'][47],[0]*4)
        self.assertTrue(all(0<=a[0]-a[1]<=1 for a in r['activity']))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            pr.build(b'abcd',[2,128,0,47])
        with self.assertRaises(ValueError):
            pr.dual.build_plan(b'abcd','bad',(1,32,30),verify=False,plastic=(1,256,0))

    def test_measured(self):
        report=json.loads(Path(__file__).with_name('plastic-rate-book1.json').read_text())
        self.assertEqual(report['input_sha256'],'9ffa47cd93bccd732f20e0c304203cfbc1b8a91bedac536e2d8f6051003d9951')
        rows=report['rows']
        self.assertEqual(rows[0]['sha256'],'40530268898a5d7c9d2476d5919bd96109aadc85771cc53e19f180dee47235c3')
        self.assertEqual(report['selected'],min(range(len(rows)),key=lambda i:rows[i]['total']))
        pr.d.lean(pr.proof(rows))
        with self.assertRaises(ValueError):
            pr.proof(rows[:-1])
        rows[1]['reader']-=1
        with self.assertRaises(ValueError):
            pr.proof(rows)

    def test_fractional(self):
        root=Path(__file__).parent
        base=json.loads((root/'plastic-rate-book1.json').read_text())
        extra=json.loads((root/'fractional-book1.json').read_text())
        self.assertEqual(base['input_sha256'],extra['input_sha256'])
        rows=base['rows']+extra['rows']
        self.assertEqual(extra['selected'],min(range(len(rows)),key=lambda i:rows[i]['total']))
        for r in extra['rows']:
            self.assertGreater(sum(x[3] for x in r['fractional_activity']),0)
        pr.d.lean(pr.proof(rows,True))
        rows[-1]['fractional_activity'][47][0]=1
        with self.assertRaises(ValueError):
            pr.proof(rows,True)

    def test_fractional_reader(self):
        import random
        data=random.Random(19).randbytes(4096)
        _,r=pr.dual.build_plan(data,'fraction',(1,64,30),verify=True,rate64=1,differ=12,
                                guide=(8,1),phase=(64,3.75,1),banks=2,plastic=(3,256,2))
        self.assertGreater(sum(a[3] for a in r['fractional_activity']),0)
        self.assertEqual(r['fractional_activity'][47],[0]*4)
        with self.assertRaises(ValueError):
            pr.build(data,[3,256,4,47])

    def test_quadratic_controller(self):
        import subprocess
        import tempfile
        src=r"""
#include <cassert>
using U=unsigned;
constexpr int MODE=1,K=64,BANKS=2,W=30,RATE64=1,OMIT_SLOT=47,available=72;
#define TRAIN 4
#define PERIOD 256
#define FLOOR_RATE 2
float logistic(float x){return x;}
#include "plastic_rate.h"
int main(){
    auto &s=rates[0];
    auto check=[&](float l,float m,float r,float expected){
        s.score[0]=l; s.score[1]=m; s.score[2]=r;
        float old=s.rate;
        for(int i=1;i<PERIOD;i++)s.finish();
        assert(s.rate==old);
        s.finish();
        assert(s.rate==expected && !s.visits);
        for(float v:s.score)assert(v==0);
    };
    check(1,1,1,1);
    check(0,2,0,.5f);
    check(2,1,0,1.5f);
    check(0,3,8,.5f);
    check(8,3,0,1.5f);
    check(4,1,0,1.5f);
    check(3,0,1,1.125f);
    check(1,0,3,.875f);
}
"""
        with tempfile.TemporaryDirectory() as t:
            exe=Path(t)/'rates'
            subprocess.run(['g++','-std=c++17','-I',str(Path(__file__).parent),
                            '-x','c++','-','-o',exe],input=src,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_quadratic_grid(self):
        root=Path(__file__).parent
        result=json.loads((root/'quadratic-book1.json').read_text())
        rows=[]
        for name in ('plastic-rate-book1.json','fractional-book1.json'):
            base=json.loads((root/name).read_text())
            self.assertEqual(result['input_sha256'],base['input_sha256'])
            rows.extend(base['rows'])
        rows.extend(result['rows'])
        self.assertEqual(len(rows),17)
        self.assertEqual(result['selected'],min(range(len(rows)),key=lambda i:rows[i]['total']))
        pr.d.lean(pr.proof(rows,quadratic=True))
        with self.assertRaises(ValueError):
            pr.proof(rows[:-1],quadratic=True)
        rows[-1]['comparison']['blocks']+=1
        with self.assertRaises(ValueError):
            pr.proof(rows,quadratic=True)

    def test_moving_pairs(self):
        import subprocess
        import tempfile
        src=r"""
#include <cassert>
using U=unsigned;
constexpr int MODE=1,K=64,BANKS=2,W=30,RATE64=1,OMIT_SLOT=47,available=72;
#define TRAIN 7
#define PERIOD 256
#define FLOOR_RATE 1
#define ENCODE
float logistic(float x){return x;}
#include "plastic_rate.h"
int main(){
    auto &s=rates[0];
    s.rate=1;
    s.center=16;
    s.radius=4;
    auto block=[&](int l,int m,int r){
        s.score[0]=l/16.f; s.score[1]=m/16.f; s.score[2]=r/16.f;
        for(int i=0;i<PERIOD;i++)s.finish();
    };
    // Same two pairs as the Lean witnesses.
    block(16,9,4);
    assert(s.rate==1.25f && s.feedback && !s.allowance);
    assert(s.multiplier(0)==.75f && s.multiplier(2)==1.25f);
    block(4,9,16);
    assert(s.center==20 && s.radius==8 && s.allowance==9 && !s.feedback);
    assert(s.blocks==1 && s.normalGap==1 && s.gap==1);
    block(16,9,4);
    block(116,109,104);
    assert(s.center==20 && s.radius==8 && s.allowance==8);
    block(64,0,64);
    block(64,0,64);
    assert(s.radius==4 && s.allowance==7 && s.paused==1);
    assert(rates[1].blocks==0);
}
"""
        with tempfile.TemporaryDirectory() as t:
            exe=Path(t)/'pairs'
            subprocess.run(['g++','-std=c++17','-I',str(Path(__file__).parent),
                            '-x','c++','-','-o',exe],input=src,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_moving_grid(self):
        root=Path(__file__).parent
        result=json.loads((root/'moving-book1.json').read_text())
        rows=[]
        for name in ('plastic-rate-book1.json','fractional-book1.json','quadratic-book1.json'):
            base=json.loads((root/name).read_text())
            self.assertEqual(result['input_sha256'],base['input_sha256'])
            rows.extend(base['rows'])
        rows.extend(result['rows'])
        self.assertEqual(len(rows),23)
        self.assertEqual(result['selected'],min(range(len(rows)),key=lambda i:rows[i]['total']))
        pr.d.lean(pr.proof(rows,moving=True))
        with self.assertRaises(ValueError):
            pr.proof(rows[:-1],moving=True)
        rows[-1]['comparison']['misses']=-1
        with self.assertRaises(ValueError):
            pr.proof(rows,moving=True)
