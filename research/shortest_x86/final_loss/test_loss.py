import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from . import run
from .models import HERE,generate
from ..suffix.screen import HERE as SUFFIX


class TestFinalLoss(unittest.TestCase):
    def test_prices(self):
        self.assertEqual(run.audit()['total'],569445)
        data=json.loads((HERE/'results.json').read_text())
        for change in ['stream','images']:
            bad=dict(data['shared'])
            bad[change]=bad[change][1:]
            with self.assertRaises(ValueError):
                run.validate(bad)
        data['cross']['images'][1]['packed']+=1
        with self.assertRaises(ValueError):
            run.validate(data['cross'])

    def test_residual(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'check.cpp').write_text(r"""
#include <cassert>
#include "residual.h"
int main(){
    Residual r{};
    for(unsigned n: {73u,76u,79u,137u,140u,143u}){
        for(int sign: {-1,1}){
            for(auto &b:r.bias)b=sign*(32768LL<<(n%16));
            for(unsigned p=0;p<32768;++p){
                unsigned q=r.forecast(p,n);
                assert(q<32768 && (sign<0?q<=p:q>=p));
                assert(r.idx<256);
                r.update(sign>0);
                assert(r.bias[r.idx]==sign*(32768LL<<(n%16)));
            }
        }
    }
}
""")
            subprocess.run(['g++','-include','initializer_list','-I',HERE,'-O2','-fsanitize=undefined',
                            '-fno-sanitize-recover=all','check.cpp','-o','test'],cwd=d,check=True)
            subprocess.run([d/'test'],check=True)

    def test_generated(self):
        # The correction follows the final forecast and leaves upstream
        # learning untouched, including when switching between groups.
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            prelude=(SUFFIX/'probe.cpp').read_text().split('int main(')[0]
            for mask,policy in run.selected('cross')[1:]:
                src,trie=generate('cross',mask,policy)
                (d/'adaptive_expert.h').write_text(src)
                (d/'backoff.h').write_text(trie)
                (d/'test.cpp').write_text(prelude+f'#define MASK {mask}\n#define POLICY {policy}\n'+r"""
int main(){
    Expert e{};
    Expert::Residual ref[2]{};
    for(int j=0;j<128;j++){
        fnu=(j%2)*10;
        unsigned short f[16]={};
        for(auto &v:f)v=2048;
        f[0]=4096; f[6]=fnu*256; f[7]=1;
        for(int i=0;i<8;i++){
            auto actual=e.forecast(f);
            unsigned raw=unsigned(e.finalP*32768);
            if(raw>32767)raw=32767;
            bool enabled=(fnu==0 || MASK==3);
            auto &r=ref[fnu>=10];
            assert(actual==(enabled?r.forecast(raw,POLICY):raw));
            unsigned y=(unsigned(j)>>i)&1;
            if(enabled)r.update(y);
            e.learn(y);
            f[7]=2*f[7]+y;
        }
    }
}
""")
                subprocess.run(['g++','-O2','test.cpp','-o','test'],cwd=d,check=True)
                subprocess.run([d/'test'],check=True)
