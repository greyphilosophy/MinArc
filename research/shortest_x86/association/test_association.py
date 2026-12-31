import unittest
import subprocess
import tempfile
from pathlib import Path
from ..suffix.screen import compile_model
from ..word_retention.models import generate as original
from .models import generate, PLANS
from .run import select


class Association(unittest.TestCase):
    def test_models(self):
        self.assertEqual(generate('posterior'), original('posterior'))
        markers = ['parentOf[', 'NEIGHBORS 512', '.5f*i/WIDTH', 'float keep=', 'ctxBias[']
        for name, mask in PLANS.items():
            src, _ = generate(name)
            for index, marker in enumerate(markers):
                self.assertEqual(marker in src, bool(mask & (1 << index)))

    def test_joint(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            compile_model(root, 'joint', generate)
            data = root/'example'
            data.write_bytes(b''.join(bytes([int(x) & 1, 64])+bytes(30)
                                      for c in b'One (two) one! '*12 for x in f'{c:08b}'))
            command = [root/'probe', data, str(data.stat().st_size//32)]
            self.assertEqual(subprocess.check_output(command), subprocess.check_output(command))

    def test_prices(self):
        rows = [dict(name=n, columns=c, main=10, packed=1, total=61380)
                for n in PLANS for c in (True, False)]
        self.assertEqual(select(rows)['total'], 61380)
        for bad in (rows[:-1], rows+[rows[0]], rows[:-1]+[dict(rows[-1], total=1)]):
            with self.assertRaises(ValueError):
                select(bad)
