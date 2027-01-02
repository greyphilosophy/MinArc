"""Compare the generated C++ with an independent full-suffix recomputation."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from .champion_vocab import HERE, MENU, audit, check, render


def expected(raw, mode):
    width = 16 if mode.endswith('16') else 8
    table = {}
    novelty = 0
    for i, byte in enumerate(raw):
        tag = 0
        for b in raw[max(0, i-width):i]:
            tag = (257*tag+b) % 2**32
        index = ((tag*2654435761) % 2**32) >> 15
        resident, guess, level = table.get(index, (0, 0, 0))
        match = resident == tag and level > 0
        for bit in reversed(range(8)):
            if match and guess>>(bit+1) == byte>>(bit+1):
                yield level if guess>>bit & 1 else -level
            else:
                yield 0
        hit = match and guess == byte
        novelty = novelty - novelty//64 + (0 if hit else 64)
        penalty = 3 if mode.startswith('adaptive') and novelty > 3072 else 1
        if hit:
            table[index] = tag, guess, min(level+1, 7)
        elif level > penalty:
            table[index] = resident, guess, level-penalty
        else:
            table[index] = tag, byte, 1


class ChampionVocabularyTest(unittest.TestCase):
    def test_generated(self):
        raw = bytes(35) + bytes(range(256)) + (bytes(range(19))*12 + b'x')*3
        for mode in MENU[1:]:
            src, _ = render(mode)
            fields = src[src.index('static constexpr U WINDOW'):src.index('U fails=0')]
            bias = src[src.index('if(bitNode==1)'):src.index('active=correction[fails&7]')]
            update = src[src.index('U observed=c;'):src.index('++position;')]
            program = src.splitlines()[0]+"""
#include <cstdio>
struct Model {
    using U=unsigned;
    """+fields+"""
    void run(){
        U position=0;
        for(int c; (c=getchar())!=EOF; ){
            U bitNode=1;
            for(int i=7;i>=0;--i){
                float z=0;
                """+bias+"""
                printf("%d ",int(z*4));
                bitNode=bitNode*2+((c>>i)&1);
            }
            """+update+"""
            ++position;
        }
    }
};
int main(){ Model m{};m.run(); }
"""
            with tempfile.TemporaryDirectory() as tmp:
                exe = Path(tmp)/'test'
                subprocess.run(['g++', '-std=c++17', '-O2', '-x', 'c++', '-', '-o', exe],
                               input=program.encode(), check=True)
                values = subprocess.check_output([exe], input=raw)
                self.assertEqual(list(map(int, values.split())), list(expected(raw, mode)))

    def test_certificate(self):
        data = audit.read(HERE/'champion_vocab.json')
        self.assertEqual(check(data), (HERE/'ChampionVocabPrices.lean').read_text())
        data['adaptive8']['exact'] = False
        with self.assertRaises(ValueError):
            check(data)
