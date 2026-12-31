"""Exercise the same neural code included in the freestanding decoder."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from ..suffix import screen
from .models import generate


class FollowersTests(unittest.TestCase):
    def test_joint(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            src, trie = generate('joint')
            (path/'adaptive_expert.h').write_text(src)
            (path/'backoff.h').write_text(trie)
            prelude = (screen.HERE/'probe.cpp').read_text().split('int main(')[0]
            (path/'test.cpp').write_text(prelude + r"""
Expert e{};
void feed(unsigned byte){
    unsigned short f[16]={};
    for(auto &x:f)x=2048;
    f[0]=4096;
    f[6]=0;
    f[7]=1;
    unsigned time=e.position;
    for(int b=7;b>=0;--b){
        auto p=e.forecast(f);
        assert(e.position==time && p<32768);
        assert(e.bitNode==e.ppm.prefix);
        unsigned y=(byte>>b)&1;
        e.learn(y);
        f[7]=2*f[7]+y;
    }
    assert(e.position==time+1);
}
int main(){
    feed('a');
    assert(!e.countWords && e.length==1);
    feed('b');
    assert(e.recent['a'][0].next=='b' && e.recent['a'][0].time==2);
    assert(!e.countWords);
    feed(' ');
    assert(e.countWords==1 && e.vocab[1].length==2);
    feed('a');
    e.ppm.forecast();
    e.narrow();
    assert(e.matches(e.vocab[1]) && e.wordMass[256+'b']>=e.probWord[1]);
    e.retrieve();
    assert(e.recallMass[256+'b']>=1);
    feed('b');
    feed(' ');
    assert(e.wordClock==2 && e.countWords==1 && e.vocab[1].bias>0);
    for(int j=0;j<26;j++)feed('c');
    assert(!e.matches(e.vocab[1]));
    feed(' ');
    assert(e.countWords==1 && !e.length);
    for(int k=0;k<VOCAB+8;k++){
        feed('a'+k/26);
        feed('a'+k%26);
        feed(' ');
    }
    assert(e.countWords==VOCAB && !e.vocab[0].length);
    assert(e.cursor[' ']>NEIGHBORS);
    for(auto &p:e.recent[' '])assert(p.time && p.time<=e.position);
    assert(e.key(2)<131328 && e.contextKey(2)<8192);
}
""")
            subprocess.run(['g++','-O2','-ffp-contract=off','-fsanitize=undefined',
                            '-fno-sanitize-recover=all','test.cpp','-o','test'],
                           cwd=path,check=True)
            subprocess.run([path/'test'],cwd=path,check=True)

    def test_prices(self):
        from . import audit
        rows = audit.candidates()
        self.assertEqual(len(rows), 20)
        self.assertEqual(audit.verify()['total'], min(x['total'] for x in rows))
        self.assertGreater(min(audit.ledger().values()), 0)
        for field in ('geo','packed','main','total'):
            with self.assertRaises(ValueError):
                audit.prior.price(dict(rows[-1],**{field:rows[-1][field]+1}))
        with self.assertRaises(ValueError):
            audit.prior.verify_native(rows[0],audit.read('joint-native'))

    def test_conditional(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            src, trie = generate('conditional')
            (path/'adaptive_expert.h').write_text(src)
            (path/'backoff.h').write_text(trie)
            prelude = (screen.HERE/'probe.cpp').read_text().split('int main(')[0]
            (path/'test.cpp').write_text(prelude + r"""
int main(){
    Expert e{};
    e.ppm.forecast();
    e.countWords=e.wordClock=e.vocab[1].length=e.vocab[1].stamp=1;
    e.vocab[1].text[0]='x';
    e.narrow();
    float sum=0,expected=0;
    for(unsigned i=0;i<256;i++)if(e.letter(i)){
        sum+=e.wordMass[256+i];
        expected+=e.ppm.mass[256+i];
    }
    assert(std::fabs(sum-expected)<1.e-5f);
    assert(std::fabs(e.wordMass[1]-1)<1.e-5f);
    assert(e.wordMass[256+'x']>e.ppm.mass[256+'x']);
    assert(e.wordMass[256+' ']==e.ppm.mass[256+' ']);
}
""")
            subprocess.run(['g++','-O2','test.cpp','-o','test'],cwd=path,check=True)
            subprocess.run([path/'test'],cwd=path,check=True)
