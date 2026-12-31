import json
from pathlib import Path
import shutil
import tempfile
import unittest

import composition as c


class Composition(unittest.TestCase):
    def receipt(self):
        return json.loads((c.HERE / 'composition.json').read_text())

    def test_schedule(self):
        rows = c.schedule()
        self.assertEqual(sum(abs(n) for n, _, _ in rows), 25600)
        self.assertEqual([n for n, _, _ in rows if n < 0], [-48] * 23 + [-28, -48])
        self.assertEqual({k for n, k, _ in rows if n > 0}, {4, 6, 8, 12, 16, 20, 24, 28})

    def test_grid(self):
        # Check every signed cell, including both sides of all scale changes.
        source = '''
#include <cstdio>
#define SEGMENT 1
#define DIRECT 1
#define EMBED 1
#define ANS 1
#define ORDER 28
#define ENCODE_REGION
#include "composition.h"
int main(){
    using namespace geo;
    for(int v=1-limit;v<limit;v++){
        int x=expand(v);
        if(compact(x)!=v || physical(quantize(x))!=x)return 1;
        if(rank(word(quantize(x)))!=quantize(x))return 2;
        if(cut(v,135.5,1000)>=cut(v+1,135.5,1000))return 3;
    }
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / 'grid.cpp').write_text(source)
            tool = c.r.s.backend().tool
            tool(w, 'g++', '-O2', '-I', str(c.HERE), 'grid.cpp', '-o', 'grid')
            tool(w, './grid')

    def test_direct_and_placement(self):
        # Arbitrary headers, constant samples and one nonzero sample per run.
        raw = bytearray()
        for n, _, _ in c.schedule():
            if n < 0:
                raw.extend(bytes(range(-n * 4)))
            else:
                raw.extend(bytes.fromhex('3f400000') + bytes(4 * (n - 1)))
        with tempfile.TemporaryDirectory() as tmp:
            for i in (2, 5, 7):
                with self.subTest(route=i):
                    c.r.encode(Path(tmp), c.setting(i), bytes(raw))

    def test_multiscale(self):
        with tempfile.TemporaryDirectory() as tmp:
            c.r.encode(Path(tmp), 'multi', bytes(range(216)) * 2376)

    def test_placement_boundary(self):
        # A displacement-like byte sequence in the moved header is data.
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / 'packet.S').write_text(
                '.section .stream,"a"\n.global packet,packet_end\npacket:\n.incbin "payload"\npacket_end:\n'
            )
            blob = bytes(350) + b'\xe8\0\0\1\1' + bytes(44)
            _, result = c.r.rec.wrap(w, blob, 8, 3, c.r.normalize, mixed=True, extra=41)
            self.assertGreater(result['bootstrap'], 0)

    def test_missing_and_reordered(self):
        d = self.receipt()
        d['pairs'].pop()
        with self.assertRaises(ValueError):
            c.certificate(d)
        d = self.receipt()
        d['pairs'][0]['rows'].reverse()
        with self.assertRaises(ValueError):
            c.certificate(d)
        d = self.receipt()
        d['pairs'][1]['extra'] = 0
        with self.assertRaises(ValueError):
            c.certificate(d)

    def test_overhead(self):
        d = self.receipt()
        d['pairs'][0]['rows'][0]['bootstrap'] -= 1
        with self.assertRaisesRegex(ValueError, 'component price'):
            c.certificate(d)

    def test_output_and_timing(self):
        for key in ('sha256', 'total', 'output_sha256', 'output_bytes'):
            d = self.receipt()
            d['winner'][key] = 0
            with self.assertRaises(ValueError):
                c.validate(d)
        d = self.receipt()
        d['cpu_seconds']['total'] = 0
        with self.assertRaises(ValueError):
            c.validate(d)

    @unittest.skipUnless(shutil.which('lean'), 'requires Lean')
    def test_minimum(self):
        d = self.receipt()
        c.validate(d)
        c.prove(d)
