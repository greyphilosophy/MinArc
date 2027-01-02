import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from .reuse import base, variant


class ReuseTests(unittest.TestCase):
    def test_prices(self):
        self.assertEqual(variant(0), base(43))
        for bad in (-1, True, 16):
            with self.assertRaises(ValueError):
                variant(bad)
        rows = json.loads(Path(__file__).with_name("reuse.json").read_text())
        self.assertEqual([r["index"] for r in rows], list(range(16)))
        for r in rows:
            self.assertEqual(r["main"], 492914)
            self.assertEqual(r["total"], r["main"] + r["packed"] + 61369)
        self.assertEqual(min((r["total"], r["index"]) for r in rows), (569073, 3))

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
            for index in (0, 1, 2, 3, 4, 8, 15):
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
