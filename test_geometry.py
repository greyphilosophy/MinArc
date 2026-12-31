"""Exercise actual weight fitting, old reader semantics, malformed descriptions and receipts."""
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib

import minarc as m
from research.check_geometry import certificate, validate


class WeightGeometry(unittest.TestCase):
    def test_receipts(self):
        report = json.loads((m.ROOT/'evidence/weight-geometry.json').read_text())
        proof = (m.ROOT/'proofs/WeightGeometry.lean').read_text()
        self.assertEqual(set(report['corpora']),{'Calgary','Canterbury'})
        for row in report['corpora'].values():
            validate(row)
            self.assertIn(certificate(row),proof)
        self.assertEqual(sum(report['components'].values()),report['install'])
        self.assertEqual(sum(report['baseline_components'].values()),report['prior_install'])
        self.assertEqual(report['reader'],report['prior_reader'])
        self.assertEqual(report['reader'],203033)
        self.assertEqual((report['prior_install'],report['install']),(895323,928099))

    def test_search(self):
        with tempfile.TemporaryDirectory() as temp:
            test = Path(temp)/'test'
            subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-ffp-contract=off',
                            m.ROOT/'research/test_geometry.cpp','-lz','-o',test],check=True)
            subprocess.run([test],capture_output=True,check=True)

    def test_invalid(self):
        # Syntactically invalid before entering the arithmetic decoder.
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp)/'packet'
            for desc in (b'\xc0',b'\x40',b'\x7f\xff\x01\x03',b'\x81\0',
                         b'\x01\0\0\0\xf0',b'\x3f\0'):
                packet = desc+bytes(5)
                src.write_bytes(struct.pack('<4sIIBIIBBII',b'JX01',64,0,1,64,0,
                                            0,64,64,len(packet))+packet)
                p = subprocess.run([m.CORE/'joint_read','d',src],capture_output=True)
                self.assertEqual(p.returncode,2)
                self.assertFalse(p.stdout)

    def test_integrated(self):
        # Ordinary route through the production encoder, without trace substitution.
        raw = (b'cabbage, carrot, kale.\n'*1500)[:32768]
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp)/'raw'
            src.write_bytes(raw)
            p = subprocess.run([m.CORE/'joint','c',src],check=True,capture_output=True)
            self.assertIn(b'geometry_pool ',p.stderr)
            self.assertEqual(struct.unpack_from('<I',p.stdout,8)[0],zlib.crc32(raw))
            self.assertEqual(len(p.stdout)-31,min(int(line.split()[3])
                             for line in p.stderr.splitlines() if line.startswith(b'price ')))
            packet = Path(temp)/'packet'
            packet.write_bytes(p.stdout)
            d = subprocess.run([m.CORE/'joint_read','d',packet],check=True,capture_output=True)
            self.assertEqual(d.stdout,raw)


if __name__=='__main__':
    unittest.main()
