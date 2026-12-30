"""Cross-check causal calibration independently of the OCM1 round trip."""
from collections import defaultdict
from pathlib import Path
import random
import struct
import subprocess
import tempfile
import unittest

from research.discovery.feedback import entropy

SOURCE = r"""
#include <algorithm>
#include <cstdint>
#include <cstdio>
using namespace std;
using U=uint32_t;
using W=uint64_t;
#include "feedback.h"
struct Check {
    template<bool decode> U code(U p,U bit) {
        U word=(p>>14)*2+bit;
        fwrite(&word,4,1,stdout);
        return bit;
    }
};
int main() {
    Calibration c[7]{};
    Check coder;
    U word;
    while (fread(&word,4,1,stdin)==1) {
#define TEST(i) if(c[i-1].step<i,false>(coder,word>>1,word&1)!=(word&1))return 2
        TEST(1); TEST(2); TEST(3); TEST(4); TEST(5); TEST(6); TEST(7);
    }
}
"""


def reference(seq):
    masks = [0, 129, 0, 3, 129, 257, 65793]
    counts = defaultdict(lambda: (0, 0, 0))
    history = 0
    for i, (q, bit) in enumerate(seq):
        high = int(q > 32768)
        p, error = min(q, 65536-q), bit ^ high
        for mode, mask in enumerate(masks, 1):
            key = (mode, high if mode < 3 else 0, max(0, p.bit_length()-1),
                   i % 8, (history & mask).bit_count() % 2)
            expected, observed, n = counts[key]
            raw = p*(1048576+observed)//(1048576+expected)
            adjusted = max(1, p//2, min(raw, 65535, 2*p+1))
            yield 2*adjusted+error
            row = expected+p, observed+65536*error, n+1
            counts[key] = tuple(v//2 for v in row) if n == 4095 else row
        history = (history*2+error) % (1 << 32)


class TestFeedback(unittest.TestCase):
    def test_probabilities(self):
        rng = random.Random(868)
        seq = [(32768, 0)]*40000 + [(0, 0), (65536, 1), (32768, 1)]
        seq += [(rng.randrange(1, 65536), rng.randrange(2)) for _ in range(8192)]
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'test'
            subprocess.run(['g++', '-std=c++17', '-O2', '-I', Path(__file__).parent,
                            '-x', 'c++', '-', '-o', exe], input=SOURCE.encode(), check=True)
            inp = b''.join(struct.pack('<I', q*2+b) for q, b in seq)
            actual = subprocess.check_output([exe], input=inp)
            expected = b''.join(struct.pack('<I', w) for w in reference(seq))
            self.assertEqual(actual, expected)

    def test_entropy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'trace'
            path.write_bytes(struct.pack('<4I', 3, 2, 7, 7))
            self.assertEqual(entropy(path), 0.25)
