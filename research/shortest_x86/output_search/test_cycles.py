import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from cycles import HERE, SEEDS, certificate, screen, walk


class TestCycles(unittest.TestCase):
    def test_restart(self):
        scores = {m: dict(bits=1, blocks=[1]) for m in SEEDS}
        order, links = walk(scores)
        self.assertEqual(order, list(SEEDS))
        self.assertEqual(set(links.values()), {0})

    def test_trace(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            trace = out/'trace'
            trace.write_bytes(b'\0\x08'*8)
            self.assertLess(screen(b'\xff', trace, out, 11)['bits'], 8)
            trace.write_bytes(b'\0\x08'*7)
            with self.assertRaises(subprocess.CalledProcessError):
                screen(b'\xff', trace, out, 11)

    def test_prices(self):
        r = json.loads((HERE/'cycles.json').read_text())
        self.assertEqual(certificate(r), (HERE/'CyclePrice.lean').read_text())
        r['rows'][1]['packet'] += 1
        with self.assertRaises(ValueError):
            certificate(r)
        r['rows'].pop()
        with self.assertRaises(ValueError):
            certificate(r)

    def test_mirrored_tail(self):
        from overlap import trial
        from test_sequence import fork
        data = b'abc'+fork()+b'xy'
        with tempfile.TemporaryDirectory() as d:
            a, b = [trial(data, Path(d), m) for m in (11, 14)]
            self.assertEqual(a['costs']['trace_sha'], b['costs']['trace_sha'])
            self.assertEqual(a['output'], b['output'])
