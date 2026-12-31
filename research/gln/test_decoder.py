"""End-to-end test, run with python3 -m research.gln.test_decoder."""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from .decoder_price import certificate, ROOT


class TestDecoder(unittest.TestCase):
    def test_search(self):
        raw = (b'words and spaces\n'*128 + bytes(range(256))*8 +
               hashlib.shake_256(b'gln').digest(4096))
        with tempfile.TemporaryDirectory() as tmp:
            source, image = Path(tmp)/'raw', Path(tmp)/'image'
            source.write_bytes(raw)
            cmd = [sys.executable, ROOT/'minarc.py', 'gln', source, image,
                   '--decoder', '--jobs', '2', '--replay-all']
            record = json.loads(subprocess.check_output(cmd))
            self.assertEqual(set(record['checks']), {'batch'} | {f'replay{i}' for i in range(32)})
            source.unlink()
            self.assertEqual(subprocess.check_output([image], cwd='/', env={}), raw)
            winner = record['rows'][record['mask']]
            self.assertEqual(winner['sha256'], hashlib.sha256(image.read_bytes()).hexdigest())
            self.assertEqual(image.stat().st_size, min(o['total'] for row in record['rows']
                                                     for o in row['offers']))
            for row in record['rows']:
                self.assertLessEqual(row['total'], row['offers'][0]['total'])
            certificate(record)
            for key in ['mask','grid','chosen']:
                bad = copy.deepcopy(record)
                bad['rows'][1][key] += 1
                with self.assertRaises(ValueError):
                    certificate(bad)


if __name__ == '__main__':
    unittest.main()
