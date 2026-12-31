import unittest

from ..followers.models import generate as baseline
from . import audit
from .models import MENU, SINGLE, generate


class TestSil(unittest.TestCase):
    def test_render(self):
        self.assertEqual(generate('large'), baseline('large'))
        markers = ('affinity[64]', 'offset[256]', 'U column,width',
                   'Example missed', 'U guesses[3]')
        for name in MENU:
            src, trie = generate(name)
            self.assertEqual(trie, baseline('large')[1])
            for variant, marker in zip(SINGLE, markers, strict=True):
                self.assertEqual(src.count(marker), int(name in (variant, 'joint')))
        with self.assertRaises(ValueError):
            generate('other')

    def test_evidence(self):
        audit.verify()

    def test_unpaid_reader(self):
        a, b = audit.control.read('f')['rows']
        with self.assertRaises(ValueError):
            audit.check_pair('large', dict(a, packed=a['packed'] - 1), b)

    def test_joint_transitions(self):
        from pathlib import Path
        import subprocess
        import tempfile
        from ..suffix import screen

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            src, trie = generate('joint')
            (path/'adaptive_expert.h').write_text(src)
            (path/'backoff.h').write_text(trie)
            prelude = (screen.HERE/'probe.cpp').read_text().split('int main(')[0]
            (path/'test.cpp').write_text(prelude + r"""
Expert e{};
void feed(unsigned c){
    unsigned short f[16]={};
    for(auto &x:f)x=2048;
    f[0]=4096;
    f[6]=0;
    f[7]=1;
    for(int b=7;b>=0;--b){
        auto p=e.forecast(f);
        assert(p<32768 && e.bitNode==f[7]);
        unsigned y=(c>>b)&1;
        e.learn(y);
        f[7]=2*f[7]+y;
    }
}
int main(){
    feed('a');
    assert(e.offset[1][0]!=0 || e.offset[1][1]!=0);
    feed('b');
    assert(e.guesses[1]=='c');
    feed('c'); feed(10);
    assert(e.width==3 && e.column==0 && e.guesses[2]=='a');
    assert(e.countWords==1 && e.vocab[1].group==0);
    auto group=e.contextKey(0)&63;
    feed(32); feed('a'); feed('b'); feed('c'); feed(10);
    assert(e.indent==1 && e.width==4 && e.vocab[1].group==group);
    for(int i=0;i<3;i++)assert(e.errors[i]<=1024);
    e.bitNode=1;
    e.prediction=0;
    e.observe(1);
    assert(e.missed[1].valid && e.missed[1].label==1);
    e.observe(0);
    assert(!e.missed[1].valid);
}
""")
            subprocess.run(['g++', '-O2', '-ffp-contract=off', 'test.cpp', '-o', 'test'],
                           cwd=path, check=True)
            subprocess.run([path/'test'], cwd=path, check=True)
