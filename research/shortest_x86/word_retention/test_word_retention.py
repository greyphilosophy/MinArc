"""Exercise decoder-side transitions without a Calgary payload."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from ..suffix.screen import HERE as SUFFIX
from .models import generate


class WordRetentionTests(unittest.TestCase):
    def test_joint(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            src,trie = generate('joint')
            (path/'adaptive_expert.h').write_text(src)
            (path/'backoff.h').write_text(trie)
            prelude = (SUFFIX/'probe.cpp').read_text().split('int main(')[0]
            (path/'test.cpp').write_text(prelude+r"""
Expert e{};
int main(){
    e.length=1;
    e.spelling[0]='a';
    e.hashWord=97;
    e.probWord[0]=.5f;
    e.novelty=.25f;
    e.complete(0); // path cost one bit
    assert(e.countWords==0 && e.offers[32]==1);
    e.novelty=.5f/65536;
    e.complete(0); // repeat and six bits of estimated benefit
    assert(e.repeats[32]==1 && e.countWords==1 && e.vocab[1].uses==1);
    e.complete(1);
    assert(e.vocab[1].uses==2 && e.countWords==1);
    // A full table with an expensive, frequently used first resident.
    e.countWords=4096;
    e.slot=0;
    e.vocab[1].uses=20;
    e.vocab[2049].uses=1;
    e.hashWord=e.spelling[0]='b';
    e.novelty=0; // saturated path cost
    e.complete(0);
    assert(e.vocab[2049].stamp==e.wordClock && e.vocab[1].uses==20);
    // At a low-demand boundary retire just one row, preserving live IDs.
    e.wordClock=4095;
    e.hashWord=e.spelling[0]='c';
    e.demand=2399;
    e.complete(0);
    assert(e.target==2048 && e.countWords==4095 && !e.demand);
    e.wordClock=8191;
    e.hashWord=e.spelling[0]='d';
    e.demand=5401;
    e.complete(0);
    assert(e.target==8192 && e.countWords==4096);
    assert(e.vocab[4096].uses==1 && e.vocab[4096].stamp==8192);
    e.length=25;
    e.complete(0);
    assert(e.countWords==4096 && !e.vocab[0].uses);
}
""")
            subprocess.run(['g++','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                            'test.cpp','-o','test'],cwd=path,check=True)
            subprocess.run([path/'test'],cwd=path,check=True)

    def test_paired_forecast(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            src,trie=generate('posterior')
            (path/'adaptive_expert.h').write_text(src.replace('#define VOCAB 4096','#define VOCAB 2'))
            (path/'backoff.h').write_text(trie)
            prelude=(SUFFIX/'probe.cpp').read_text().split('int main(')[0]
            (path/'test.cpp').write_text(prelude+r"""
Expert e{};
void word(char c){
    e.observeWord(c);
    e.observeWord(' ');
}
int main(){
    word('a');
    word('b');
    assert(e.vocab[1].text[0]=='a' && e.vocab[2].text[0]=='b');
    e.probWord[1]=.8f;
    e.probWord[2]=.1f;
    word('c');
    // Cursor points to a, but the lower probability b must be replaced.
    assert(e.vocab[1].text[0]=='a' && e.vocab[2].text[0]=='c');
    word('a');
    assert(e.slot==3 && e.vocab[1].uses==2);
    e.probWord[1]=e.probWord[2]=.25f;
    word('d');
    assert(e.vocab[1].text[0]=='a' && e.vocab[2].text[0]=='d');
    assert(e.vocab[2].uses==1 && !e.vocab[0].uses);
}
""")
            subprocess.run(['g++','-O2','-fsanitize=undefined','-fno-sanitize-recover=all',
                            'test.cpp','-o','test'],cwd=path,check=True)
            subprocess.run([path/'test'],cwd=path,check=True)

    def test_evidence(self):
        from . import audit
        rows = audit.candidates()
        self.assertEqual(len(rows),32)
        self.assertEqual(audit.verify()['total'],min(x['total'] for x in rows))
        self.assertGreater(min(audit.ledger().values()),0)
        bins = audit.read('loss')['rows']['cross4096']
        bins[0][2]+=1
        with self.assertRaises(ValueError):
            audit.check_bins(bins,rows[0])
        with self.assertRaises(ValueError):
            audit.suffix.price(dict(rows[-1],total=rows[-1]['total']-1))
