"""Check the six derivatives and replay all generated rate packets."""
from pathlib import Path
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
            for pos,value in [(22,18),(21,4),(27,9),(8,data[8]^1)]:
                bad = bytearray((d/'0').read_bytes())
                bad[pos] = value
                (d/'bad').write_bytes(bad)
                result = read(d/'bad')
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
