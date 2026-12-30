import random
import unittest
from optimization import controller as c, transforms as tr


class Controller(unittest.TestCase):
    def test_floor(self):
        rng = random.Random(14)
        for n in (1, 31, 129, 1221, 4096):
            page = rng.randbytes(n)
            exact = min(len(tr.record(tr.run(page,p),p)) for p in c.PATHS)
            self.assertLessEqual(c.floor(page), exact)
            self.assertEqual(len(c.shallow(page)), exact)

    def test_escalation(self):
        # The first page hides a change of representation.
        raw = random.Random(1).randbytes(4096) + bytes(range(256))*112
        best, audit = c.choose(raw, b'\0'+raw)
        self.assertEqual(tr.decode(best,len(raw)),raw)
        self.assertGreater(audit['heavy_pages'],0)
        self.assertGreater(audit['reused'],0)
        self.assertLess(len(best),len(raw)//2)
        self.assertIs(c.choose(raw, best)[0],best)

    def test_skip(self):
        raw = random.Random(2).randbytes(32768)
        prior = bytes(1024)
        best, report = c.choose(raw,prior)
        self.assertIs(best,prior)
        self.assertGreaterEqual(report['lower'],len(prior))
        self.assertEqual(report['heavy_pages'],0)
        self.assertTrue(report['deeper_skipped'])

    def test_equivalence_is_local(self):
        # Delta and XOR can coincide here and diverge elsewhere.
        a = bytes([128,0])*2048
        b = bytes([1,2])*2048
        paths = (b'\x00', b'\x08')
        self.assertEqual(tr.run(a,paths[0]),tr.run(a,paths[1]))
        self.assertNotEqual(tr.run(b,paths[0]),tr.run(b,paths[1]))
        self.assertEqual(len(c.classes(a,paths)),1)
        self.assertEqual(len(c.classes(b,paths)),2)

    def test_colliding_prefixes(self):
        a = bytes(range(256))*16
        b = a[:512]+random.Random(5).randbytes(3584)
        self.assertEqual(c.signature(a),c.signature(b))
        raw = a*5+b*2
        packet, report = c.choose(raw,b'\0'+raw)
        self.assertEqual(tr.decode(packet,len(raw)),raw)
        self.assertEqual(report['heavy_pages'],2)
        self.assertLessEqual(report['evaluated'],8*198)
        self.assertGreater(report['aliases'],0)

    def test_default_promotes_mixed_pages(self):
        from unittest.mock import patch
        import minarc as m
        from pathlib import Path
        from tempfile import TemporaryDirectory

        data = random.Random(20).randbytes(4096)+bytes(range(256))*112
        with TemporaryDirectory() as folder:
            root = Path(folder)
            src = root/'source'
            src.write_bytes(data)
            stats = {}
            with patch.object(m,'member',return_value=b'\0'+data):
                with patch.object(c,'choose',side_effect=lambda raw,p:(p,{'evaluated':0})):
                    m.pack(src,root/'prior',root,m.MIB,(),automatic=True)
                m.pack(src,root/'new',root,m.MIB,(),automatic=True,stats=stats)
            self.assertLess((root/'new').stat().st_size,(root/'prior').stat().st_size)
            self.assertEqual(stats['auto']['selected_bytes'],(root/'new').stat().st_size)
            m.recover(root/'new',root/'restored',root,())
            self.assertEqual((root/'restored').read_bytes(),data)
