import itertools
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from ..suffix.screen import HERE as SUFFIX
from .models import generate
from .profile import hits
from .distance import histogram, optimal


class VocabularyTests(unittest.TestCase):
    def test_lru(self):
        for w in itertools.product('abc', repeat=6):
            bins = histogram(w)
            misses = []
            for size in range(len(bins)):
                cache = []
                miss = 0
                for c in w:
                    if c in cache:
                        cache.remove(c)
                    else:
                        miss += 1
                    cache = ([c]+cache)[:size]
                misses.append(miss)
                self.assertEqual(sum(bins[:size+1]),len(w)-miss)
            for p,q in [(0,1),(1,2),(5,2)]:
                self.assertEqual(optimal(bins,p,q),
                                 min(range(len(bins)),key=lambda n:q*misses[n]+p*n))

    def test_hot(self):
        self.assertEqual(hits('aabca',2,False),1)
        self.assertEqual(hits('aabca',2,True),2)
        with TemporaryDirectory() as folder:
            path = Path(folder)
            src, trie = generate('hot4096')
            (path/'adaptive_expert.h').write_text(src.replace('#define VOCAB 4096','#define VOCAB 2'))
            (path/'backoff.h').write_text(trie)
            prelude = (SUFFIX/'probe.cpp').read_text().split('int main(')[0]
            (path/'test.cpp').write_text(prelude + r"""
int main(){
    Expert e{};
    const char *s="a a b c a ";
    for(;*s;++s){
        unsigned short f[16]={};
        for(auto &v:f)v=2048;
        f[0]=4096;
        f[6]=0;
        f[7]=1;
        for(int b=7;b>=0;b--){
            assert(e.forecast(f)<32768);
            unsigned y=(*s>>b)&1;
            e.learn(y);
            f[7]=2*f[7]+y;
        }
    }
    assert(e.countWords==2 && e.wordClock==5);
    assert(e.vocab[1].text[0]=='a' && e.vocab[1].credit==1);
    assert(e.vocab[2].text[0]=='c' && e.vocab[2].credit==0);
    assert(e.slot==4);
}
""")
            subprocess.run(['g++','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                            'test.cpp','-o','test'],cwd=path,check=True)
            subprocess.run([path/'test'],cwd=path,check=True)

    def test_replacement_and_position(self):
        for name in ('rank4096','promote4096','count4096','cross4096'):
            with self.subTest(name=name), TemporaryDirectory() as tmp:
                path = Path(tmp)
                src,trie = generate(name)
                (path/'adaptive_expert.h').write_text(src.replace('#define VOCAB 4096','#define VOCAB 4'))
                (path/'backoff.h').write_text(trie)
                prelude = (SUFFIX/'probe.cpp').read_text().split('int main(')[0]
                (path/'test.cpp').write_text(prelude + f'#define MOVE {int(name in ("rank4096","promote4096"))}\n' + r"""
int main(){
    Expert e{};
    const char *s="a b b c d e ";
    for(;*s;++s){
        unsigned short f[16]={};
        for(auto &v:f)v=2048;
        f[0]=4096;
        f[6]=0;
        f[7]=1;
        for(int b=7;b>=0;b--){
            assert(e.forecast(f)<32768);
            unsigned y=(*s>>b)&1;
            e.learn(y);
            f[7]=2*f[7]+y;
        }
    }
    assert(e.countWords==4 && e.wordClock==6);
    auto &w=e.vocab[MOVE?1:2];
    assert(w.text[0]=='b' && w.uses==2 && w.stamp==3);
    assert(e.vocab[MOVE?3:1].text[0]=='e');
    assert(!e.vocab[0].length);
}
""")
                subprocess.run(['g++','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                                'test.cpp','-o','test'],cwd=path,check=True)
                subprocess.run([path/'test'],cwd=path,check=True)

    def test_audit(self):
        from . import audit
        rows = audit.candidates()
        self.assertEqual(len(rows),42)
        self.assertEqual(audit.verify()['total'],min(x['total'] for x in rows))
        self.assertGreater(min(audit.ledger().values()),0)
        with self.assertRaises(ValueError):
            audit.suffix.price(dict(rows[-1],total=rows[-1]['total']-1))
        bad = audit.read('distance')
        bad['boundary']['95'][0] = bad['possible']
        with self.assertRaises(ValueError):
            audit.diagnostic(audit.read('profile'),bad)
