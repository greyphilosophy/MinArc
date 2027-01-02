"""Local parity and ledger tests. No private Calgary data required."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from .model import render

HERE = Path(__file__).resolve().parent


class MonitorTests(unittest.TestCase):
    def test_trace(self):
        # Use the actual reader fragments. Force quiet, surprising, cooldown
        # and recovery periods on a byte clock, checking every monitor word.
        src, _ = render('persistent')
        power = 'static float power(' + src.split('static float power(')[1].split('static void adjust(')[0]
        monitor = 'struct Monitor {' + src.split('struct Monitor {')[1].split('Monitor locality')[0]
        cpp = '''
#include <cstdio>
using U=unsigned;
union Bits {float f; int i;};
''' + power + monitor + '''
int main(){
    Monitor m{};
    for(U pos=0;pos<10000;pos++){
        float z=pos<4200 || (pos>=4500 && pos<9000) ? -20.f : 15.f;
        for(U bit=0;bit<8;bit++)m.observe(0,z,1u<<bit,pos);
        printf("%u %u %u %u %u %u\\n",m.fast,m.slow,m.persistence,m.loss,m.cool,m.left);
    }
}
'''
        model = (HERE/'Mixer.lean').read_text() + '''
open MinArc.RegionalMixer
def block (start : Nat) (m0 : Monitor) : IO Monitor := do
  let mut m := m0
  for pos in [start:start+100] do
    let z : Float32 := if pos < 4200 || (pos >= 4500 && pos < 9000) then -20 else 15
    for bit in [:8] do
      m := push 384 pos (2^bit) (observed z false).toBits.toNat m
    let s := m.state
    IO.println s!"{s.fast} {s.slow} {s.persistence} {m.partialLoss} {s.cool} {s.left}"
  return m

def main : IO Unit := do
  let mut m : Monitor := {}
  for i in [:100] do
    m ← block (i*100) m
'''
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            cap = HERE.parent/'capacity'
            exe, spec = tmp/'test', tmp/'Spec.lean'
            spec.write_text(model)
            subprocess.run(['g++','-O3','-std=c++17','-ffp-contract=off','-x','c++',
                            '-', '-o',exe],input=cpp,text=True,check=True)
            subprocess.run(['lean','-j1','--root='+str(cap),'-o',tmp/'Plasticity.olean',
                            cap/'Plasticity.lean'],check=True)
            native = subprocess.check_output([exe])
            expected = subprocess.check_output(['lean','-j1','--run',spec],
                                                env=dict(os.environ,LEAN_PATH=td))
            self.assertIn(b' 4096 1024\n',native)
            self.assertEqual(native,expected)

    def test_invalid(self):
        with self.assertRaises(KeyError):
            render('unknown')


class LedgerTests(unittest.TestCase):
    def test_prices(self):
        from .run import check, audit
        from .model import MENU
        data = audit.read(HERE/'results.json')
        self.assertEqual(tuple(data['grid']),MENU)
        self.assertEqual(check(data),(HERE/'RegionalPrices.lean').read_text())
        self.assertEqual(len(MENU),5)
        for key in ('packed','main','sha','key'):
            bad = audit.read(HERE/'results.json')
            mode = bad['grid']['persistent']
            if key == 'main':
                mode['forecast']['rows'][1][key] += 1
            elif key == 'sha':
                bad['persistent'][key] = 'f'*64
            else:
                mode['layouts']['rows'][0][key] += 1
            with self.assertRaises(ValueError):
                check(bad)
