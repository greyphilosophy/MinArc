import json
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from research.dynamics import compile_rules, monitor, update, Program
from research.goals import evaluate

ROOT = Path(__file__).resolve().parent

class LearningDynamics(unittest.TestCase):
    def test_composition(self):
        refs = [0]*4
        code = compile_rules([update('count'), update('average', 32),
                              update('gradient', 7), update('momentum', 4, 3)])
        for x in [17, 12, -31, 44, -127]*50:
            refs[0] += x
            refs[1] += (x-refs[1])//32
            refs[2] += 7*x
            refs[3] = (3*refs[3])//4 + x
            self.assertEqual(code.step(x),refs)

    def test_detector(self):
        a,b = monitor()
        code = compile_rules([a,b,a,b])
        self.assertEqual(len(code.state),2)
        fast=slow=cool=0
        for t in range(16000):
            x = (3 if t%4000<2000 else 16)*65536
            fast+=(x-fast)//32
            slow+=(x-slow)//512
            expected=False
            if cool: cool-=1
            elif (fast-slow)*100 > 185*65536:
                cool=4096
                expected=True
            self.assertEqual(code.step(x),[fast,slow,fast,slow])
            self.assertEqual(code.trigger(),expected)

    def test_descriptors(self):
        for k in range(8):
            p=Program([(k,1,3,255)])
            self.assertEqual(Program.load(p.save()).terms,p.terms)
        for bad in [b'',bytes([5])+bytes(20),bytes([1,8,0,1,0]),bytes([1,3])]:
            with self.assertRaises(ValueError): Program.load(bad)

    def test_public_reader_rejects_malformed(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'bad'
            for d in [bytes([0]),bytes([5])+bytes(20),bytes([1,8,1,2,3]),bytes([1,3])]:
                packet=d+bytes(5)
                path.write_bytes(struct.pack('<4sIIBIIBBII',b'JX01',64,0,1,64,0,0,65,64,len(packet))+packet)
                p=subprocess.run([ROOT/'core/joint_read','d',path],capture_output=True)
                self.assertEqual((p.returncode,p.stdout),(2,b''))

    def test_real_search(self):
        with tempfile.TemporaryDirectory() as folder:
            exe=Path(folder)/'test'
            subprocess.run(['g++','-std=c++17','-O3','-fopenmp','-ffp-contract=off',
                            ROOT/'research/test_dynamics.cpp','-lz','-o',exe],check=True)
            subprocess.run([exe],check=True)

    def test_targets_do_not_round_up(self):
        self.assertFalse(evaluate(dict(Calgary=622001,Canterbury=328650,x86=569536))['general_targets'])
        self.assertFalse(evaluate(dict(Calgary=622000,Canterbury=328650,x86=569536))['quarter_gap'])
        self.assertTrue(evaluate(dict(Calgary=622000,Canterbury=328650,x86=569535))['quarter_gap'])

class DynamicsReceipts(unittest.TestCase):
    def test_prices_and_integrity(self):
        from research.check_dynamics import validate
        report=json.loads((ROOT/'evidence/learning-dynamics.json').read_text())
        prices=validate(report)
        self.assertEqual(evaluate(prices),report['criteria'])
        self.assertTrue(report['criteria']['general_targets'])
        self.assertTrue(report['criteria']['nonregression'])
        proof=(ROOT/'proofs/LearningDynamics.lean').read_text()
        for name,r in report['corpora'].items():
            terms=','.join(f"({int(row['program'][:2],16)},{row['payload']})" for row in r['rows'])
            self.assertIn(f"[{terms}].map\n      (total {r['fixed']})) = {r['size']}",proof)
        for row,key in [(report['linked'][0],'loader'),(report['corpora']['Calgary'],'fixed'),
                        (report['corpora']['Canterbury']['rows'][2],'payload'),
                        (report['corpora']['Calgary']['decode'],'output_bytes')]:
            row[key]-=1
            with self.assertRaises(AssertionError): validate(report)
            row[key]+=1
