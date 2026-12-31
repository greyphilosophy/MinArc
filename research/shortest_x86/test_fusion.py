import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

import fusion as h


class Fusion(unittest.TestCase):
    def test_bypass(self):
        # Nontrivial prefix, then raw object mode and a resource-map copy.
        head = struct.pack('>4I', 256, 273, 17, 19)
        groups = [(0, b'It is a word. It is a word.'),
                  (4, b'#! /bin/sh\n'+b'#! \xf0\xbf 123\n'*241),
                  (10, bytes(range(256))), (11, b'\0'+head+bytes(257)+head+b'end')]
        buf = bytearray()
        for file, data in groups:
            for b in data:
                for i in reversed(range(8)):
                    buf.extend(struct.pack('<I', (file << 13) | 4096 | ((b >> i) & 1)))
        with tempfile.TemporaryDirectory() as directory:
            w = Path(directory)
            (w/'side.bin').write_bytes(bytes(4))
            src = (h.HERE/'fusion_codec.cpp').read_text().replace(
                'constexpr unsigned N=18022496;', f'constexpr unsigned N={len(buf)//4};')
            (w/'small.cpp').write_text(src)
            key = h.f.gradient_recipe(h.f.selected(h.f.receipt(9))['key'])
            subprocess.run(['g++', '-O3', '-ffp-contract=off', '-I', h.HERE,
                            *[f'-D{k}={v}' for k, v in zip(h.f.EXPERT_MACROS, key)],
                            '-DFUSION=31', 'small.cpp', '-o', 'encode'], cwd=w, check=True)
            subprocess.run(['./encode'], input=buf, cwd=w, check=True)
            buf[-4*8*19] ^= 1
            self.assertEqual(subprocess.run(['./encode'], input=buf, cwd=w).returncode, 7)

    def test_tamper(self):
        for mutate in (lambda d: d['rows'].pop(), lambda d: d['checks'].pop(),
                       lambda d: d['checks'][0].update(output='0'*64),
                       lambda d: d['rows'][0].update(mask=3)):
            report = json.loads((h.HERE/'fusion.json').read_text())
            h.certificate(report)
            mutate(report)
            with self.assertRaises(ValueError):
                h.certificate(report)
