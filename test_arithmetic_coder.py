"""Differential test checking core/codec.h against proofs/ArithmeticCoder.lean semantics."""
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUARTER = 1 << 30
HALF = 1 << 31
THREE_Q = 3 * QUARTER
W32 = 1 << 32
MASK = W32 - 1


def lean_encode_bits(seq):
    lo, hi, pending = 0, MASK, 0
    emitted = []

    def emit(b, p):
        emitted.append(b)
        emitted.extend([b ^ 1] * p)

    for p, bit in seq:
        if p == 0:
            assert bit == 0
            continue
        if p == QUARTER:
            assert bit == 1
            continue
        m = lo + ((hi - lo + 1) * (QUARTER - p)) // QUARTER
        assert lo < m <= hi
        if bit:
            lo = m
        else:
            hi = m - 1
        while True:
            if hi < HALF:
                emit(0, pending)
                pending = 0
                lo *= 2
                hi = hi * 2 + 1
            elif HALF <= lo:
                emit(1, pending)
                pending = 0
                lo = (lo - HALF) * 2
                hi = (hi - HALF) * 2 + 1
            elif QUARTER <= lo and hi < THREE_Q:
                pending += 1
                lo = (lo - QUARTER) * 2
                hi = (hi - QUARTER) * 2 + 1
            else:
                break
    emit(1 if QUARTER <= lo else 0, pending + 1)
    emitted.extend([0] * 32)
    r = len(emitted) % 8
    if r:
        emitted.extend([0] * (8 - r))
    out = bytearray(len(emitted) // 8)
    for i, b in enumerate(emitted):
        if b:
            out[i // 8] |= 1 << (7 - (i % 8))
    return bytes(out)


CPP_HARNESS = r"""
#include "codec.h"
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    U n;
    if (!(cin >> n)) return 2;
    vector<pair<U, U>> seq(n);
    for (U i = 0; i < n; i++) cin >> seq[i].first >> seq[i].second;

    AC enc;
    for (auto [p, b] : seq) enc.code<false>(p, b);
    enc.finish();

    AC dec;
    dec.b.v = enc.b.v;
    dec.x = dec.b.get(32);
    for (U i = 0; i < n; i++) {
        U got = dec.code<true>(seq[i].first);
        if (got != seq[i].second) return 3;
    }
    dec.check_end();

    for (B byte : enc.b.v) cout << int(byte) << '\n';
    return 0;
}
"""


class ArithmeticCoderBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        cls.bin = Path(cls._td.name) / "ac_harness"
        src = Path(cls._td.name) / "ac_harness.cpp"
        src.write_text(CPP_HARNESS)
        subprocess.check_call(
            ["g++", "-std=c++17", "-O2", "-I" + str(ROOT / "core"), str(src), "-o", str(cls.bin)]
        )

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def check_case(self, seq):
        expected = lean_encode_bits(seq)
        lines = [f"{len(seq)}"] + [f"{p} {b}" for p, b in seq]
        out = subprocess.check_output([str(self.bin)], input=("\n".join(lines) + "\n").encode())
        actual = bytes(int(x) for x in out.decode().split())
        self.assertEqual(actual, expected)

    def test_empty_and_bypass(self):
        self.check_case([])
        self.check_case([(0, 0), (QUARTER, 1), (0, 0), (QUARTER, 1)])

    def test_extreme_and_e3_underflow(self):
        # Induces long E3 pending streaks around 0x40000000 / 0x80000000.
        self.check_case([(1, 1), (1, 0), (QUARTER - 1, 1), (QUARTER - 1, 0)] * 20)
        self.check_case([(QUARTER // 2, 0)] + [(QUARTER // 2, 1)] * 80)
        self.check_case([(QUARTER // 2, 1)] + [(QUARTER // 2, 0)] * 80)
        # Alternate slightly off-center probabilities to force multi-symbol pending runs.
        self.check_case([(QUARTER // 2 + 1, i & 1) for i in range(120)])

    def test_random_sequences(self):
        rng = random.Random(20270101)
        for _ in range(5):
            seq = []
            for _ in range(512):
                kind = rng.randrange(12)
                if kind == 0:
                    seq.append((0, 0))
                elif kind == 1:
                    seq.append((QUARTER, 1))
                elif kind == 2:
                    seq.append((1, rng.randrange(2)))
                elif kind == 3:
                    seq.append((QUARTER - 1, rng.randrange(2)))
                else:
                    seq.append((rng.randint(1, QUARTER - 1), rng.randrange(2)))
            self.check_case(seq)


if __name__ == "__main__":
    unittest.main()
