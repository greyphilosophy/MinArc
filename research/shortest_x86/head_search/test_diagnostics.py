import unittest
from .diagnose import summarize, json, t


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((t.o.HERE/'pilot.json').read_text())

    def test_pilot(self):
        report=summarize(self.raw,4)
        self.assertEqual(report['best_causal_probe'],'history12')
        self.assertEqual(report['plans']['history12']['saved_bytes'],32)
        self.assertEqual(report['totals']['all_wrong'],1191597)
        self.assertEqual(report['expanded_floor_bytes'],470412)

    def test_wrong_menu(self):
        with self.assertRaises(ValueError):
            summarize(self.raw)

    def test_damaged_receipt(self):
        self.raw['spread'][0][0]+=1
        with self.assertRaises(ValueError):
            summarize(self.raw,4)

    def test_kernel(self):
        import tempfile, subprocess
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            t.o.reader_inputs(w)
            subprocess.run(['g++','-std=c++17','-I',w,'-fsyntax-only',
                            t.o.HERE/'diagnostics.cpp'],check=True)
