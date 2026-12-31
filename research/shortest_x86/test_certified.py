import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec('iced_x86') and shutil.which('lean'),
                     'needs Lean and requirements-x86.txt')
class Certified(unittest.TestCase):
    def test_patterns(self):
        from certified import proposals
        src='\tmovabsl\t%eax, _data+1\n\tmovabsq\t_other, %rax\n'
        _,new,n=proposals(src)
        self.assertEqual(n,2)
        self.assertIn('_data+1(%rip)',new)
        self.assertIn('_other(%rip)',new)
        for bad in ('$42, %rax','%rax, _data(%rcx)','%eax, _data','%rax, %rbx'):
            self.assertEqual(proposals('\tmovabsq\t'+bad+'\n')[2],0)

    def test_proof(self):
        import certified
        a=dict(ip=0,raw=[161]+[0]*8)
        b=dict(ip=0,raw=[139,5,250,255,255,255])
        self.assertEqual(certified.check([(a,b),(a,b)]),1)
        with self.assertRaises(subprocess.CalledProcessError):
            certified.check([(a,dict(b,ip=1))])

    def test_cli(self):
        import certified
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'src').write_bytes(b'abcde'*2100)
            subprocess.run([sys.executable,certified.s.ROOT/'standalone.py','--certified',
                            root/'src',root/'exe'],check=True,stdout=subprocess.PIPE)
            self.assertEqual(subprocess.check_output([root/'exe']),(root/'src').read_bytes())
