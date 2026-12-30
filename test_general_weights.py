"""Exercise all generated weight modes, including nonwinning recipes."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import minarc as m


class WeightTests(unittest.TestCase):
    def test_packets(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            test = d/'force'
            subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-ffp-contract=off',
                            m.ROOT/'research/test_weights.cpp','-lz','-o',test],check=True)
            subprocess.run([test,d],check=True)
            original = (d/'raw').read_bytes()
            for mode in range(5,17):
                with self.subTest(mode=mode):
                    result = subprocess.run([m.CORE/'joint_read','d',d/str(mode)],
                                            check=True,capture_output=True)
                    self.assertEqual(result.stdout,original)
            self.assertNotEqual((d/'15').read_bytes(), (d/'16').read_bytes())
            data = bytearray((d/'15').read_bytes())
            for pos,value in [(22,17),(21,4),(8,data[8]^1),(34,16),(35,8)]:
                bad = data.copy()
                bad[pos] = value
                (d/'bad').write_bytes(bad)
                result = subprocess.run([m.CORE/'joint_read','d',d/'bad'],capture_output=True)
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
