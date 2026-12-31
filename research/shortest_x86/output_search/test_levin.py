import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from levin import screen, HERE, digest
from levin_check import classes, certificate


class LevinTest(unittest.TestCase):
    def test_distinct(self):
        a = dict(sha='a', output='x', bytes=2)
        result = classes([a, a, dict(a, sha='b'), dict(a, sha='c', output='y')])
        self.assertEqual(result['x']['whole_bits'], 1)
        self.assertEqual(result['y']['whole_bits'], 0)
        self.assertEqual(result['x']['lengths'], [19, 19])

    def test_forecasts(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            trace = out/'trace'
            trace.write_bytes(b'\x00\x08'*8)
            data = b'\xff'
            for depth in range(4):
                result = screen(data, trace, out, depth)
                expected = bytearray()
                for i in range(8):
                    leaf = (4096*i+32*2048+(32+i)//2)//(32+i)
                    p = (2048+leaf+1)//2 if depth else 2048
                    expected.extend(p.to_bytes(2, 'little'))
                self.assertEqual(result['trace'], digest(expected))
            for bad in (b'', b'\0'*16, b'\0\x10'*8, b'\0\x08'*9):
                trace.write_bytes(bad)
                with self.assertRaises(subprocess.CalledProcessError):
                    screen(data, trace, out, 1)

    def test_receipts(self):
        r = json.loads((HERE/'levin.json').read_text())
        self.assertEqual(certificate(r)+'\n', (HERE/'LevinPrice.lean').read_text())
        r['rows'][1]['packet'] += 1
        with self.assertRaises(ValueError):
            certificate(r)
        r['rows'].pop()
        with self.assertRaises(ValueError):
            certificate(r)

    def test_native_capture(self):
        from levin import main
        from levin_check import audit
        from test_sequence import fork
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)/'input'
            target.write_bytes(b'hello world '*200 + fork())
            out = Path(d)/'private'
            main(target, Path('-'), out)
            report = json.loads((out/'levin.json').read_text())
            self.assertEqual(report['capture']['trace_sha'],
                             digest((out/'aug-shared.trace').read_bytes()))
            self.assertEqual(len(audit(report, out)), 1)
