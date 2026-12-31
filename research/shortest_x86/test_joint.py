import importlib.util
from pathlib import Path
import random
import struct
import subprocess
import tempfile
import unittest
from pasqda.joint import MIXES, PROFILES, change


class Recode(unittest.TestCase):
    def test_wrong_source(self):
        for p in PROFILES[1:]:
            with self.assertRaises(ValueError):
                change('', p)

    def test_intervals(self):
        # Tiny independent implementation of the decoder. Exercise long
        # underflow sequences, extremes, and changes at file boundaries.
        rng = random.Random(3141622)
        samples = [
            (
                rng.choice([0, 4095, rng.randrange(4096)]),
                rng.randrange(4096),
                rng.randrange(2),
                i // 400,
            )
            for i in range(5600)
        ]
        packed = b''.join(struct.pack('<HHH', 2 * p + y, q, f) for p, q, y, f in samples)
        src = (Path(__file__).parent / 'pasqda/recode.cpp').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'tiny.cpp').write_text(src.replace('22947440', str(len(samples))))
            subprocess.run(['g++', '-std=c++17', 'tiny.cpp', '-o', 'tiny'], cwd=tmp, check=True)
            for bad in [packed[:-1], packed + b'x']:
                self.assertNotEqual(subprocess.run(['./tiny'], cwd=tmp, input=bad).returncode, 0)
            subprocess.run(['./tiny'], cwd=tmp, input=packed, check=True)
            validator = (Path(__file__).parent / 'pasqda/validate.cpp').read_text()
            (folder / 'check.cpp').write_text(validator.replace('22947440', str(len(samples))))
            subprocess.run(['g++', '-std=c++17', 'check.cpp', '-o', 'check'], cwd=tmp, check=True)
            side = b'\x9a\x53\xa6\xf0'
            subprocess.run(['./check'], cwd=tmp, input=side + packed, check=True)
            wrong = bytes([packed[0] ^ 1]) + packed[1:]
            self.assertNotEqual(
                subprocess.run(['./check'], cwd=tmp, input=side + wrong).returncode, 0
            )
            for mode, name in enumerate(MIXES):
                data = (folder / (name + '.bin')).read_bytes() + b'\x9a\x53\xa6\xf0\xff'
                bits = iter((b >> i) & 1 for b in data for i in range(7, -1, -1))
                lo, hi = 0, 2**32 - 1
                x = sum(next(bits) << i for i in range(31, -1, -1))
                text = True
                for p, q, y, f in samples:
                    a = [p, (3 * p + q) // 4, (p + q) // 2, q, q if text else p][mode]
                    text = f < 10
                    v, r = divmod(hi - lo, 8192)
                    mid = lo + v * (2 * a + 1) + r * (2 * a + 1) // 8192
                    self.assertEqual(int(x <= mid), y)
                    if y:
                        hi = mid
                    else:
                        lo = mid + 1
                    while True:
                        if hi < 2**31:
                            delta = 0
                        elif lo >= 2**31:
                            delta = 2**31
                        elif lo >= 2**30 and hi < 3 * 2**30:
                            delta = 2**30
                        else:
                            break
                        lo, hi, x = (
                            2 * (lo - delta),
                            2 * (hi - delta) + 1,
                            2 * (x - delta) + next(bits),
                        )


@unittest.skipUnless(importlib.util.find_spec('iced_x86'), 'requires requirements-x86.txt')
class Joint(unittest.TestCase):
    def test_complete_selection(self):
        from joint import select, required

        rows = [dict(profile=p, mix=m, total=11, sha256=p + m) for p in PROFILES for m in MIXES]
        report = dict(profiles=[dict(builds=rows)], controls=[])
        rows[1]['total'] = rows[-1]['total'] = 10
        self.assertIs(select(report), rows[1])
        self.assertEqual(len(required(report)), 4)
        rows.reverse()
        with self.assertRaises(ValueError):
            select(report)

    @unittest.skipUnless(importlib.util.find_spec('pyppmd'), 'requires pyppmd')
    def test_reject_unpinned(self):
        from pasqda.joint import extract

        with self.assertRaises(ValueError):
            extract(b'PK', None)
