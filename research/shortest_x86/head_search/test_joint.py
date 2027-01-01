import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from .joint import analyze, t


class JointTests(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((t.o.HERE/'joint_pilot.json').read_text())

    def test_pilot(self):
        r=analyze(self.raw,4)
        self.assertEqual(r['best_equal_reader']['code'],33)
        self.assertEqual(r['best_equal_reader']['max_packed_to_win'],14841)
        self.assertEqual(r['best_gated']['code'],2)
        self.assertEqual(r['expanded_floor'],469578)
        self.assertEqual(len(r['plans']),37)
        for row in r['plans']:
            self.assertEqual(row['shared_gain_q24']+row['other_gain_q24'],
                             66169549760204-row['charge_q24'])

    def test_wrong_menu(self):
        with self.assertRaises(ValueError):
            analyze(self.raw)

    def test_corrupt(self):
        self.raw['groups'][0][0]+=1
        with self.assertRaises(ValueError):
            analyze(self.raw,4)

    def test_kernel(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            t.o.reader_inputs(w)
            subprocess.run(['g++','-std=c++17','-I',w,'-O2',t.o.HERE/'test_joint.cpp',
                            '-o',w/'test'],check=True)
            subprocess.run([w/'test'],check=True)
