import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from . import direct as d


class Direct(unittest.TestCase):
    def test_frozen_upstream(self):
        src, trie = d.generate('incumbent')
        for mode in d.MODES:
            integrated, backoff = d.generate(mode)
            self.assertEqual(trie, backoff)
            self.assertEqual(integrated[integrated.index('// Residual logistic mixer'):]
                             .replace('tierdirect::predict(v>32767?32767:v,file)', 'v>32767?32767:v')
                             .replace('tierdirect::observe(y,fnu);',''), src)

    def test_price_tampering(self):
        data = json.loads((d.HERE/'direct.json').read_text())
        d.audit(data)
        for key in ('main','packed','total','exact','changed'):
            trial = copy.deepcopy(data)
            row = trial['rows'][1]
            if key=='exact':
                row['native'][key] = False
            elif key=='changed':
                row['stats'][key] = 0
            elif key=='main':
                row[key] += 1
            else:
                row['layouts'][0][key] += 1
            with self.assertRaises(ValueError):
                d.audit(trial)

    def test_causal(self):
        with tempfile.TemporaryDirectory() as root:
            for shared in (0,1):
                path = Path(root)/'test'
                subprocess.run(['g++','-O2','-std=c++17',f'-DDIRECT_SHARED={shared}',
                                d.HERE/'test_direct.cpp','-o',path],check=True)
                subprocess.run([path],check=True)


if __name__=='__main__':
    unittest.main()
