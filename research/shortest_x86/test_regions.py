import json
from pathlib import Path
import shutil
import tempfile
import unittest
import regions as r


class Regions(unittest.TestCase):
    def receipt(self):
        return json.loads((r.HERE / 'regions.json').read_text())

    def test_grid(self):
        self.assertEqual(len(set(r.settings())), 9)
        self.assertEqual(len(r.prices(self.receipt()['pairs'])), 54)

    def test_branch_filter(self):
        src = bytearray(600)
        for i, op, address in [(256, 232, 499), (512, 233, 261)]:
            src[i] = op
            src[i + 1 : i + 5] = (address - i - 5).to_bytes(4, 'little', signed=True)
        b = r.normalize(src)
        self.assertEqual(b[257:261], (499).to_bytes(4, 'big'))
        self.assertEqual(b[513:517], (261).to_bytes(4, 'big'))
        self.assertEqual(r.normalize(b'\xe8\x01'), b'\xe8\x01')

    def test_ambiguous_branch_rejected(self):
        # This already looks like a normalized target. It must not ship
        # when the bootstrap inverse would modify the original bytes.
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w / 'packet.S').write_text(
                '.section .stream,"a"\n.global packet,packet_end\npacket:\n.incbin "payload"\npacket_end:\n'
            )
            with self.assertRaisesRegex(ValueError, 'prefix reconstruction'):
                r.rec.wrap(w, bytes(300) + b'\xe8\0\0\x01\x01' + bytes(64), 8, 3, r.normalize)

    def test_sample_grid(self):
        # Three header shapes, every exponent, signs, zero and endpoints.
        sample = [0]
        for e in range(63, 70):
            step = 1 << max(8, 10 + 4 * (66 - e))
            for frac in (max(step, 1 << 20), (1 << 24) - step):
                for sign in (0, 1):
                    sample.append(sign << 31 | e << 24 | frac)
        raw = b''.join(sample[i % len(sample)].to_bytes(4, 'big') for i in range(25600))
        with tempfile.TemporaryDirectory() as tmp:
            for setting in list(r.settings())[1:]:
                with self.subTest(route=setting):
                    r.encode(Path(tmp), setting, raw)

    def test_picture(self):
        raw = bytes(range(256)) * (513216 // 256) + bytes(513216 % 256)
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ('pic', 'wide'):
                r.encode(Path(tmp), mode, raw)

    def test_tamper(self):
        report = self.receipt()
        report['pairs'].pop()
        with self.assertRaises(ValueError):
            r.proof_input(report)
        report = self.receipt()
        report['pairs'][4]['geo'] += 1
        with self.assertRaises(ValueError):
            r.proof_input(report)
        report = self.receipt()
        report['pairs'][6]['rows'].reverse()
        with self.assertRaises(ValueError):
            r.proof_input(report)

    @unittest.skipUnless(shutil.which('lean'), 'requires Lean')
    def test_union(self):
        report = self.receipt()
        self.assertEqual(r.costs(report), report['cpu_seconds'])
        r.prove(report)
