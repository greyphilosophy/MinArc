import subprocess
import tempfile
import unittest
from pathlib import Path
from . import joint, model, search


class JointTests(unittest.TestCase):
    def test_reuse(self):
        self.assertEqual(search.render('partition'), model.generate('partition'))
        with self.assertRaises(ValueError):
            search.orbit(2, 8)

    def test_grid(self):
        self.assertEqual(len(joint.candidates(joint.grid())), 28)
        best = joint.verify()
        self.assertEqual((best['name'], best['key'], best['total']), ('a2d3', 87, 569169))
        cells = joint.grid()
        cells['a2d6'], cells['a2d3'] = cells['a2d3'], cells['a2d6']
        with self.assertRaises(ValueError):
            joint.candidates(cells)

    def test_cpp(self):
        body = ['#include <cstdio>', 'int main(){']
        for a, d in search.GRID.values():
            body.append('for(unsigned hist=0; hist<1024; ++hist){')
            body.append(search.orbit(a,d))
            body.append('printf("%u %d %d\\n",age,ox,oy);}')
        body.append('}')
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'check'
            subprocess.run(['g++','-x','c++','-','-o',exe], text=True,
                           input='\n'.join(body), check=True)
            lines = subprocess.check_output([exe], text=True).splitlines()
        expected = []
        for a, d in search.GRID.values():
            for h in range(1024):
                x = y = age = 0
                while age < d and x*x+y*y <= 1024:
                    x, y = (int(a*(x*x-y*y)/16)+h%32-16,
                            int(a*2*x*y/16)+h//32-16)
                    age += 1
                expected.append(f'{age} {x} {y}')
        self.assertEqual(lines, expected)
