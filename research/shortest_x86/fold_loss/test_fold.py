from pathlib import Path
import subprocess
import tempfile
import unittest
from . import run
from .models import PLANS,generate
from ..suffix.screen import HERE as SUFFIX


class FoldTests(unittest.TestCase):
    def test_receipts(self):
        data=run.read(run.HERE/'results.json')
        rows=run.validate(data)
        self.assertEqual(run.audit()['total'],min(x['total'] for x in rows))
        for key in ('main','packed','total','forecast','source'):
            x=rows[0]
            saved=x[key]
            x[key]=0
            with self.assertRaises(ValueError):
                run.validate(data)
            x[key]=saved
        data['batches'][1]['rows'].pop()
        with self.assertRaises(ValueError):
            run.validate(data)

    def test_fold(self):
        self.assertEqual(len({generate(n)[0] for n in PLANS}),12)
        with self.assertRaises(ValueError):
            generate('bad')
        for n in ('final','quantized','slow','fast','intercept'):
            src,_=generate(n)
            self.assertNotIn('prob=x/',src)
            self.assertIn('(float(y)-finalP)',src)

    def test_direct(self):
        prelude=(SUFFIX/'probe.cpp').read_text().split('int main(')[0]
        reference=run.HERE.parent/'final_loss'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for name,k in [('exact16',79),('exact256',140),('final',0),('bin-final',0)]:
                src,trie=generate(name)
                (d/'adaptive_expert.h').write_text(src)
                (d/'backoff.h').write_text(trie)
                (d/'test.cpp').write_text(prelude+f'#define POLICY_ID {k}\n'+r"""
#include "residual.h"
int main(){
    Expert e{};
    Residual reference{};
    for(int i=0;i<600;i++){
        fnu=(i%3==0)?11:0;
        unsigned short f[16]={};
        for(auto &v:f)v=2048;
        f[0]=2*((i*79)%4096); f[6]=fnu*256; f[7]=1;
        for(int j=7;j>=0;--j){
            auto p=e.forecast(f);
            unsigned v=unsigned(e.finalP*32768);
            if(v>32767)v=32767;
            bool on=POLICY_ID && fnu<10;
            assert(p==(on?reference.forecast(v,POLICY_ID):v));
            unsigned y=(i>>j)&1;
            if(on)reference.update(y);
            e.learn(y);
            f[7]=2*f[7]+y;
        }
    }
}
""")
                subprocess.run(['g++','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                                '-I',reference,'test.cpp','-o','test'],cwd=d,check=True)
                subprocess.run([d/'test'],check=True)
