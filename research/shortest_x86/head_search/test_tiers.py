import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from . import tiers

HERE = Path(__file__).parent


class Tiers(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(len(tiers.GRID), 32)
        self.assertEqual(tiers.render(tiers.CONTROL), tiers.wide.generate(tiers.CONTROL))
        self.assertEqual(len({tiers.render(k)[0] for k in tiers.GRID}), 32)
        for name in tiers.GRID:
            self.assertEqual(tiers.render(name)[0].replace(
                'asm("sqrtss %1,%0":"=x"(norm):"x"(norm));', 'norm=__builtin_sqrtf(norm);'),
                tiers.portable(name)[0])

    @unittest.skipUnless(shutil.which('lean'), 'Lean required for grid comparison')
    def test_lean_grid(self):
        src = (HERE/'TierWidths.lean').read_text()
        src += '\n#eval MinArc.TierWidths.grid.map fun p => [p.hot,p.warm,p.a,p.b,p.c]\n'
        actual = subprocess.check_output(['lean','--stdin'], text=True, input=src)
        self.assertEqual(json.loads(actual), list(map(list, tiers.GRID.values())))

    def test_causal_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            src, trie = tiers.portable('tier_128_1024_64_128_256')
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            subprocess.run(['g++','-std=c++17','-O2','-I',w,HERE/'test_tiers.cpp',
                            '-o',w/'check'], check=True)
            subprocess.run([w/'check'], check=True)
