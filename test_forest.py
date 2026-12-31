import random
import subprocess
import tempfile
import unittest
from pathlib import Path

import minarc


class ForestTests(unittest.TestCase):
    def test_native(self):
        rng = random.Random(17)
        row = rng.randbytes(53)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, pkt = root/'src', root/'packet'
            for raw in [b'x', bytes(4000), rng.randbytes(8192),
                        b''.join(row[:5]+bytes([i%45])+row[6:] for i in range(300))]:
                src.write_bytes(raw)
                minarc.run('online', ['forest',src], root, pkt)
                data = pkt.read_bytes()
                self.assertEqual(data[:4], b'OCF2')
                for tool in ['online', 'joint_read']:
                    self.assertEqual(subprocess.check_output([minarc.CORE/tool,'d',pkt]),raw)
                    for bad in (data[:8]+bytes([data[8]^1])+data[9:], data[:-3]):
                        pkt.write_bytes(bad)
                        self.assertNotEqual(subprocess.run([minarc.CORE/tool,'d',pkt],
                                                           capture_output=True).returncode,0)
                    pkt.write_bytes(data)

    def test_tree(self):
        from optimization import format_tree as tree
        import base64
        noisy = random.Random(57).randbytes(40000)
        data = b'A'*40000 + noisy
        for raw in (data, base64.b64encode(noisy), b'line\r\n'*2000, noisy):
            packet = tree.encode(raw)
            self.assertEqual(tree.restore(packet,len(raw)),raw)
            for bad in (packet[:-1],packet+b'X',packet[:4]+b'!'):
                with self.assertRaises(ValueError):
                    tree.restore(bad,len(raw))
        self.assertEqual(tree.encode(base64.b64encode(noisy))[4:5],b'A')
        self.assertEqual(tree.encode(data)[4:5],b'S')

    def test_cli_selection(self):
        import base64
        from unittest.mock import patch
        raw = base64.b64encode(random.Random(99).randbytes(4200))
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, packed, restored = root/'src',root/'archive',root/'restored'
            src.write_bytes(raw)
            stats = {}
            with patch.object(minarc,'member',return_value=b'\0'+raw):
                minarc.pack(src,packed,root,minarc.MIB,(),forest=True,stats=stats)
            self.assertEqual(packed.read_bytes()[88:92], b'OFT1')
            self.assertEqual(stats['forest_saved'], len(raw)+89-packed.stat().st_size)
            minarc.recover(packed,restored,root,())
            self.assertEqual(restored.read_bytes(),raw)

    def test_bounded_tree(self):
        from optimization import format_tree as tree
        import struct
        packet = b'Lx'
        for k in range(tree.DEPTH+1):
            packet = b'S'+struct.pack('<II',1,2)+b'Lx'+packet
        with self.assertRaises(ValueError):
            tree.restore(b'OFT1'+packet, tree.DEPTH+2)
        for op in b'ACD':
            with self.assertRaises(ValueError):
                tree.restore(b'OFT1'+bytes([op])+struct.pack('<I',888)+b'Lx',1)
