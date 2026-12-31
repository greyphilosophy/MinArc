import unittest
import standalone as s


class Automatic(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(s.allowance(4230,2372),1857)
        self.assertEqual(s.allowance(2377,2372),4)
        self.assertEqual(s.allowance(2000,2372),0)

    def test_reject_without_fit(self):
        from unittest.mock import patch
        with patch.object(s,'bounded',side_effect=AssertionError):
            for data in (b'',b'AB'*8000,bytes(range(128))):
                actual,r = s.automatic(data)
                self.assertEqual(actual,s.choose(data)[0])
                self.assertEqual(r.get('ocm1_decisions',0),0)

    def test_arithmetic_cutoff(self):
        from pathlib import Path
        import random
        import tempfile
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)
            compiler=work/'bounded'
            subprocess.run(['g++','-O3','-std=c++17','-fopenmp',s.ROOT/'bounded.cpp',
                            '-lz','-o',compiler],check=True)
            original=work/'original'
            subprocess.run(['g++','-O3','-std=c++17','-fopenmp',
                            s.ROOT.parents[1]/'core/online.cpp','-lz','-o',original],check=True)
            for data in (b'X',b'hello '*512,random.Random(22).randbytes(4096)):
                src=work/'src'
                src.write_bytes(data)
                expected=subprocess.check_output([original,'c',src],stderr=subprocess.DEVNULL)[12:]
                for cap in {5,len(expected)-1,len(expected),len(expected)+1}:
                    p=subprocess.run([compiler,str(len(data)),str(cap)],input=data,
                                     stdout=subprocess.PIPE)
                    if cap<len(expected):
                        self.assertEqual(p.returncode,3)
                        bits,floor=map(int,p.stdout.split())
                        self.assertTrue(0<bits<=8*len(data))
                        self.assertTrue(cap<floor<=len(expected))
                    else:
                        self.assertEqual(p.returncode,0)
                        self.assertEqual(p.stdout,expected)

    def test_integration(self):
        import random
        data=random.Random(241).randbytes(4096)
        prior,stats=s.choose(data)
        selected,r=s.automatic(data)
        self.assertEqual(prior,selected)
        self.assertEqual(r['ocm1'],'prefix-floor')
        self.assertLess(r['ocm1_decisions'],8*len(data))
        self.assertGreaterEqual(r['ocm1_reader']+r['ocm1_floor'],stats['output_bytes'])
