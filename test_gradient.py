"""Check the six derivatives and replay all generated rate packets."""
from pathlib import Path
import struct
import zlib
import subprocess
import tempfile
import unittest

import minarc as m


class GradientTests(unittest.TestCase):
    def test_prices(self):
        import json
        from research.check_gradient import certificate
        def load(name):
            return json.loads((m.ROOT/'evidence'/name).read_text())['corpora']
        prev=load('arithmetic-fit.json')
        rows=load('decoded-gradient.json')
        self.assertEqual(set(rows), {'Calgary','Canterbury'})
        proof=(m.ROOT/'proofs/DecodedGradient.lean').read_text()
        for name,row in rows.items():
            self.assertTrue(row['challenger']['exact'])
            self.assertIn(certificate(name,row,prev[name]),proof)

    def test_fit(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            test = d/'test'
            subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-ffp-contract=off',
                            m.ROOT/'research/test_gradient.cpp','-lz','-o',test],check=True)
            subprocess.run([test,d],capture_output=True,check=True)
            def read(f):
                return subprocess.run([m.CORE/'joint_read','d',f],capture_output=True)
            for j in range(len(list(d.glob("[0-4]")))):
                result = read(d/str(j))
                self.assertEqual(result.returncode,0)
                self.assertEqual(result.stdout,(d/'raw').read_bytes())
            data=(d/"0").read_bytes()
            # Mode 17 occurs twice in one packet. Width 8 selects the
            # raster patch, width 0 the six-rate ordinary learner.
            page=bytes([255,0,240,15,234,63,0,0])*512
            raw=page+(d/'raw').read_bytes()
            src=d/'mixed'
            src.write_bytes(raw)
            plan=struct.pack('<4sIIBIIII', b'JX01',len(raw),zlib.crc32(raw),
                             2,len(page),8,len(raw)-len(page),0)
            literal=struct.pack('<BBII',0,3,len(page),len(page))+page
            prior=plan+literal+data[21:]
            packet=m.image_upgrade(raw,src,prior,d,{})
            self.assertEqual(packet[len(plan)+1],17)
            self.assertEqual(data[22],17)
            self.assertTrue(packet.endswith(data[21:]))
            (d/'both').write_bytes(packet)
            mixed=read(d/'both')
            self.assertEqual(mixed.returncode,0)
            self.assertEqual(mixed.stdout,raw)
            for pos,value in [(22,18),(21,4),(27,9),(8,data[8]^1)]:
                bad = bytearray((d/'0').read_bytes())
                bad[pos] = value
                (d/'bad').write_bytes(bad)
                result = read(d/'bad')
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
