import random
import unittest
from unittest.mock import patch

from optimization import automatic as auto, transforms, splice


class Automatic(unittest.TestCase):
    def test_routes(self):
        rng = random.Random(77)
        for raw, tag, inverse in [
                (bytes(range(256))*15, b'V', transforms.decode),
                (rng.choices([101, 183, 255], k=1024), b'A', splice.decode),
                (bytes(range(256))*320, b'V', transforms.decode)]:
            raw = bytes(raw)
            stats = auto.ledger(48)
            prior = b'\0'+raw
            result = auto.choose(raw, prior, stats, 40)
            self.assertEqual(result[:1], tag)
            self.assertEqual(inverse(result, len(raw)), raw)
            self.assertEqual(stats['prior_bytes'], 88+len(prior))
            self.assertEqual(stats['selected_bytes'], 88+len(result))
            for old in (bytes(len(result)), b'R0'):
                self.assertIs(auto.choose(raw, old, stats, 40), old)

    def test_skip_noise(self):
        raw = random.Random(18).randbytes(4096)
        prior = b'\0'+raw
        stats = auto.ledger(48)
        self.assertIs(auto.choose(raw, prior, stats, 40), prior)
        self.assertEqual(stats['attempts'], {})

    def test_replay(self):
        raw = bytes(range(256))*4
        with patch.object(transforms, 'decode', return_value=b'wrong'):
            with self.assertRaises(ValueError):
                auto.choose(raw, raw, auto.ledger(48), 40)

    # Exercise the two historical revision paths independently of the
    # neural comparison. The MNAD path is exercised below.
    @patch('optimization.general_neural.eligible', return_value=False)
    def test_mixed_archive(self, _neural):
        import tempfile
        from pathlib import Path
        import minarc as m

        raw = bytes(range(256))*(m.MIB//256) + bytes(random.Random(8).choices([0]*16+[255], k=512))
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            src, wire, dest = (d/name for name in ('src', 'wire', 'dest'))
            src.write_bytes(raw)
            stats = {}
            # Isolate routing from the native model fit.
            with patch.object(m, 'member', side_effect=lambda data, temp: b'\0'+data):
                fmt = m.pack(src, wire, d, m.MIB, (), stats=stats, automatic=True,
                             auto_hurwitz=False)
            self.assertEqual(fmt, 'MNA9')
            self.assertEqual(stats['auto']['winners'], {'transform': 1, 'targets': 1})
            self.assertEqual(stats['auto']['selected_bytes'], wire.stat().st_size)
            self.assertEqual(stats['auto']['prior_bytes'], len(raw)+48+2*41)
            m.recover(wire, dest, d, ())
            self.assertEqual(dest.read_bytes(), raw)
            # Keep the MNA9 route above covered. The new final comparison
            # can replace its second member while retaining the first.
            newer=d/'auto'
            stats={}
            with patch.object(m, 'member', side_effect=lambda data, temp: b'\0'+data):
                fmt=m.pack(src,newer,d,m.MIB,(),stats=stats,automatic=True)
            self.assertEqual(fmt,'MNAC')
            self.assertEqual(stats['auto']['selected_bytes'],wire.stat().st_size)
            self.assertLess(newer.stat().st_size,wire.stat().st_size)
            self.assertEqual(newer.stat().st_size+stats['hurwitz_saved'],wire.stat().st_size)
            m.recover(newer,d/'new-output',d,())
            self.assertEqual((d/'new-output').read_bytes(),raw)

    def test_neural_archive(self):
        import tempfile
        from pathlib import Path
        import minarc as m

        raw = b'abcde one two 12345 '*1800
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            src, wire, dest = (d/name for name in ('src', 'wire', 'dest'))
            src.write_bytes(raw)
            stats = {}
            # Price real neural offers against the literal to force MNAD.
            with patch.object(m, 'member', return_value=b'\0'+raw), \
                 patch.object(auto, 'choose', side_effect=lambda data, buf, *_: buf):
                fmt = m.pack(src, wire, d, m.MIB, (), stats=stats, automatic=True,
                             auto_hurwitz=False)
            self.assertEqual(fmt, 'MNAD')
            self.assertEqual(len(stats['neural_prices'][0]), 3)
            self.assertEqual(wire.stat().st_size + stats['neural_saved'],
                             m.HEADER.size + m.FRAME.size + len(raw) + 1)
            m.recover(wire, dest, d, ())
            self.assertEqual(dest.read_bytes(), raw)

    def test_cli_policy(self):
        import json
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        import minarc as m

        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d/'src').write_bytes(b'x'*512)
            for name, flags in [('default', []), ('old', ['--no-auto']),
                                ('manual', ['--frontier', '0'])]:
                cmd = [sys.executable, '-E', '-S', m.ROOT/'minarc.py',
                       'compress', 'src', name, *flags]
                report = json.loads(subprocess.check_output(cmd, cwd=d))
                self.assertEqual('auto' in report, name == 'default')
                self.assertEqual((d/name).read_bytes(), (d/'default').read_bytes())
