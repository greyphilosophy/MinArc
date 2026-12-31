import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from benford import HERE, MODES, screen


class BenfordTests(unittest.TestCase):
    def test_tree_and_blend(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d)/'test'
            subprocess.run(['gcc','-Wall','-Werror','-O2','-I',HERE,'-x','c','-','-o',exe],
                           check=True,input=b"""
#include <stdint.h>
#include <assert.h>
typedef unsigned U;
#define BENFORD 0
#define BF_XOR 1
#define BF_LEARN 1
#include "benford.h"
int main(void){
    for (U b=2;b<=256;b++) for (U i=1;i<256;i++){
        U p=bf_prior(b,i);
        assert(p && p<4096);
    }
    for (U j=0;j<150000;j++){
        U y=j&1;
        U p=bf_predict(y?1:4095,1,7,255);
        assert(p>0 && p<4096);
        bf_update(1,7,255,y,p);
    }
}
""")
            subprocess.run([exe],check=True)

    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            f = out/'trace'
            f.write_bytes(b'\x00\x08'*16)
            modes = [(0,1,1),(10,0,0)]
            self.assertNotEqual(*(screen(b'ab',f,out,m)['trace'] for m in modes))
            for bad in (b'',b'\x00'*32,b'\x00\x08'*17):
                f.write_bytes(bad)
                with self.assertRaises(subprocess.CalledProcessError):
                    screen(b'ab',f,out,modes[0])

    def test_receipts(self):
        report = json.loads((HERE/'benford.json').read_text())
        scores = report['scores']
        self.assertCountEqual([tuple(s['mode']) for s in scores],MODES)
        rows = report['rows']
        self.assertEqual(len(rows),3)
        for fixed,row in zip((True,False),rows[1:]):
            best = min((s for s in scores if bool(s['mode'][0])==fixed),key=lambda s:s['bits'])
            self.assertEqual(best['mode'],row['mode'])
            self.assertEqual(best['trace'],row['costs']['trace_sha'])
        for row in rows:
            self.assertEqual(row['output'],report['target'])
            self.assertEqual(row['bytes'],row['packet']+row['overhead'])
        self.assertEqual(min(rows,key=lambda r:r['bytes'])['sha'],report['winner'])
        neural = json.loads((HERE/'benford_neural.json').read_text())
        from benford_certificate import certificate
        self.assertEqual(certificate(report,neural),(HERE/"BenfordPrices.lean").read_text())
        self.assertEqual([r['mode'] for r in neural],[None,rows[1]['mode'],rows[2]['mode']])
        for r in neural:
            self.assertEqual([x['columns'] for x in r['images']],[False,True])
            for x in r['images']:
                self.assertEqual(x['total'],r['main']+x['geo']+x['packed']+849+18253)

    def test_native_xor_mixture(self):
        from overlap import trial
        from test_sequence import fork
        data = b'abc'+fork()+bytes(range(256))
        with tempfile.TemporaryDirectory() as d:
            row = trial(data,Path(d),(0,1,1))
            self.assertEqual(row['mode'],(0,1,1))

    def test_rank_mixture(self):
        from benford_ranks import screen, cost
        import math
        for b in [(2,), (10,), (3,16)]:
            self.assertAlmostEqual(sum(2**-cost({n:1},256,b) for n in range(1,257)),1)
        for row in screen(b'one two one one').values():
            self.assertTrue(math.isfinite(row['bits']))
            self.assertLessEqual(row['best_fixed']-1e-8,row['ideal_mix64'])
            self.assertLessEqual(row['ideal_mix64'],row['best_fixed']+6)
