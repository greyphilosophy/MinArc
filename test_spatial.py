import subprocess
import tempfile
import unittest
from pathlib import Path
import minarc


class Spatial(unittest.TestCase):
    def test_geometry(self):
        import random
        rng = random.Random(9)
        for width in [39, 71]:
            row = rng.randbytes(width)
            data = b''.join(row[:-1]+bytes([i]) for i in range(128))
            with tempfile.TemporaryDirectory() as td:
                src = Path(td)/'input'
                src.write_bytes(data)
                result = subprocess.check_output([minarc.CORE/'spatial', 'detect', src])
                self.assertEqual(int(result), width)

    def test_dispatch(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, archive, dst = root/'src', root/'arc', root/'out'
            data = bytes(range(32))*256
            src.write_bytes(data)
            with patch.object(minarc, 'member', return_value=b'\0'+data):
                minarc.pack(src,archive,root,minarc.MIB,(),spatial=True)
            self.assertEqual(archive.read_bytes()[88:92],b'SPB1')
            minarc.recover(archive,dst,root,())
            self.assertEqual(dst.read_bytes(),data)
            with patch.object(minarc,'member',return_value=b'RR'):
                minarc.pack(src,archive,root,minarc.MIB,(),spatial=True)
            self.assertEqual(archive.read_bytes()[88:],b'RR')

    def test_packets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, packet = root/'src',root/'packet'
            raw=bytes(range(57))*81
            src.write_bytes(raw)
            exe=minarc.CORE/'spatial'
            for m in minarc.SPATIAL_MODES:
                data=subprocess.check_output([exe,'c',src,str(m)])
                packet.write_bytes(data)
                self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)
                for bad in (data[:-2],data+b'x',data[:8]+bytes(4)+data[12:],
                            data[:16]+b'\xff'+data[17:],data[:12]+bytes([data[12]^1])+data[13:]):
                    packet.write_bytes(bad)
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)

    def test_prices(self):
        import json
        prior = json.loads((minarc.ROOT/'evidence/distortion.json').read_text())
        receipt = json.loads((minarc.ROOT/'evidence/experts.json').read_text())
        self.assertEqual(prior['sha'],receipt['sha'])
        self.assertEqual([r['sha'] for r in prior['rows']],
                         [r['sha'] for r in receipt['rows'] if r['mode']<64])
        rows = receipt['rows']
        self.assertEqual([r["payload"] for r in rows[8:12]], [18046,17629,17472,17363])
        self.assertEqual([r["payload"] for r in rows[12:]], [17250,17312,17353,17281,17338,17139])
        self.assertEqual(receipt["minimum"],17244)
        self.assertEqual(tuple(r['mode'] for r in rows), minarc.SPATIAL_MODES)
        overhead = minarc.HEADER.size + minarc.FRAME.size
        for r in rows:
            self.assertEqual(r['total'], overhead + 17 + r['payload'])
        self.assertEqual(receipt['minimum'], min([receipt['raw']+overhead+1] +
                                                  [r['total'] for r in rows]))

    def test_pixel_edges(self):
        import random
        rng = random.Random(271)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, packet = root/'src',root/'packet'
            exe = minarc.CORE/'spatial'
            # Two-byte rows exercise the smallest possible causal stride.
            for raw in [bytes(4096), b'\xff'*4096, rng.randbytes(2*2053)]:
                src.write_bytes(raw)
                for mode in (33,37):
                    wire = subprocess.check_output([exe,'c',src,str(mode)])
                    self.assertEqual(wire[16],mode)
                    packet.write_bytes(wire)
                    self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)
                    packet.write_bytes(wire[:16]+bytes([56])+wire[17:])
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)

    def test_symbols(self):
        self.assertIn(41,minarc.SPATIAL_MODES)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/'source'
            packet = Path(td)/'packet'
            glyph = [0,60,66,66,126,66,66,0,0]
            raw = b''.join(bytes([r,0])*6+bytes(1) for r in glyph)*35+bytes(26)
            src.write_bytes(raw)
            exe = minarc.CORE/'spatial'
            result = subprocess.run([exe,'c',src,'41'],capture_output=True,check=True)
            self.assertRegex(result.stderr,rb'symbols [1-9][0-9]* votes [1-9]')
            packet.write_bytes(result.stdout)
            self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)

    def test_spatial_selection(self):
        self.assertTrue(minarc.spatial_improves(b'a', b'bc'))
        self.assertFalse(minarc.spatial_improves(b'a', b'b'))
        self.assertFalse(minarc.spatial_improves(b'ab', b'c'))

    def test_distorted_symbols(self):
        self.assertIn(49, minarc.SPATIAL_MODES)
        shapes = ([60,66,66,126,66,66], [60,66,66,66,126,66,66],
                  [60,99,99,126,99,99], [60,66,70,126,66,66])
        rows = []
        for i in range(35):
            glyph = shapes[i%4]
            rows.extend(glyph)
            rows.extend([0]*(9-len(glyph)))
        raw = b''.join(bytes([r,0])*6+bytes(1) for r in rows)+bytes(26)
        with tempfile.TemporaryDirectory() as td:
            src,packet = Path(td)/'input',Path(td)/'packet'
            src.write_bytes(raw)
            exe = minarc.CORE/'spatial'
            result = subprocess.run([exe,'c',src,'49'],capture_output=True,check=True)
            self.assertRegex(result.stderr,rb'warped [1-9]')
            packet.write_bytes(result.stdout)
            self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)

    def test_five_offers(self):
        self.assertEqual(minarc.SPATIAL_MODES[-6:], (65,66,68,72,80,95))
        import random
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/'source'
            packet = Path(td)/'packet'
            exe = minarc.CORE/'spatial'
            for raw in (bytes(4096), random.Random(31).randbytes(4106),
                        bytes([0x88,0xf0,0x11,0x33])*1024):
                src.write_bytes(raw)
                for mode in (65,66,68,72,80,95):
                    wire = subprocess.check_output([exe,'c',src,str(mode)])
                    self.assertEqual(wire[16],mode)
                    packet.write_bytes(wire)
                    self.assertEqual(subprocess.check_output([exe,'d',packet]),raw)
                for mode in (56,64,67,94,96,255):
                    packet.write_bytes(wire[:16]+bytes([mode])+wire[17:])
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)
