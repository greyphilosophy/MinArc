from pathlib import Path
import subprocess
import tempfile
import unittest

from ..suffix import screen
from ..vocabulary.models import generate as original
from .models import MENU, generate
from . import audit


class ClassAgeTests(unittest.TestCase):
    def test_control(self):
        self.assertEqual(generate('cross4096'), original('cross4096'))
        with self.assertRaises(ValueError):
            generate('missing')

    def test_ledger(self):
        audit.verify()
        a, b = audit.read('cross4096')['rows']
        with self.assertRaises(ValueError):
            audit.check_pair('cross4096', dict(a, total=a['total']-1), b)

    def test_transitions(self):
        prelude = (screen.HERE/'probe.cpp').read_text().split('int main(')[0]
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in MENU[1:]:
                src, trie = generate(name)
                (d/'adaptive_expert.h').write_text(src)
                (d/'backoff.h').write_text(trie)
                key = 'e.previousWord' if name == 'exact' else '(e.contextKey(0)&63)'
                (d/'test.cpp').write_text(prelude + '\n#define KEY ' + key +
                    '\n#define SHARED ' + str(int(name != 'affinity')) + r"""
Expert e{};
int main(){
    assert(e.ageOf(0)==0);
    e.previousWord=123;
    unsigned before=KEY;
    e.scoreWords();
    e.observeWord('b');
    assert(e.countWords==0);
    e.observeWord(32);
    auto &w=e.vocab[1];
    assert(w.group==before && w.uses==1);
    e.previousWord=123;
    assert(e.ageOf(1)==33+1024*SHARED);
    e.previousWord=456;
    auto prior=KEY;
    assert(before!=prior && e.ageOf(1)==33);
    e.scoreWords(); e.observeWord('b'); e.observeWord(32);
    assert(w.group==prior && w.uses==2);
    e.previousWord=456;
    assert(e.ageOf(1)==34+1024*SHARED);
    e.slot=VOCAB;
    e.scoreWords(); e.observeWord('c'); e.observeWord(32);
    assert(w.text[0]=='c' && w.uses==1 && w.group==prior);
}
""")
                subprocess.run(['g++', '-O2', '-ffp-contract=off', 'test.cpp', '-o', 'test'],
                               cwd=d, check=True)
                subprocess.run([d/'test'], cwd=d, check=True)
