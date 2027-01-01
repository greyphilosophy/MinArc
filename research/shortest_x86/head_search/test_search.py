import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from . import search as s
from .model import base


class Search(unittest.TestCase):
    def test_prefix(self):
        loss = json.loads((s.HERE/'prefix.json').read_text())
        menu = s.shortlist(loss)
        self.assertEqual(menu, s.REQUIRED + ('h15','h11'))
        self.assertEqual(len(set(menu)), 10)
        loss['h02'] = float('nan')
        with self.assertRaises(ValueError):
            s.shortlist(loss)

    def test_controls(self):
        for name, old in s.CONTROL.items():
            self.assertEqual(s.generate(name), base(old))
        self.assertEqual(len({s.generate(n)[0] for n in s.MENU}), 32)
        for n in s.MENU:
            self.assertNotIn('sqrtss',s.portable(n)[0])

    def test_short_read(self):
        with self.assertRaises(ValueError):
            s.check_file(Path(__file__), 'h31', {})

    def test_combined(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            src, trie = s.portable('h31')
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            subprocess.run(['g++','-O2','-ffp-contract=off','-I',w,s.HERE/'test.cpp','-o',w/'test'],check=True)
            subprocess.run([w/'test'],check=True)

    def test_envelope(self):
        from .oracle import check
        rows = [(0,0,66169549760204,493002), (1,5691684,65869283892979,490765),
                (2,5308990,64344966431112,479408), (3,3012431,63652188925867,474246)]
        check(rows)
        with self.assertRaises(ValueError):
            check(rows[:-1])
        with self.assertRaises(ValueError):
            check(rows+[(4,1,63652188925867,474245)])
