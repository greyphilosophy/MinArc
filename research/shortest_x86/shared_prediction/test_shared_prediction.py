import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .audit import HERE, audit, minimum
from .model import variant, render


class SharedTests(unittest.TestCase):
    def test_control(self):
        self.assertEqual(variant(0), render('single'))
        for i in (-1, True, 48):
            with self.assertRaises(ValueError):
                variant(i)

    def test_cross(self):
        self.assertEqual(len({variant(i) for i in range(48)}), 48)
        for i in range(48):
            src, trie = variant(i)
            self.assertEqual('U id=endpoint;' in src, i % 3 != 0)
            self.assertEqual('candidates[VOCAB]' in src, i % 3 == 2)
            self.assertEqual('correction[8]' not in src, bool(i//3 & 1))
            self.assertEqual('sharedTree' in trie, bool(i//3 & 2))
            self.assertEqual('ageIndex' in src, bool(i//3 & 8))
            self.assertEqual('calibrate(p,z)' in src, bool(i//3 & 4))

    def test_evidence(self):
        self.assertEqual(audit()['total'], 569084)

    def test_invalid(self):
        rows = json.loads((HERE/'grid.json').read_text())
        with self.assertRaises(ValueError):
            minimum(rows[:-1])
        rows[0]['packed'] -= 1
        with self.assertRaises(ValueError):
            minimum(rows)

    def test_shared_state(self):
        # Include long words, prefix pairs, consecutive delimiters, binary
        # letters and repeated words. Compare each probability before learning.
        code = r"""
#include <cassert>
#include <cstdio>
#include <cmath>
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
static unsigned fnu,order;
#include "adaptive_expert.h"
int main(){
    Expert e{};
    unsigned short f[16]={};
    for(int pass=0;pass<4;pass++){
        for(unsigned char b : "a aa ab abracadabra  a..abcdefghijklmnopqrstuvwxyz \x81\x82 a "){
            unsigned node=1;
            for(int k=7;k>=0;--k){
                f[0]=4096;
                f[7]=node;
                printf("%u ",e.forecast(f));
                unsigned y=(b>>k)&1;
                e.learn(y);
                node=2*node+y;
            }
        }
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for index in (0, 31, 43, 47):
                src, trie = variant(index)
                (work/'adaptive_expert.h').write_text(src)
                (work/'backoff.h').write_text(trie)
                exe = work/'probe'
                subprocess.run(['g++', '-std=c++17', '-O2', '-ffp-contract=off',
                                '-I', work, '-x', 'c++', '-', '-o', exe],
                               input=code, text=True, check=True)
                output = subprocess.check_output([exe])
                if index == 0:
                    reference = output
                else:
                    self.assertEqual(output, reference)
