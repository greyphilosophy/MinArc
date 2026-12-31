import json
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import recursive as r


class Expanded(unittest.TestCase):
    def receipt(self):
        return json.loads((r.HERE / 'recursive.json').read_text())

    def test_order(self):
        paths = list(r.paths())
        self.assertEqual(len(set(paths)), 21)
        for i, p in enumerate(paths):
            k = 0 if not p else p[0] - 1 if len(p) == 1 else 5 + 4 * (p[0] - 2) + p[1] - 2
            self.assertEqual(k, i)

    def test_untrusted_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                r.unpack(Path(__file__), Path(tmp))

    def test_streams(self):
        rng = random.Random(17)
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            r.compiler(w)
            # Exercise both extremes, count rescaling and generated contexts.
            samples = [0, 8191] * 5000 + [rng.randrange(8192) for _ in range(32000)]
            trace = struct.pack('<%dH' % len(samples), *samples)
            (w / 'bits').write_bytes(trace)
            packets = [r.stream(w, m, bytes(5702), len(samples))[0] for m in range(1, 8)]
            self.assertEqual(len(set(packets)), 7)
            (w / 'bits').write_bytes(trace[:-1])
            with self.assertRaises(ValueError):
                r.stream(w, 7, bytes(5702), len(samples))

    def test_bootstrap(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / 'packet.S').write_text(
                '.section .stream,"a"\n.global packet,packet_end\npacket:\n.incbin "payload"\npacket_end:\n'
            )
            # Tiny test program includes an ignored trailer, like the true ELF.
            r.s.backend().tool(
                w,
                'gcc',
                '-static',
                '-nostdlib',
                '-x',
                'c',
                '-o',
                'test',
                '-',
                data=b'void _start(void){asm volatile("syscall"::"a"(60L),"D"(42L));}',
            )
            payload = bytes(range(256))
            b = (w / 'test').read_bytes() + payload
            for depth in (2, 5):
                b, cost = r.wrap(w, b, len(payload), depth)
                self.assertTrue(b.endswith(payload))
                self.assertEqual(len(b), cost['compressed'] + cost['bootstrap'] + len(payload))
                self.assertEqual(subprocess.run([w / 'wrapped'], cwd=w, env={}).returncode, 42)

    def test_tamper(self):
        report = self.receipt()
        report['groups'][1]['rows'].pop()
        with self.assertRaises(ValueError):
            r.proof_input(report)
        report = self.receipt()
        report['groups'][4]['rows'][12]['index'] = 4
        with self.assertRaises(ValueError):
            r.proof_input(report)
        report = self.receipt()
        report['replay']['output_bytes'] -= 1
        with self.assertRaises(ValueError):
            r.proof_input(report)

    @unittest.skipUnless(shutil.which('lean'), 'requires Lean')
    def test_ledger(self):
        report = self.receipt()
        self.assertEqual(r.costs(report), report['cpu_seconds'])
        r.prove(report)
