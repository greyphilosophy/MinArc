"""Force each mode 16 layout, including ones that lose to the incumbent."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import minarc as m


class FitTests(unittest.TestCase):
    def test_receipts(self):
        import json
        from research.check_arithmetic import certificate
        rows = json.loads((m.ROOT/'evidence/arithmetic-fit.json').read_text())['corpora']
        self.assertEqual(set(rows), {'Calgary','Canterbury'})
        proof = (m.ROOT/'proofs/ArithmeticFit.lean').read_text()
        for name,row in rows.items():
            self.assertIn(certificate(name,row),proof)
            self.assertTrue(row['challenger']['exact'])
            self.assertEqual(row['selected_sha256'], row['challenger']['archive_sha256'])

    def test_fit(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            test = d/'test'
            subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-ffp-contract=off',
                            m.ROOT/'research/test_arithmetic.cpp','-lz','-o',test],check=True)
            subprocess.run([test,d],capture_output=True,check=True)
            def read(f):
                return subprocess.run([m.CORE/'joint_read','d',f],capture_output=True)
            for j in range(5):
                result = read(d/str(j))
                self.assertEqual(result.returncode,0)
                self.assertEqual(result.stdout,(d/'raw').read_bytes())
            for pos,value in [(32,3),(34,255),(49,255),(21,4)]:
                bad = bytearray((d/'0').read_bytes())
                bad[pos] = value
                (d/'bad').write_bytes(bad)
                result = read(d/'bad')
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
