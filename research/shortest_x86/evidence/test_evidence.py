import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .model import KERNEL
from .run import HERE, read, validate


class Evidence(unittest.TestCase):
    def test_kernel(self):
        # Exercise exact ties, endpoints, clipping and the zero sentinel.
        lean = """
open MinArc.Evidence
def main : IO Unit := do
  for raw in [0,1,2,32767,32768,32769,65534,65535] do
    let w := if raw == 0 then 32768 else raw
    for a in [0,1,16383,16384,32766,32767] do
      for b in [0,1,16383,16384,32766,32767] do
        for y in [false,true] do
          IO.println s!"{mix w a b} {update w a b y}"
"""
        cpp = """
#include <cstdio>
#include <initializer_list>
using U = unsigned;
""" + KERNEL + """
int main(){
    for (U w : {0,1,2,32767,32768,32769,65534,65535})
    for (U a : {0,1,16383,16384,32766,32767})
    for (U b : {0,1,16383,16384,32766,32767})
    for (U y : {0,1}){
        Evidence e{w,0,0};
        U p=e.predict(a/32768.f,b/32768.f);
        e.learn(y);
        std::printf("%u %u\\n",p,e.w);
    }
}
"""
        with TemporaryDirectory() as tmp:
            w = Path(tmp)
            (w/'Kernel.lean').write_text((HERE/'Fixed.lean').read_text()+lean)
            (w/'test.cpp').write_text(cpp)
            subprocess.run(['g++','-O3','test.cpp','-o','test'],cwd=w,check=True)
            expected = subprocess.check_output(['lean','--run',w/'Kernel.lean'])
            self.assertEqual(len(expected.splitlines()),576)
            self.assertEqual(subprocess.check_output(['./test'],cwd=w),expected)

    def test_corruption(self):
        for path in [('layouts',0,'total'), ('layouts',1,'key'), ('sources',0),
                     ('groups',1,'coded'), ('replay','sha'), ('replay','exact')]:
            with self.subTest(path=path):
                data = read(HERE/'results.json')
                obj = data['slow']
                for k in path[:-1]:
                    obj = obj[k]
                obj[path[-1]] = 0
                with self.assertRaises((ValueError,AssertionError)):
                    validate(data)
