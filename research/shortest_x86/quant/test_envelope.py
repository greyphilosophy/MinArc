import itertools
import math
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

from .envelope import (FIXED, HERE, SCALE, bands, ceil_bytes, jobs, rank_intervals,
                       remaining, rows, tail_cuts)
from .fixed_reader import HEADER, encode


class TestEnvelope(unittest.TestCase):
    def test_extreme_cells(self):
        for xs in ([], [1, 2], [3, 2, 1], [-1]):
            with self.assertRaises(ValueError):
                bands(xs)
        with self.assertRaises(ValueError):
            list(rows([], 10))
        with self.assertRaises(ValueError):
            list(rows(["1 1 5 1 4"], 10))
        self.assertTrue(bands([100*SCALE])[1])

    def test_all_assignments(self):
        rng = random.Random(1701)
        for n in [1, 2, 4, 8]:
            for _ in range(12):
                cells = [rng.randrange(13*SCALE) for _ in range(n)]
                gains = sorted(cells, reverse=True)
                base = sum(gains) + rng.randrange(5*SCALE)
                proof, _ = bands(gains)
                budget = rng.randrange(1, base+1)
                cuts = tail_cuts(gains, base, budget)
                intervals = list(rank_intervals(gains, base, budget))
                for subset in itertools.product([0, 1], repeat=n):
                    k = sum(subset)
                    if not k:
                        continue
                    payload = base - sum(i*g for i, g in zip(subset, cells))
                    rank = (math.comb(n, k)*15**k-1).bit_length()
                    exact = ceil_bytes(payload) + (rank+7)//8
                    for lo, hi, d, t, e in proof + cuts:
                        if lo <= k <= hi:
                            self.assertEqual(e, sum(max(0, x-t) for x in cells))
                            self.assertGreaterEqual(payload+k*t+e, base)
                            self.assertGreaterEqual(4*rank, k*(15+4*d))
                    if any(a <= k <= b for a,b,*_ in proof):
                        self.assertGreaterEqual(exact, ceil_bytes(base))
                    if exact * 8 * SCALE < budget:
                        self.assertTrue(any(a<=k<=b for a,b in remaining(n, cuts)))
                        self.assertTrue(any(a<=k<=b for a,b in intervals))

    def test_decreasing_count(self):
        n = 4096
        self.assertEqual(list(rank_intervals([0]*n, 0, 100000*SCALE)), [[1,n]])

    def test_budget_reuse(self):
        row = dict(width=8, grid=1, base=8*SCALE, best=0,
                   unresolved=[], budget=8*SCALE+1, rank_intervals=[])
        self.assertFalse(list(jobs([row], FIXED+1)))
        self.assertEqual(list(jobs([row], FIXED+6))[-1]["supports"], [[1,8]])
        self.assertFalse(list(jobs([row], FIXED+6, 6)))

    def test_table(self):
        for n in [1, 16, 131072]:
            weights = [i%16-8 for i in range(n)]
            for dense in (True, False):
                packet = encode(weights, 16, dense, 123)
                size, count, shift, grid = HEADER.unpack_from(packet)
                self.assertEqual((size, 1<<shift, grid), (123, n, 16))
                data = packet[HEADER.size:]
                if dense:
                    self.assertEqual(count, 0xffffffff)
                    out = [((data[i//2] >> (4*(i%2))) & 15)-8 for i in range(n)]
                else:
                    self.assertEqual(len(data), count*3)
                    out = [0]*n
                    for i in range(0,len(data),3):
                        x = int.from_bytes(data[i:i+3], "little")
                        out[x>>4] = (x&15)-8
                self.assertEqual(out, weights)

    def test_log_rounding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"fork.h").write_text("""
int field(const unsigned char*,unsigned){return -1;}
int entry(const unsigned char*,unsigned){return -1;}
""")
            (root/"test.cpp").write_text("""
#define main unused_main
#include "envelope.cpp"
#undef main
int main(){ for(unsigned i=1;i<65536;i+=2) printf("%u\\n",cost(i)); }
""")
            subprocess.run(["g++", "-std=c++17", "-O2", "-iquote", root,
                            "-iquote", HERE, "test.cpp", "-o", "test"], cwd=root, check=True)
            values = subprocess.check_output([root/"test"]).splitlines()
            self.assertEqual(len(values), 32768)
            for i, x in enumerate(values):
                # Independent arbitrary precision replay of the lower-log witness.
                denom = 16384*(2*i+1)+1
                v = 30 - (denom-1).bit_length()
                m = (1<<90)//(denom<<v)
                for _ in range(24):
                    squared = m*m
                    bit = int(squared >= 1<<121)
                    v = 2*v + bit
                    m = squared >> (60+bit)
                self.assertGreaterEqual(m, 1<<60)
                self.assertEqual(int(x), v)

    def test_saved_evidence(self):
        import json
        from .evidence import validate
        report = json.loads((HERE / "suffix-envelope.json").read_text())
        self.assertIn("auditedMinimum", validate(report))
        report["rows"][0]["proof"][0][0] = 2
        with self.assertRaises(ValueError):
            validate(report)

    def test_larger_rank_counts(self):
        rng = random.Random(611)
        for n in [32, 128, 512]:
            gains = sorted((rng.randrange(10*SCALE) for _ in range(n)), reverse=True)
            base = sum(gains)
            for size in range(0, n+1, 8):
                budget = size*8*SCALE+1
                allowed = list(rank_intervals(gains, base, budget))
                payload = base
                for k,g in enumerate(gains, 1):
                    payload -= g
                    rank = (math.comb(n,k)*15**k-1).bit_length()
                    if ceil_bytes(payload)+(rank+7)//8 <= size:
                        self.assertTrue(any(lo<=k<=hi for lo,hi in allowed))

    def test_rank_survivor(self):
        import json
        from .evidence import validate
        report = json.loads((HERE / "followers-envelope.json").read_text())
        self.assertIn("auditedMinimum", validate(report))
        self.assertEqual(len(report["single"]["trials"]), 1)
        report["single"]["trials"][0][-1] -= 1
        with self.assertRaises(ValueError):
            validate(report)
