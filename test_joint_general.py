"""Joint candidate and public default selection on arbitrary bytes."""
import hashlib
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import minarc as m


class Joint(unittest.TestCase):
    def test_adaptive(self):
        with tempfile.TemporaryDirectory() as folder:
            test=Path(folder)/'test'
            packet=Path(folder)/'packet'
            subprocess.run(['g++','-std=c++17','-O1','-ffp-contract=off','-fopenmp',
                            m.ROOT/'research/test_adaptive.cpp','-lz','-o',test],check=True)
            forced=subprocess.run([test],capture_output=True,check=True)
            packet.write_bytes(forced.stdout)
            restored=subprocess.run([m.CORE/'joint_read','d',packet],
                                    capture_output=True,check=True)
            self.assertEqual(restored.stdout,forced.stderr)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            src, wire, dest = (Path(folder)/name for name in ('src','wire','dest'))
            src.write_bytes((b'A Capital  Test\r\n\x1b\0'+bytes(range(256)))*121)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable,m.ROOT/'minarc.py',*args,'-j1']))
            enc=cli('compress',src,wire)
            sizes=enc['member_offers'][0]
            self.assertIn('joint',sizes)
            self.assertEqual(wire.stat().st_size,88+min(sizes.values()))
            cli('decompress',wire,dest)
            self.assertEqual(src.read_bytes(),dest.read_bytes())
            wire.unlink()
            prev=cli('compress',src,wire,'--no-joint')['member_offers'][0]
            sizes.pop('joint')
            self.assertEqual(sizes,prev)

    def test_decoder_only(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            (d/'core').mkdir()
            for file in ['minarc.py','bank_codec.py','core/joint_read']:
                shutil.copy(m.ROOT/file,d/file)
            raw=bytes(range(256))*32
            src,alt=d/'src',d/'alt'
            src.write_bytes(raw)
            ocm=subprocess.run([m.CORE/'online','pair',src,alt],check=True,
                               capture_output=True).stdout
            jx=subprocess.run([m.CORE/'joint','c',src],check=True,capture_output=True).stdout
            for packet in (ocm,alt.read_bytes(),jx):
                wire=d/'wire'
                wire.write_bytes(m.HEADER.pack(m.MAGIC,len(raw),8*m.MIB,bytes.fromhex(m.digest(src)))+
                                 m.FRAME.pack(len(raw),len(packet),hashlib.sha256(packet).digest())+
                                 packet)
                restored=d/'restored'
                subprocess.run([sys.executable,d/'minarc.py','decompress',wire,restored],
                               check=True,capture_output=True)
                self.assertEqual(restored.read_bytes(),raw)
                restored.unlink()

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'packet'
            raw=bytes(range(256))*24
            path.write_bytes(raw)
            data=subprocess.run([m.CORE/'joint','c',path],capture_output=True,check=True).stdout
            def read(data):
                path.write_bytes(data)
                return subprocess.run([m.CORE/'joint_read','d',path],capture_output=True)
            self.assertEqual(read(data).stdout,raw)
            for bad in (data[:-1],data+b'x',data[:8]+bytes([data[8]^1])+data[9:],
                        data[:12]+b'\xff'+data[13:]):
                self.assertNotEqual(read(bad).returncode,0)


if __name__ == '__main__':
    unittest.main()
