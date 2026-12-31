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
        prior = json.loads((minarc.ROOT/'evidence/spatial.json').read_text())
        receipt = json.loads((minarc.ROOT/'evidence/pixel.json').read_text())
        self.assertEqual(prior['sha'],receipt['sha'])
        self.assertEqual([r['sha'] for r in prior['rows']],
                         [r['sha'] for r in receipt['rows'] if r['mode']<32])
        rows = receipt['rows']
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
                    packet.write_bytes(wire[:16]+bytes([40])+wire[17:])
                    self.assertNotEqual(subprocess.run([exe,'d',packet],capture_output=True).returncode,0)
