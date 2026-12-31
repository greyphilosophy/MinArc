import random
import unittest

from optimization import guild_codec as gc
from optimization.optimizer import simplify_guild


class GuildCodec(unittest.TestCase):
    def test_rules(self):
        for old, new in [('222','8'), ('88488','2'), ('2g2','4g'),
                         ('gg','f'), ('fff','F'), ('GGGG','FF'),
                         ('gG',''), ('24s42','8s8'), ('2d2','2d2'),
                         ('b','p'), ('c','t'), ('h','q')]:
            self.assertEqual(simplify_guild(old), new)

    def test_replay(self):
        raw = random.Random(8).randbytes(8192)
        for program in gc.PROGRAMS + tuple(gc.OPS):
            with self.subTest(program=program):
                coded = gc.block(raw, program)
                self.assertEqual(coded, gc.block(raw, simplify_guild(program)))
                self.assertEqual(gc.block(coded, program, True), raw)

    def test_compositions(self):
        rng = random.Random(4)
        raw = bytes(range(256))*32
        for _ in range(100):
            program = ''.join(rng.choices(gc.OPS, k=rng.randrange(1, gc.MAX_OPS+1)))
            normalized = simplify_guild(program)
            self.assertLessEqual(len(normalized), len(program))
            self.assertEqual(gc.block(raw, program), gc.block(raw, normalized))
            self.assertEqual(gc.block(gc.block(raw, program), normalized, True), raw)

    def test_prices(self):
        raw = bytes(range(256))*65 + b'x'
        packet = gc.choose(raw, b'\0'+raw)
        self.assertEqual(gc.decode(packet, len(raw)), raw)
        for prior in (bytes(len(packet)), b'Rx'):
            self.assertIs(gc.choose(raw, prior), prior)
        for bad in (packet[:-1], packet+b'!', b'\x01\1?'+packet[2:], b'\x01\xff'):
            with self.assertRaises(ValueError):
                gc.decode(bad, len(raw))
        with self.assertRaises(ValueError):
            gc.decode(packet, len(raw)-1)

    def test_short(self):
        self.assertEqual(gc.choose(b'abc', b'old'), b'old')

    def test_full_archive_and_raw_menu(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import minarc

        rng = random.Random(342)
        lanes = [(rng.randbytes(p)*64)[:1024] for p in (17,23,31,37,43,47,53,59)]
        raw = bytes(x for row in zip(*lanes) for x in row)
        prior = b'\0' + raw
        with patch.object(gc, 'simplify_guild', lambda p: p):
            original = gc.choose(raw, prior)
        best = gc.choose(raw, prior)
        self.assertLess(len(best), len(original))
        self.assertEqual(gc.decode(original, len(raw)), raw)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src, arc, dest = (root/name for name in ('source','archive','decoded'))
            src.write_bytes(raw)
            with patch.object(minarc, 'member', return_value=prior):
                self.assertEqual(minarc.pack(src, arc, root, minarc.MIB, (), guild=True), 'MNAB')
            self.assertEqual(arc.stat().st_size, 88 + len(best))
            minarc.recover(arc, dest, root, ())
            self.assertEqual(dest.read_bytes(), raw)
            arc.write_bytes(b'MNAA' + arc.read_bytes()[4:])
            with self.assertRaises(ValueError):
                minarc.recover(arc, dest, root, ())

    def test_unrelated_native_member(self):
        import minarc
        from unittest.mock import patch
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            def unpack(packet, temp, raw):
                raw.write_bytes(b'abcd')
            with patch.object(minarc, 'uncode', side_effect=unpack):
                result = minarc.decode_member(b'JX01\4\0\0\0xxxx', 4, 4, b'MNAB',
                                              minarc.MEMBERS[b'MNAB'], root)
                self.assertEqual(result, b'abcd')
