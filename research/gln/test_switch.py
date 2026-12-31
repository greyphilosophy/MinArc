"""Exercise the 32 ELF specializations on a small mixed regression stream."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from switch_price import ROOT, certificate


class SwitchSearch(unittest.TestCase):
    def test_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source, image = folder/'input', folder/'image'
            raw = (b'words and spaces\n'*128 + bytes(range(256))*8 +
                   hashlib.shake_256(b'gln').digest(4096))
            source.write_bytes(raw)
            result = json.loads(subprocess.check_output([
                sys.executable, ROOT/'minarc.py', 'gln', source, image, '--switch',
                '--jobs', '2', '--replay-all']))
            self.assertEqual(set(result['checks']), {'batch'} | {f'replay{m}' for m in range(32)})
            source.unlink()
            self.assertEqual(subprocess.check_output([image], cwd='/', env={}), raw)
            self.assertEqual(min(r['total'] for r in result['rows']), image.stat().st_size)
            self.assertEqual(hashlib.sha256(image.read_bytes()).hexdigest(),
                             result['rows'][result['mask']]['sha256'])
            certificate(result)
            for kind in ('mask', 'payload', 'grid'):
                bad = deepcopy(result)
                bad['rows'][5][kind] += 1
                with self.assertRaises(ValueError):
                    certificate(bad)


if __name__ == '__main__':
    unittest.main()
