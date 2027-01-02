from pathlib import Path
import subprocess
import tempfile
import unittest
from . import compact, wide
from ..four_heads.model import generate


class Wide(unittest.TestCase):
    def test_prices(self):
        self.assertEqual(compact.audit()['packed'],14832)

    def test_grid(self):
        self.assertEqual(len(wide.GRID),8)
        self.assertEqual(len({wide.generate(k)[0] for k in wide.GRID}),8)
        self.assertEqual(wide.generate('v22000_h00'),generate('shared22000'))
        for k in ('h00','h02','h16','h18'):
            self.assertEqual(wide.generate('v4096_'+k),wide.model.generate(k))
        with self.assertRaises(ValueError):
            wide.generate('v22000_h99')

    def test_combined(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            src,trie=wide.portable('v22000_h18')
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            subprocess.run(['g++','-std=c++17','-ffp-contract=off','-O2','-I',w,
                            compact.HERE/'test_wide.cpp','-o',w/'check'],check=True)
            subprocess.run([w/'check'],check=True)
            compact.reader_inputs(w)
            subprocess.run(['g++','-std=c++17','-I',w,'-fsyntax-only',
                            compact.HERE/'long20.cpp'],check=True)
