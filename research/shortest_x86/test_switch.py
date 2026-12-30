import unittest
import standalone as s


class Switch(unittest.TestCase):
    def test_floor(self):
        self.assertEqual(s.switch_floor(1),17)
        self.assertEqual(s.switch_floor(3141622),184)

    def test_exact_price_and_cutoff(self):
        import os
        from pathlib import Path
        import random
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            work=Path(d)
            env=dict(os.environ,OMP_NUM_THREADS='1')
            for src,exe in [(s.ROOT/'switch_bound.cpp','bounded'),
                            (s.ROOT.parents[1]/'core/outcome/main.cpp','original')]:
                subprocess.run(['g++','-std=c++17','-O3','-fopenmp',src,
                                '-lz','-o',work/exe],check=True)
            def fit(exe,*options):
                return subprocess.run(['./'+exe,'encode','input','base','adaptive','local',
                                       *options],cwd=work,env=env,capture_output=True)
            for data in (random.Random(15).randbytes(32769),b'Hello world!'*1400):
                (work/'input').write_bytes(data)
                fit('original').check_returncode()
                packet=(work/'local').read_bytes()
                size=len(s.backend().compact_switch(packet,len(data))[0])
                (work/'local').unlink()
                fit('bounded',str(size)).check_returncode()
                self.assertEqual((work/'local').read_bytes(),packet)
                p=fit('bounded',str(s.switch_floor(len(data))))
                self.assertEqual(p.returncode,3)
                pos,floor=map(int,p.stdout.split())
                self.assertTrue(0<pos<=len(data))
                self.assertTrue(s.switch_floor(len(data))<floor<=size)

    def test_tie(self):
        from unittest.mock import patch
        data=b'x'*10000
        prior=b'p'*10000
        with patch.object(s,'online',return_value=(prior,dict(selected='OCM1'))), \
             patch.object(s,'switch_fit',side_effect=lambda work,data,cap:
                          (bytes(cap+1),len(data),cap+1)):
            blob,r=s.automatic(data)
            self.assertEqual(blob,prior)
            self.assertEqual(r['switch'],'final-price')
