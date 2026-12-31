"""Run the actual generated policy on controlled occupied slots."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from .models import PLANS, render
from ..sharing.run import X

HARNESS = r"""
int main(){
    static Expert e{};
    // Distinct live slots, no insertion before the vocabulary fills.
    e.countWords=4096;
    e.wordClock=100;
    for(unsigned j=1;j<=4096;j++){
        auto &w=e.vocab[j];
        w.length=2; w.stamp=80; w.uses=1;
    }
    e.vocab[1].bias=3;
    e.vocab[2049].bias=-2;
    e.observeWord('a');
    assert(e.slot==0);
    e.observeWord(' ');
    assert(e.slot==1 && e.countWords==4096);
    assert(e.vocab[0].uses==0);
    int changed=e.vocab[1].length==1?1:e.vocab[2049].length==1?2049:0;
    assert(changed==EXPECTED);
    if(changed){
        auto &w=e.vocab[changed];
        assert(w.stamp==101 && w.uses==1 && w.text[0]=='a');
    }
    // No eligible victim when both scores exceed the cold prior.
    e.vocab[2].bias=4;
    e.vocab[2050].bias=3;
    e.observeWord('b'); e.observeWord(' ');
    assert(e.slot==2);
    assert(e.vocab[2].length==FIRST && e.vocab[2050].length==SECOND);
    // A hit trains the matched row without advancing the cursor.
    e.found=3;
    e.observeWord('x'); e.observeWord(' ');
    assert(e.slot==2 && e.vocab[3].uses==2);
    for(int i=0;i<25;i++)e.observeWord('z');
    e.found=0;
    e.observeWord(' ');
    assert(e.slot==2);
}
"""


class Policy(unittest.TestCase):
    def test_decisions(self):
        expected={'fifo':(1,1,2),'admit':(0,2,2),'evict':(2049,2,1),'joint':(2049,2,2)}
        self.assertEqual(set(PLANS),set(expected))
        prefix=(X/'suffix/probe.cpp').read_text().split('int main(')[0]
        with tempfile.TemporaryDirectory() as folder:
            w=Path(folder)
            (w/'test.cpp').write_text(prefix+HARNESS)
            for name,(pick,a,b) in expected.items():
                with self.subTest(plan=name):
                    src,trie=render(name)
                    (w/'adaptive_expert.h').write_text(src)
                    (w/'backoff.h').write_text(trie)
                    subprocess.run(['g++','-std=c++17',f'-DEXPECTED={pick}',f'-DFIRST={a}',
                                    f'-DSECOND={b}','test.cpp','-o','test'],cwd=w,check=True)
                    subprocess.run([w/'test'],cwd=w,check=True)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            render('silent-fallback')

class Evidence(unittest.TestCase):
    def test_domain(self):
        from .audit import read, validate
        data=read('ledger.json')
        self.assertEqual(len(validate(data)),8)
        for trial in (data[:-1], data[1:]+data[:1], data[:3]+data[:1]):
            with self.assertRaises(ValueError):
                validate(trial)

    def test_prices(self):
        from .audit import read, validate
        data=read('ledger.json')
        data[2]['rows'][0]['packed']+=1
        with self.assertRaises(ValueError):
            validate(data)

    def test_layout_pair(self):
        from .audit import read, validate
        data=read('ledger.json')
        data[1]['rows'][1]['columns']=True
        with self.assertRaises(ValueError):
            validate(data)
