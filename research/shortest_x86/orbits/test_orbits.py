import subprocess
import tempfile
import unittest
from pathlib import Path
from . import audit
from .model import MENU, ORBIT, MANDELBROT, generate


class OrbitTests(unittest.TestCase):
    def test_receipts(self):
        rows = audit.candidates(audit.grid())
        self.assertEqual(len(rows), 24)
        self.assertEqual(audit.verify(), min(rows, key=lambda x: x['total']))
        for name in MENU:
            src, _ = generate(name)
            self.assertIn('active=correction[age]' if name in ('joint','partition')
                          else 'active=correction[fails&7]', src)

    def test_tampering(self):
        for field, value in [('total', 1), ('key', 87), ('columns', False)]:
            cells = audit.grid()
            cells['joint']['repack']['rows'][0][field] = value
            with self.assertRaises(ValueError):
                audit.candidates(cells)
        cells = audit.grid()
        cells['partition']['repack']['sources'][0] = ''
        with self.assertRaises(ValueError):
            audit.candidates(cells)

    def test_orbit(self):
        # Compare all 10-bit histories with independent truncation toward zero.
        self.compare(ORBIT, False)
        self.compare(MANDELBROT, True)

    def compare(self, snippet, mandelbrot):
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'test'
            program = """#include <cstdio>
int main(){for(unsigned hist=0;hist<1024;++hist){
""" + snippet + """printf("%u %d %d\\n",age,ox,oy);}}"""
            subprocess.run(['g++','-x','c++','-','-o',exe], input=program,
                           text=True, check=True)
            rows = subprocess.check_output([exe], text=True).splitlines()
        self.assertEqual(len(rows), 1024)
        for h, row in enumerate(rows):
            x, y, age = h%32-16, h//32-16, 0
            cx, cy = -12, 2
            if mandelbrot:
                cx, cy, x, y = x, y, 0, 0
            while age < 6 and x*x+y*y <= 1024:
                x, y = int((x*x-y*y)/16)+cx, int(2*x*y/16)+cy
                age += 1
            self.assertEqual(row, f'{age} {x} {y}')
