import subprocess
import tempfile
import unittest
from pathlib import Path
from .audit import HERE, check, read
from .model import render


class CalibrationTest(unittest.TestCase):
    def test_receipts(self):
        for field in ('packed', 'key', 'total'):
            data = read(HERE/'results.json')
            data['grid']['both']['layouts']['rows'][-1][field] += 1
            with self.assertRaises(ValueError):
                check(data)
        data = read(HERE/'results.json')
        data['fisher']['sha'] = '0'*64
        with self.assertRaises(ValueError):
            check(data)

    def test_updates(self):
        # Compile the actual learning statements, with fixed inputs, and
        # compare binary32 results to the executable Lean specifications.
        src, _ = render('both')
        body = src.split('void learn(U y){')[1].split('float e=(float(y)-prob)')[0]
        forecast = 'float dz=' + src.split('float dz=')[1].split('U v=U(calibrated')[0]
        cpp = """
#include <cstdio>
using U=unsigned;
union Bits {float f; int i;};
int main(){
  float a[2]={}, active[16]={}, curvature[8][16]={}, hidden[16]={};
  float *cells[3]={a,a,a};
  U fails=0;
  for(U i=0;i<64;i++){
    U y=i%2;
    float finalP=(i%9)/8.f, calibrated=(i%5)/4.f, frac=(i%8)/8.f;
    hidden[0]=int(i%7)-3;
    Bits gain;
""" + forecast + body + """
    for(float v:{calibrated,a[0],a[1],curvature[0][0],active[0]})
      printf("%u\\n",unsigned(Bits{v}.i));
  }
}
"""
        lean = (HERE/'Calibration.lean').read_text() + """
open NeuralCalibration
def main : IO Unit := do
  let mut ab : Float32 × Float32 := (0,0)
  let mut dw : Float32 × Float32 := (0,0)
  for i in [:64] do
    let y := (i%2).toFloat32
    let forecast := calibrate ((i%9).toFloat32/8) ((i%8).toFloat32/8) ab ab ab
    IO.println forecast.toBits
    for _ in [:3] do
      ab := adjust ab.1 ab.2 ((i%8).toFloat32/8) forecast y
    dw := correct dw.1 dw.2 ((i%9).toFloat32/8) ((i%7).toFloat32-3) y
    for v in [ab.1,ab.2,dw.1,dw.2] do
      IO.println v.toBits
"""
        with tempfile.TemporaryDirectory() as tmp:
            exe, spec = Path(tmp)/'test', Path(tmp)/'Spec.lean'
            spec.write_text(lean)
            subprocess.run(['g++', '-std=c++17', '-O3', '-ffp-contract=off',
                            '-include', 'initializer_list', '-x', 'c++', '-', '-o', exe],
                           input=cpp, text=True, check=True)
            self.assertEqual(subprocess.check_output([exe]),
                             subprocess.check_output(['lean', '--run', spec]))
