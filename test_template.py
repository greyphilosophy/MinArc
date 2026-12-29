import itertools
import random
import unittest
from pathlib import Path
import subprocess
import sys
import tempfile
import hashlib
from template_codec import encode, decode, options, choose, adaptive, pack_sparse


def fixture():
    rng = random.Random(86)
    mask = bytes([0]) + rng.randbytes(63)
    data = bytearray()
    for seed in rng.randbytes(512):
        data.extend(x ^ seed for x in mask)
    data[211] ^= 7
    return bytes(data)


class TemplateTests(unittest.TestCase):
    def test_sparse(self):
        data = fixture()
        encoded = pack_sparse(data, 64)
        self.assertEqual(len(encoded), 2 + 512 + 63 + 5)
        self.assertEqual(decode(encoded, len(data)), data)
        for bad in (encoded[:-1], encoded + encoded[-5:], encoded + b'X',
                    encoded[:-5] + b'\\xff'*5, b'P\\x00'):
            with self.assertRaises(ValueError):
                decode(bad, len(data))

    def test_all(self):
        for data in (b'A', bytes(range(255)), fixture()[:4099], fixture()):
            for code in options(data):
                self.assertEqual(decode(code, len(data)), data)
            best = encode(data)
            self.assertEqual(decode(best, len(data)), data)
            self.assertEqual(len(best), min(map(len, options(data))))
            self.assertEqual(choose(data, b'R!'), b'R!')

    def test_split(self):
        data = fixture() + random.Random(12).randbytes(32768)
        best = encode(data)
        self.assertEqual(best[:1], b'S')
        self.assertEqual(decode(best, len(data)), data)
        a,b = data[:32768],data[32768:]
        exact = min(len(x)+len(y)+5 for x,y in itertools.product(options(a),options(b)))
        self.assertEqual(len(best), min(exact, min(map(len, options(data)))))
        with self.assertRaises(ValueError):
            decode(best[:1]+bytes(4)+best[5:],len(data))

    def test_adaptive(self):
        for data in (b'x', bytes(range(256))*5, random.Random(13).randbytes(8192),
                     b'0'*32768, fixture()):
            buf = adaptive(data, len(data), 'encode')
            self.assertEqual(adaptive(buf, len(data), 'decode'), data)
            for bad in (buf[:-1], buf+b'X'):
                with self.assertRaises(ValueError):
                    adaptive(bad, len(data), 'decode')

    def test_cli(self):
        cli = Path(__file__).resolve().with_name('minarc.py')
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            src, dst, out = (folder / x for x in ('in', 'arc', 'out'))
            # Old and new member types in a single file.
            data = b'r'*(1<<20) + fixture()
            src.write_bytes(data)
            def run(*args):
                return subprocess.run([sys.executable, cli, *args], capture_output=True)
            run('compress', src, dst, '--residual', '--chunk-mib', '1').check_returncode()
            raw = dst.read_bytes()
            self.assertEqual(raw[:4], b'MNA2')
            self.assertEqual(raw[88:90], b'Rr')
            self.assertEqual(raw[130:132], b'TP')
            run('decompress', dst, out).check_returncode()
            self.assertEqual(out.read_bytes(), data)
            out.unlink()
            # Recompute the outer digest to exercise the inner bounds check.
            bad = raw[130:-5]+bytes([255])*5
            dst.write_bytes(raw[:98]+hashlib.sha256(bad).digest()+bad)
            self.assertNotEqual(run('decompress', dst, out).returncode, 0)
            self.assertFalse(out.exists())
            dst.unlink()
            src.write_bytes(b'k'*512)
            run('compress', src, dst, '--residual').check_returncode()
            self.assertEqual(dst.read_bytes()[:4], b'MNA1')

    def test_error_frame(self):
        import minarc
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data = b'abcabcd'*2000
            payload = b'E' + adaptive(data,len(data),'encode')
            self.assertLess(len(payload),len(data))
            src = root/'arc'
            src.write_bytes(minarc.HEADER.pack(b'MNA2',len(data),1<<20,hashlib.sha256(data).digest())
                            + minarc.FRAME.pack(len(data),len(payload),hashlib.sha256(payload).digest())
                            + payload)
            minarc.recover(src,root/'out',root,[])
            self.assertEqual((root/'out').read_bytes(), data)
