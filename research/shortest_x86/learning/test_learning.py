from pathlib import Path
import subprocess
import tempfile
import unittest
from .models import MENU, generate
from ..suffix.screen import HERE


class LearningTests(unittest.TestCase):
    def test_menu(self):
        self.assertEqual(len(set(generate(n)[0] for n in MENU)),10)
        with self.assertRaises(ValueError):
            generate('unknown')

    def test_joint(self):
        # Force early eviction, re-entry, dimension growth and an overlong spelling.
        src,trie=generate('joint')
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'adaptive_expert.h').write_text(src.replace('#define VOCAB 4096','#define VOCAB 2'))
            (d/'backoff.h').write_text(trie)
            prelude=(HERE/'probe.cpp').read_text().split('int main(')[0]
            (d/'test.cpp').write_text(prelude+r"""
int main(){
    Expert e{};
    for(const char *s="a a a b c a abcdefghijklmnopqrstuvwxyz ";*s;++s){
        unsigned short f[16]={};
        for(auto &v:f)v=2048;
        f[0]=4096; f[6]=0; f[7]=1;
        for(int b=7;b>=0;b--){
            assert(e.forecast(f)<32768 && std::isfinite(e.finalP));
            unsigned y=(*s>>b)&1;
            e.learn(y);
            f[7]=2*f[7]+y;
        }
        if(e.wordClock==3)assert(e.dims(1)==32);
    }
    assert(e.wordClock==7 && e.slot==4 && e.countWords==2);
    assert(e.saved['a'].tag=='a' && e.vocab[2].tag=='a');
    assert(e.dims(2)==8 && e.recent<=240 && e.misses==15);
}
""")
            subprocess.run(['g++','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                            'test.cpp','-o','test'],cwd=d,check=True)
            subprocess.run([d/'test'],cwd=d,check=True)

    def test_evidence(self):
        from . import runner
        evidence=runner.read(runner.HERE/'results.json')
        rows=evidence['rows']
        self.assertEqual(runner.verify()['offers'],20)
        for bad in (rows[:-1],rows+[rows[0]], [dict(rows[0],total=1)]+rows[1:]):
            with self.assertRaises(ValueError):
                runner.validate(bad)
        self.assertEqual(runner.certificate(rows),runner.certificate(rows[::-1]))
